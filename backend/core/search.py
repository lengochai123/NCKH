"""
Search Engine: BM25 + keyword matching để tìm lý thuyết liên quan.
Hỗ trợ filter theo lớp/bộ sách, trả về top-k kết quả.
"""

import re
import logging
from typing import Optional
import pandas as pd
from rank_bm25 import BM25Okapi

from .data_loader import DataLoader

logger = logging.getLogger(__name__)

# Stopwords tiếng Việt cơ bản
VI_STOPWORDS = {
    "của", "là", "và", "các", "có", "trong", "với", "được", "để", "cho",
    "một", "những", "này", "đó", "từ", "khi", "như", "về", "hay", "hoặc",
    "thì", "mà", "nếu", "theo", "trên", "dưới", "ta", "thi", "số",
    "bài", "toán", "giải", "tính", "tìm", "hãy", "biết"
}


def tokenize(text: str) -> list[str]:
    """Tokenize văn bản tiếng Việt đơn giản."""
    text = text.lower()
    text = re.sub(r"[^\w\s\$\+\-\=\^\*\/\\]", " ", text)
    tokens = text.split()
    tokens = [t for t in tokens if len(t) > 1 and t not in VI_STOPWORDS]
    return tokens


class MathSearchEngine:
    def __init__(self, data_loader: DataLoader):
        self.loader = data_loader
        self._bm25_index: dict[str, BM25Okapi] = {}  # cache theo (grade, book_series)
        self._indexed_dfs: dict[str, pd.DataFrame] = {}

    def _get_cache_key(self, grade: Optional[int], book_series: Optional[str]) -> str:
        return f"{grade or 'all'}_{book_series or 'all'}"

    def _build_index(self, grade: Optional[int], book_series: Optional[str]) -> tuple[BM25Okapi, pd.DataFrame]:
        key = self._get_cache_key(grade, book_series)

        if key in self._bm25_index:
            return self._bm25_index[key], self._indexed_dfs[key]

        df = self.loader.filter(grade=grade, book_series=book_series)

        if df.empty:
            # Fallback: tìm toàn bộ
            df = self.loader.load()

        corpus = df["full_text"].tolist()
        tokenized = [tokenize(doc) for doc in corpus]

        # Tránh corpus rỗng
        tokenized = [t if t else ["_empty_"] for t in tokenized]

        bm25 = BM25Okapi(tokenized)
        self._bm25_index[key] = bm25
        self._indexed_dfs[key] = df.reset_index(drop=True)

        logger.info(f"Đã build BM25 index cho key={key} với {len(df)} docs")
        return bm25, self._indexed_dfs[key]

    def search(
        self,
        query: str,
        grade: Optional[int] = None,
        book_series: Optional[str] = None,
        top_k: int = 8,
        type_filter: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        Tìm kiếm lý thuyết liên quan đến query.

        Returns:
            List các dict chứa thông tin lý thuyết, sắp xếp theo độ liên quan.
        """
        bm25, df = self._build_index(grade, book_series)

        query_tokens = tokenize(query)
        if not query_tokens:
            query_tokens = [query.lower()]

        scores = bm25.get_scores(query_tokens)
        df = df.copy()
        df["_score"] = scores

        # Filter theo type nếu có
        if type_filter:
            df = df[df["type"].str.lower().isin([t.lower() for t in type_filter])]

        # Lấy top_k
        top = df.nlargest(top_k, "_score")
        top = top[top["_score"] > 0.01]  # Lọc kết quả không liên quan

        results = []
        seen_content = set()

        for _, row in top.iterrows():
            content = row["content"].strip()
            if content in seen_content or not content:
                continue
            seen_content.add(content)

            results.append({
                "book_series": row["book_series"],
                "grade": int(row["grade"]),
                "chapter": row["chapter"],
                "lesson": row["lesson"],
                "section": row["section"],
                "type": row["type"],
                "content": content,
                "keywords": row["keywords"],
                "score": round(float(row["_score"]), 4),
            })

        return results

    def format_for_context(self, results: list[dict], max_chars: int = 4000) -> str:
        """
        Format kết quả tìm kiếm thành đoạn văn bản context cho LLM.
        """
        if not results:
            return "Không tìm thấy lý thuyết liên quan."

        lines = ["=== LÝ THUYẾT LIÊN QUAN ===\n"]
        total = 0

        # Nhóm theo chapter/lesson
        seen_chapters = {}
        for r in results:
            key = (r["chapter"], r["lesson"])
            if key not in seen_chapters:
                seen_chapters[key] = []
            seen_chapters[key].append(r)

        for (chapter, lesson), entries in seen_chapters.items():
            block = f"📚 Chương: {chapter}\n   Bài: {lesson}\n"
            for e in entries:
                block += f"   [{e['type']}] {e['section']}: {e['content']}\n"
            block += "\n"

            if total + len(block) > max_chars:
                break
            lines.append(block)
            total += len(block)

        return "".join(lines)

    def invalidate_cache(self):
        """Xóa cache khi data được reload."""
        self._bm25_index.clear()
        self._indexed_dfs.clear()
