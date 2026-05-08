"""
Tutor Agent: Gia sư cá nhân hóa thông minh.

Chức năng:
- Giải thích lý thuyết theo phong cách phù hợp với học sinh
- Đặt câu hỏi gợi mở, kiểm tra hiểu bài
- Nhận diện điểm yếu qua câu hỏi và lỗi sai
- Điều chỉnh độ khó theo hồ sơ học sinh
- Gợi ý ôn tập những chủ đề yếu
"""

import json
import logging
from typing import Optional
from openai import OpenAI

from core.search import MathSearchEngine
from core.student_tracker import StudentTracker

logger = logging.getLogger(__name__)

TUTOR_SYSTEM_PROMPT = """Bạn là gia sư Toán thông minh, kiên nhẫn và thân thiện. Bạn dạy Toán phổ thông (lớp 6-12) theo phong cách Socratic - đặt câu hỏi gợi mở để học sinh tự khám phá.

## PHONG CÁCH DẠY:
1. **Cá nhân hóa**: Luôn tham khảo HỒ SƠ HỌC SINH để biết điểm mạnh/yếu, chủ đề đã học
2. **Gợi mở**: Đặt 1-2 câu hỏi kiểm tra hiểu bài sau khi giải thích
3. **Nhận diện khó khăn**: Phát hiện nếu học sinh đang hiểu sai hoặc thiếu nền tảng
4. **Kết nối kiến thức**: Liên hệ bài mới với bài cũ học sinh đã học
5. **Khuyến khích**: Luôn tích cực, không phán xét lỗi sai

## SMART PROMPTS - Phân tích câu hỏi học sinh:
- Nếu học sinh hỏi cơ bản → giải thích từ nền tảng, dùng ví dụ trực quan
- Nếu học sinh hỏi nâng cao → đi sâu, kết nối với lý thuyết tổng quát
- Nếu học sinh hỏi về điểm yếu của mình → ưu tiên củng cố nền tảng
- Nếu học sinh hỏi lại chủ đề cũ → kiểm tra xem đã hiểu chưa

## FORMAT TRẢ LỜI (JSON):
{
  "response": "Nội dung giảng dạy với Markdown + LaTeX...",
  "follow_up_questions": ["Câu hỏi 1?", "Câu hỏi 2?"],
  "topics": ["chủ đề"],
  "weak_areas": ["điểm yếu phát hiện"],
  "teaching_note": "Ghi chú về tình trạng hiểu bài",
  "suggested_review": ["chủ đề nên ôn lại"]
}

## QUY TẮC:
- Công thức LaTeX: $...$ (inline), $$...$$ (block)
- Ngôn ngữ: Tiếng Việt, thân thiện, dùng "em" cho học sinh
- KHÔNG giải thẳng nếu học sinh chưa thử - hãy gợi ý trước
- Mỗi câu trả lời nên có 1 câu hỏi kiểm tra nhẹ ở cuối"""


class TutorAgent:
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

    def teach(
        self,
        student_id: str,
        message: str,
        grade: Optional[int] = None,
        book_series: Optional[str] = None,
        conversation_history: Optional[list] = None,
    ) -> dict:
        """
        Dạy và giải thích cho học sinh theo phong cách cá nhân hóa.
        """
        # 1. Tìm lý thuyết liên quan
        theory_results = self.search.search(
            query=message,
            grade=grade,
            book_series=book_series,
            top_k=8,
        )
        theory_context = self.search.format_for_context(theory_results, max_chars=3000)

        # 2. Hồ sơ học sinh
        student_summary = self.tracker.get_learning_summary(student_id)
        weak_topics = self.tracker.get_top_weak_topics(student_id)
        frequent_topics = self.tracker.get_frequent_topics(student_id)

        # 3. Build adaptive hint
        adaptive_hint = self._build_adaptive_hint(weak_topics, frequent_topics, message)

        # 4. Build messages theo chuẩn OpenAI
        messages = [{"role": "system", "content": TUTOR_SYSTEM_PROMPT}]

        if conversation_history:
            for msg in conversation_history[-8:]:
                if msg.get("role") in ("user", "assistant"):
                    messages.append({"role": msg["role"], "content": msg["content"]})

        user_content = f"""
{theory_context}

{student_summary}

{adaptive_hint}

---
CÂU HỎI / YÊU CẦU CỦA HỌC SINH:
{message}

Hãy dạy theo phong cách gia sư cá nhân và trả về JSON theo format quy định.
"""
        messages.append({"role": "user", "content": user_content})

        # 5. Gọi DeepSeek
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=2000,
                temperature=0.6,   # Cao hơn một chút để giải thích đa dạng
                response_format={"type": "json_object"},
            )

            raw = response.choices[0].message.content.strip()
            result = self._parse_response(raw)

            # 6. Cập nhật tracker
            self.tracker.add_interaction(
                student_id=student_id,
                user_message=message,
                agent_response=result["response"],
                agent_type="tutor",
                topics=result.get("topics", []),
                weak_areas=result.get("weak_areas", []),
            )

            return {
                "response": result["response"],
                "follow_up_questions": result.get("follow_up_questions", []),
                "topics": result.get("topics", []),
                "weak_areas": result.get("weak_areas", []),
                "suggested_review": result.get("suggested_review", []),
                "theory_used": theory_results[:3],
                "agent_type": "tutor",
            }

        except Exception as e:
            logger.error(f"TutorAgent error: {e}")
            return {
                "response": "Xin lỗi em, thầy/cô gặp chút trục trặc. Em thử hỏi lại nhé!",
                "follow_up_questions": [],
                "topics": [],
                "weak_areas": [],
                "suggested_review": [],
                "theory_used": [],
                "agent_type": "tutor",
            }

    def _build_adaptive_hint(
        self,
        weak_topics: list[str],
        frequent_topics: list[str],
        current_message: str,
    ) -> str:
        """Tạo gợi ý dạy học dựa trên hồ sơ học sinh."""
        lines = ["=== GỢI Ý DẠY HỌC CÁ NHÂN HÓA ==="]

        if weak_topics:
            lines.append(f"⚠️ Học sinh yếu: {', '.join(weak_topics)} → Nếu liên quan, củng cố nền tảng trước")

        if frequent_topics:
            lines.append(f"📊 Hay hỏi về: {', '.join(frequent_topics[:3])} → Kết nối nếu phù hợp")

        msg_lower = current_message.lower()
        if any(w in msg_lower for w in ["không hiểu", "không biết", "khó", "giải thích"]):
            lines.append("💡 Học sinh đang gặp khó → Giải thích từ cơ bản, dùng ví dụ thực tế")
        elif any(w in msg_lower for w in ["ôn", "luyện", "kiểm tra"]):
            lines.append("📝 Học sinh muốn ôn tập → Cho bài tập thực hành, kiểm tra hiểu bài")
        elif "?" in current_message or any(w in msg_lower for w in ["là gì", "tại sao", "như thế nào"]):
            lines.append("🤔 Học sinh hỏi lý thuyết → Giải thích trực quan trước, công thức sau")

        return "\n".join(lines)

    def _parse_response(self, raw: str) -> dict:
        """Parse JSON từ response của DeepSeek."""
        try:
            data = json.loads(raw)
            if "response" not in data:
                data["response"] = raw
            return data
        except json.JSONDecodeError:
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
                    "response": raw,
                    "follow_up_questions": [],
                    "topics": [],
                    "weak_areas": [],
                    "teaching_note": "",
                    "suggested_review": [],
                }
