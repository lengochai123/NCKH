"""Pydantic schemas cho API request/response."""

from pydantic import BaseModel, Field
from typing import Optional, List


class ChatRequest(BaseModel):
    student_id: str = Field(..., description="ID học sinh (unique)")
    message: str = Field(..., description="Câu hỏi hoặc yêu cầu của học sinh")
    grade: Optional[int] = Field(None, ge=6, le=12, description="Lớp (6-12)")
    book_series: Optional[str] = Field(None, description="Bộ sách (vd: Kết nối tri thức)")
    force_agent: Optional[str] = Field(None, description="Ép dùng agent: 'solution' hoặc 'tutor'")
    conversation_history: Optional[List[dict]] = Field(None, description="Lịch sử chat")


class TheoryResult(BaseModel):
    book_series: str
    grade: int
    chapter: str
    lesson: str
    section: str
    type: str
    content: str
    score: float


class WeakTopic(BaseModel):
    topic: str
    count: int
    last_seen: str


class TopicFrequency(BaseModel):
    topic: str
    count: int


class StudentProfile(BaseModel):
    student_id: str
    name: str
    grade: Optional[int]
    book_series: Optional[str]
    total_questions: int
    solve_questions: int
    theory_questions: int
    top_topics: List[TopicFrequency]
    weak_topics: List[dict]
    chapters_studied: List[str]
    last_active: str


class ChatResponse(BaseModel):
    response: str
    agent_type: str  # "solution" | "tutor"
    intent: str
    topics: List[str]
    weak_areas: List[str]
    follow_up_questions: List[str]
    suggested_review: List[str]
    theory_used: List[dict]
    student_profile: dict


class UpdateProfileRequest(BaseModel):
    student_id: str
    name: Optional[str] = None
    grade: Optional[int] = Field(None, ge=6, le=12)
    book_series: Optional[str] = None


class SearchRequest(BaseModel):
    query: str
    grade: Optional[int] = Field(None, ge=6, le=12)
    book_series: Optional[str] = None
    top_k: int = Field(5, ge=1, le=20)
