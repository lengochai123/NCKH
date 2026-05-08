"""
Data Loader: Load và cache tất cả CSV lý thuyết Toán từ thư mục data/
Hỗ trợ filter theo lớp, bộ sách, chương, loại nội dung.
"""

import os
import pandas as pd
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# Map tên file → danh sách lớp
FILE_GRADE_MAP = {
    "lý thuyết - 6,7.csv": [6, 7],
    "lý thuyết - 8,9.csv": [8, 9],
    "lý thuyết - 10,12.csv": [10, 11, 12],
    "lý thuyết - 11.csv": [11],
}

REQUIRED_COLUMNS = ["book_series", "grade", "chapter", "lesson", "section", "type", "content", "keywords"]


class DataLoader:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self._df: Optional[pd.DataFrame] = None

    def load(self) -> pd.DataFrame:
        """Load tất cả file CSV, merge thành một DataFrame duy nhất."""
        if self._df is not None:
            return self._df

        dfs = []
        csv_files = list(self.data_dir.glob("*.csv"))

        if not csv_files:
            raise FileNotFoundError(f"Không tìm thấy file CSV trong {self.data_dir}")

        for path in csv_files:
            try:
                df = pd.read_csv(path, encoding="utf-8")
                # Giữ chỉ các cột cần thiết, bỏ cột thừa
                existing_cols = [c for c in REQUIRED_COLUMNS if c in df.columns]
                df = df[existing_cols].copy()

                # Đảm bảo đủ cột
                for col in REQUIRED_COLUMNS:
                    if col not in df.columns:
                        df[col] = ""

                # Chuẩn hóa kiểu dữ liệu
                df["grade"] = pd.to_numeric(df["grade"], errors="coerce").fillna(0).astype(int)
                df["content"] = df["content"].fillna("").astype(str)
                df["keywords"] = df["keywords"].fillna("").astype(str)
                df["type"] = df["type"].fillna("").astype(str)
                df["chapter"] = df["chapter"].fillna("").astype(str)
                df["lesson"] = df["lesson"].fillna("").astype(str)
                df["section"] = df["section"].fillna("").astype(str)
                df["book_series"] = df["book_series"].fillna("").astype(str)

                # Tạo trường full_text để search
                df["full_text"] = (
                    df["chapter"] + " " +
                    df["lesson"] + " " +
                    df["section"] + " " +
                    df["content"] + " " +
                    df["keywords"]
                ).str.lower()

                dfs.append(df)
                logger.info(f"Loaded {len(df)} rows from {path.name}")
            except Exception as e:
                logger.error(f"Lỗi đọc {path.name}: {e}")

        if not dfs:
            raise ValueError("Không load được dữ liệu nào")

        combined = pd.concat(dfs, ignore_index=True)
        # Bỏ dòng trống content
        combined = combined[combined["content"].str.strip() != ""].reset_index(drop=True)
        # Bỏ trùng lặp
        combined = combined.drop_duplicates(subset=["content"]).reset_index(drop=True)

        self._df = combined
        logger.info(f"Tổng cộng {len(self._df)} mục lý thuyết đã load")
        return self._df

    def get_grades(self) -> list[int]:
        df = self.load()
        return sorted(df["grade"].unique().tolist())

    def get_book_series(self, grade: Optional[int] = None) -> list[str]:
        df = self.load()
        if grade:
            df = df[df["grade"] == grade]
        return sorted(df["book_series"].unique().tolist())

    def get_chapters(self, grade: int, book_series: Optional[str] = None) -> list[str]:
        df = self.load()
        df = df[df["grade"] == grade]
        if book_series:
            df = df[df["book_series"] == book_series]
        return sorted(df["chapter"].unique().tolist())

    def filter(
        self,
        grade: Optional[int] = None,
        book_series: Optional[str] = None,
        chapter: Optional[str] = None,
    ) -> pd.DataFrame:
        df = self.load()
        if grade:
            df = df[df["grade"] == grade]
        if book_series:
            df = df[df["book_series"].str.contains(book_series, case=False, na=False)]
        if chapter:
            df = df[df["chapter"].str.contains(chapter, case=False, na=False)]
        return df

    def get_stats(self) -> dict:
        df = self.load()
        return {
            "total_entries": len(df),
            "grades": self.get_grades(),
            "book_series": self.get_book_series(),
            "types": sorted(df["type"].unique().tolist()),
        }
