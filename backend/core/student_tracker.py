"""
Student Tracker: Theo dõi hành trình học tập của học sinh.

Lưu trữ:
- Lịch sử câu hỏi
- Chủ đề hay hỏi (topic frequency)
- Điểm yếu được agent xác định
- Lớp, bộ sách đang học
- Phiên chat
"""

import json
import os
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from collections import Counter

logger = logging.getLogger(__name__)

DEFAULT_PROFILE = {
    "student_id": "",
    "name": "Học sinh",
    "grade": None,
    "book_series": None,
    "created_at": "",
    "last_active": "",
    # Tracking học tập
    "topic_frequency": {},       # {topic_name: count} - chủ đề hay hỏi
    "weak_topics": [],           # [{"topic": ..., "reason": ..., "count": ...}]
    "strong_topics": [],         # Chủ đề đã nắm tốt
    "total_questions": 0,
    "solve_questions": 0,        # Số câu hỏi giải bài
    "theory_questions": 0,       # Số câu hỏi lý thuyết
    # Lịch sử
    "history": [],               # [{role, content, agent_type, topics, timestamp}]
    # Thống kê
    "chapters_studied": [],      # Danh sách chương đã học
    "sessions": 0,
}


class StudentTracker:
    def __init__(self, students_dir: str):
        self.students_dir = Path(students_dir)
        self.students_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, dict] = {}

    def _path(self, student_id: str) -> Path:
        return self.students_dir / f"{student_id}.json"

    def load(self, student_id: str) -> dict:
        """Load profile học sinh từ file, tạo mới nếu chưa có."""
        if student_id in self._cache:
            return self._cache[student_id]

        path = self._path(student_id)
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    profile = json.load(f)
                self._cache[student_id] = profile
                return profile
            except Exception as e:
                logger.error(f"Lỗi đọc profile {student_id}: {e}")

        # Tạo profile mới
        profile = DEFAULT_PROFILE.copy()
        profile["student_id"] = student_id
        profile["created_at"] = datetime.now().isoformat()
        profile["last_active"] = datetime.now().isoformat()
        profile["topic_frequency"] = {}
        profile["weak_topics"] = []
        profile["strong_topics"] = []
        profile["history"] = []
        profile["chapters_studied"] = []
        self._cache[student_id] = profile
        self.save(student_id)
        return profile

    def save(self, student_id: str):
        """Lưu profile xuống file."""
        if student_id not in self._cache:
            return
        profile = self._cache[student_id]
        profile["last_active"] = datetime.now().isoformat()
        try:
            with open(self._path(student_id), "w", encoding="utf-8") as f:
                json.dump(profile, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Lỗi lưu profile {student_id}: {e}")

    def update_grade(self, student_id: str, grade: int, book_series: Optional[str] = None):
        """Cập nhật lớp và bộ sách đang học."""
        profile = self.load(student_id)
        profile["grade"] = grade
        if book_series:
            profile["book_series"] = book_series
        self.save(student_id)

    def add_interaction(
        self,
        student_id: str,
        user_message: str,
        agent_response: str,
        agent_type: str,          # "solution" | "tutor"
        topics: list[str],        # chủ đề được xác định từ câu hỏi
        weak_areas: list[str],    # điểm yếu agent phát hiện
        chapter: Optional[str] = None,
    ):
        """Ghi nhận một lượt tương tác vào lịch sử."""
        profile = self.load(student_id)

        # Cập nhật bộ đếm
        profile["total_questions"] += 1
        if agent_type == "solution":
            profile["solve_questions"] += 1
        else:
            profile["theory_questions"] += 1

        # Cập nhật topic frequency
        for topic in topics:
            topic = topic.strip()
            if topic:
                profile["topic_frequency"][topic] = profile["topic_frequency"].get(topic, 0) + 1

        # Cập nhật weak topics
        for area in weak_areas:
            area = area.strip()
            if not area:
                continue
            existing = next((w for w in profile["weak_topics"] if w["topic"] == area), None)
            if existing:
                existing["count"] += 1
                existing["last_seen"] = datetime.now().isoformat()
            else:
                profile["weak_topics"].append({
                    "topic": area,
                    "count": 1,
                    "last_seen": datetime.now().isoformat(),
                })

        # Sắp xếp weak topics theo count giảm dần
        profile["weak_topics"] = sorted(
            profile["weak_topics"], key=lambda x: x["count"], reverse=True
        )[:10]  # Giữ tối đa 10 điểm yếu

        # Thêm chapter vào danh sách đã học
        if chapter and chapter not in profile["chapters_studied"]:
            profile["chapters_studied"].append(chapter)

        # Thêm vào lịch sử (giữ 50 tin nhắn gần nhất)
        profile["history"].append({
            "timestamp": datetime.now().isoformat(),
            "role": "user",
            "content": user_message[:500],  # Giới hạn độ dài
            "agent_type": agent_type,
            "topics": topics,
        })
        profile["history"].append({
            "timestamp": datetime.now().isoformat(),
            "role": "assistant",
            "content": agent_response[:1000],
            "agent_type": agent_type,
            "topics": topics,
        })

        # Giữ 100 entries gần nhất
        if len(profile["history"]) > 100:
            profile["history"] = profile["history"][-100:]

        self.save(student_id)

    def get_learning_summary(self, student_id: str) -> str:
        """
        Tạo summary về hành trình học tập để inject vào prompt agent.
        """
        profile = self.load(student_id)

        lines = []
        lines.append(f"=== HỒ SƠ HỌC SINH ===")
        lines.append(f"Tên: {profile.get('name', 'Học sinh')}")
        if profile.get("grade"):
            lines.append(f"Lớp: {profile['grade']}")
        if profile.get("book_series"):
            lines.append(f"Bộ sách: {profile['book_series']}")
        lines.append(f"Tổng câu hỏi đã hỏi: {profile['total_questions']}")

        # Top chủ đề hay hỏi
        if profile["topic_frequency"]:
            top_topics = sorted(
                profile["topic_frequency"].items(), key=lambda x: x[1], reverse=True
            )[:5]
            topics_str = ", ".join([f"{t[0]} ({t[1]} lần)" for t in top_topics])
            lines.append(f"Chủ đề hay hỏi nhất: {topics_str}")

        # Điểm yếu
        if profile["weak_topics"]:
            weak = profile["weak_topics"][:3]
            weak_str = ", ".join([f"{w['topic']} ({w['count']} lần gặp khó)" for w in weak])
            lines.append(f"⚠️ Điểm yếu cần chú ý: {weak_str}")

        # Chương đã học
        if profile["chapters_studied"]:
            chapters = profile["chapters_studied"][-5:]  # 5 chương gần nhất
            lines.append(f"Chương đã học gần đây: {', '.join(chapters)}")

        return "\n".join(lines)

    def get_top_weak_topics(self, student_id: str, n: int = 3) -> list[str]:
        """Trả về n điểm yếu hàng đầu của học sinh."""
        profile = self.load(student_id)
        return [w["topic"] for w in profile["weak_topics"][:n]]

    def get_frequent_topics(self, student_id: str, n: int = 5) -> list[str]:
        """Trả về n chủ đề được hỏi nhiều nhất."""
        profile = self.load(student_id)
        if not profile["topic_frequency"]:
            return []
        top = sorted(profile["topic_frequency"].items(), key=lambda x: x[1], reverse=True)[:n]
        return [t[0] for t in top]

    def get_profile_for_api(self, student_id: str) -> dict:
        """Trả về profile dạng gọn cho API response."""
        profile = self.load(student_id)
        top_topics = sorted(
            profile["topic_frequency"].items(), key=lambda x: x[1], reverse=True
        )[:8] if profile["topic_frequency"] else []

        return {
            "student_id": student_id,
            "name": profile.get("name", "Học sinh"),
            "grade": profile.get("grade"),
            "book_series": profile.get("book_series"),
            "total_questions": profile["total_questions"],
            "solve_questions": profile["solve_questions"],
            "theory_questions": profile["theory_questions"],
            "top_topics": [{"topic": t, "count": c} for t, c in top_topics],
            "weak_topics": profile["weak_topics"][:5],
            "chapters_studied": profile["chapters_studied"],
            "last_active": profile.get("last_active", ""),
        }

    def start_new_session(self, student_id: str):
        """Đánh dấu bắt đầu phiên học mới."""
        profile = self.load(student_id)
        profile["sessions"] = profile.get("sessions", 0) + 1
        self.save(student_id)

    def list_students(self) -> list[str]:
        """Trả về danh sách student IDs."""
        return [p.stem for p in self.students_dir.glob("*.json")]
