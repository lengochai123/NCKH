"""
Solution Agent: Giải bài toán dựa trên lý thuyết trích xuất từ CSV.

Quy trình:
1. Tìm lý thuyết liên quan từ CSV (BM25 search)
2. Build prompt với lý thuyết làm context
3. Gọi DeepSeek để giải từng bước
4. Trả về lời giải + danh sách topics + điểm yếu phát hiện
"""

import json
import logging
from typing import Optional
from openai import OpenAI

from core.search import MathSearchEngine
from core.student_tracker import StudentTracker

logger = logging.getLogger(__name__)

SOLUTION_SYSTEM_PROMPT = """Bạn là một gia sư Toán chuyên nghiệp người Việt. Nhiệm vụ của bạn là GIẢI BÀI TOÁN một cách chi tiết, rõ ràng dựa trên lý thuyết đã được cung cấp.

## NGUYÊN TẮC GIẢI BÀI:
1. **Trích dẫn lý thuyết**: Bắt đầu bằng định lý/công thức liên quan từ phần "LÝ THUYẾT LIÊN QUAN"
2. **Giải từng bước**: Mỗi bước đánh số rõ ràng, giải thích tại sao làm bước đó
3. **Công thức LaTeX**: Viết tất cả công thức trong $...$ (inline) hoặc $$...$$ (block)
4. **Kiểm tra lại**: Thêm bước kiểm tra nếu có thể
5. **Ngôn ngữ**: Tiếng Việt hoàn toàn, thân thiện, khuyến khích học sinh

## FORMAT TRẢ LỜI (JSON):
Trả về JSON với format sau:
{
  "solution": "Lời giải đầy đủ bằng Markdown với LaTeX...",
  "topics": ["chủ đề 1", "chủ đề 2"],
  "weak_areas": ["điểm yếu phát hiện nếu có"],
  "difficulty": "dễ|trung bình|khó",
  "chapter_reference": "tên chương liên quan"
}

## QUY TẮC:
- Nếu bài toán không đủ thông tin, hỏi lại học sinh
- Nếu không tìm thấy lý thuyết phù hợp, vẫn giải nhưng ghi chú
- KHÔNG được bịa đặt công thức không có trong lý thuyết
- Luôn khuyến khích và động viên học sinh sau khi giải xong"""


class SolutionAgent:
    def __init__(
        self,
        client: OpenAI,
        search_engine: MathSearchEngine,
        tracker: StudentTracker,
        model: str = "deepseek-chat",
    ):
        self.client = client
        self.search = search_engine
        self.tracker = tracker
        self.model = model

    def solve(
        self,
        student_id: str,
        question: str,
        grade: Optional[int] = None,
        book_series: Optional[str] = None,
        conversation_history: Optional[list] = None,
    ) -> dict:
        """
        Giải bài toán cho học sinh.

        Returns:
            {
                "response": str,
                "topics": list[str],
                "weak_areas": list[str],
                "theory_used": list[dict],
                "difficulty": str,
            }
        """
        # 1. Tìm lý thuyết liên quan
        theory_results = self.search.search(
            query=question,
            grade=grade,
            book_series=book_series,
            top_k=10,
        )
        theory_context = self.search.format_for_context(theory_results, max_chars=3500)

        # 2. Lấy hồ sơ học sinh
        student_summary = self.tracker.get_learning_summary(student_id)
        weak_topics = self.tracker.get_top_weak_topics(student_id)

        # 3. Build messages theo chuẩn OpenAI
        messages = [{"role": "system", "content": SOLUTION_SYSTEM_PROMPT}]

        # Thêm lịch sử conversation nếu có (bỏ system messages của lượt trước)
        if conversation_history:
            for msg in conversation_history[-6:]:
                if msg.get("role") in ("user", "assistant"):
                    messages.append({"role": msg["role"], "content": msg["content"]})

        # User message với context lý thuyết
        user_content = f"""
{theory_context}

{student_summary}

---
BÀI TOÁN CẦN GIẢI:
{question}

{f"Lưu ý: Học sinh hay gặp khó khăn với: {', '.join(weak_topics)}" if weak_topics else ""}

Hãy giải bài toán này và trả về JSON theo format đã quy định.
"""
        messages.append({"role": "user", "content": user_content})

        # 4. Gọi DeepSeek
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=2500,
                temperature=0.3,   # Thấp hơn để lời giải toán chính xác hơn
                response_format={"type": "json_object"},
            )

            raw = response.choices[0].message.content.strip()
            result = self._parse_response(raw)

            # 5. Cập nhật tracker
            self.tracker.add_interaction(
                student_id=student_id,
                user_message=question,
                agent_response=result["solution"],
                agent_type="solution",
                topics=result.get("topics", []),
                weak_areas=result.get("weak_areas", []),
                chapter=result.get("chapter_reference"),
            )

            return {
                "response": result["solution"],
                "topics": result.get("topics", []),
                "weak_areas": result.get("weak_areas", []),
                "theory_used": theory_results[:3],
                "difficulty": result.get("difficulty", "trung bình"),
                "agent_type": "solution",
            }

        except Exception as e:
            logger.error(f"SolutionAgent error: {e}")
            return {
                "response": f"Xin lỗi, tôi gặp lỗi khi giải bài. Vui lòng thử lại!\n\nLỗi: {str(e)}",
                "topics": [],
                "weak_areas": [],
                "theory_used": [],
                "difficulty": "unknown",
                "agent_type": "solution",
            }

    def _parse_response(self, raw: str) -> dict:
        """Parse JSON từ response của DeepSeek."""
        # DeepSeek với response_format=json_object trả về JSON thuần
        try:
            data = json.loads(raw)
            if "solution" not in data:
                data["solution"] = raw
            return data
        except json.JSONDecodeError:
            # Fallback nếu có markdown code block
            if "```json" in raw:
                start = raw.index("```json") + 7
                end = raw.index("```", start)
                raw = raw[start:end].strip()
            elif "```" in raw:
                start = raw.index("```") + 3
                end = raw.index("```", start)
                raw = raw[start:end].strip()
            try:
                return json.loads(raw)
            except Exception:
                return {
                    "solution": raw,
                    "topics": [],
                    "weak_areas": [],
                    "difficulty": "trung bình",
                    "chapter_reference": "",
                }
