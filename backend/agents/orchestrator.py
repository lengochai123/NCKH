"""
Orchestrator: Điều phối giữa Solution Agent và Tutor Agent.

Quy trình:
1. Nhận message từ học sinh
2. Phân loại intent: "giải bài" vs "học lý thuyết/hỏi thầy"
3. Route đến đúng agent
4. Trả về response tổng hợp
"""

import logging
import re
from typing import Optional
from openai import OpenAI

from agents.solution_agent import SolutionAgent
from agents.tutor_agent import TutorAgent
from core.student_tracker import StudentTracker

logger = logging.getLogger(__name__)

# Keywords gợi ý cần giải bài
SOLVE_KEYWORDS = [
    "giải", "tính", "tìm", "chứng minh", "so sánh", "rút gọn",
    "giải phương trình", "giải hệ", "tính diện tích", "tính thể tích",
    "bài toán", "cho biết", "cho hình", "hỏi", "bài tập",
    "bài 1", "bài 2", "bài 3", "câu a", "câu b",
]

# Keywords gợi ý học lý thuyết
TUTOR_KEYWORDS = [
    "là gì", "định nghĩa", "khái niệm", "giải thích",
    "tại sao", "vì sao", "cách", "làm thế nào",
    "không hiểu", "khó hiểu", "ôn tập", "nhắc lại",
    "ví dụ", "minh họa", "phương pháp", "quy tắc",
    "lý thuyết", "công thức", "định lý",
]


def classify_intent_keywords(message: str) -> str:
    """Phân loại intent dựa trên keywords — fallback khi LLM lỗi."""
    msg_lower = message.lower()
    solve_score = sum(1 for kw in SOLVE_KEYWORDS if kw in msg_lower)
    tutor_score = sum(1 for kw in TUTOR_KEYWORDS if kw in msg_lower)
    has_math = bool(re.search(r'[\d\+\-\=\^\(\)xy]', message))
    if has_math and solve_score > 0:
        solve_score += 1
    if solve_score > tutor_score:
        return "solution"
    if tutor_score > solve_score:
        return "tutor"
    return "solution" if (len(message) < 200 and has_math) else "tutor"


ROUTER_SYSTEM = """Bạn là bộ phân loại ý định học sinh. Phân loại message sau vào MỘT trong hai nhóm:
- "solution": Học sinh muốn GIẢI BÀI TOÁN cụ thể (có số liệu, yêu cầu tính/tìm/chứng minh cụ thể)
- "tutor": Học sinh muốn học lý thuyết, hỏi khái niệm, ôn tập, hoặc cần giải thích

Chỉ trả về đúng một trong hai từ: solution hoặc tutor. Không giải thích thêm."""


class Orchestrator:
    def __init__(
        self,
        client: OpenAI,
        solution_agent: SolutionAgent,
        tutor_agent: TutorAgent,
        tracker: StudentTracker,
        model: str = "deepseek-chat",
    ):
        self.client = client
        self.solution_agent = solution_agent
        self.tutor_agent = tutor_agent
        self.tracker = tracker
        self.model = model

    def classify_with_llm(self, message: str) -> str:
        """Dùng DeepSeek để phân loại intent chính xác hơn."""
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": ROUTER_SYSTEM},
                    {"role": "user", "content": message},
                ],
                max_tokens=5,
                temperature=0,
            )
            intent = resp.choices[0].message.content.strip().lower()
            if intent in ("solution", "tutor"):
                return intent
        except Exception as e:
            logger.warning(f"LLM routing failed, fallback to keywords: {e}")

        return classify_intent_keywords(message)

    async def process(
        self,
        student_id: str,
        message: str,
        grade: Optional[int] = None,
        book_series: Optional[str] = None,
        force_agent: Optional[str] = None,
        conversation_history: Optional[list] = None,
    ) -> dict:
        """
        Xử lý message từ học sinh, route đến đúng agent.
        """
        # Cập nhật grade nếu có
        if grade:
            self.tracker.update_grade(student_id, grade, book_series)

        # 1. Xác định agent
        if force_agent in ("solution", "tutor"):
            intent = force_agent
        else:
            intent = self.classify_with_llm(message)

        logger.info(f"[{student_id}] Intent: {intent} | '{message[:60]}...'")

        # 2. Route đến agent
        if intent == "solution":
            result = self.solution_agent.solve(
                student_id=student_id,
                question=message,
                grade=grade,
                book_series=book_series,
                conversation_history=conversation_history,
            )
        else:
            result = self.tutor_agent.teach(
                student_id=student_id,
                message=message,
                grade=grade,
                book_series=book_series,
                conversation_history=conversation_history,
            )

        # 3. Gắn thêm thông tin profile
        result["intent"] = intent
        result["student_profile"] = self.tracker.get_profile_for_api(student_id)

        return result
