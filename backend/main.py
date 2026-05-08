"""
FastAPI Backend - Hệ thống Gia sư Toán Multi-Agent
Endpoints:
  POST /api/chat          - Chat với hệ thống
  GET  /api/profile/{id}  - Lấy hồ sơ học sinh
  PUT  /api/profile       - Cập nhật hồ sơ
  GET  /api/analytics/{id}- Thống kê học tập
  POST /api/search        - Tìm kiếm lý thuyết
  GET  /api/data/stats    - Thống kê dữ liệu
  GET  /health            - Health check
"""

import os
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from openai import OpenAI

from core.data_loader import DataLoader
from core.search import MathSearchEngine
from core.student_tracker import StudentTracker
from agents.solution_agent import SolutionAgent
from agents.tutor_agent import TutorAgent
from agents.orchestrator import Orchestrator
from models.schemas import (
    ChatRequest, ChatResponse, UpdateProfileRequest, SearchRequest
)

# Load env
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = os.getenv("DATA_DIR", str(BASE_DIR / "data"))
STUDENTS_DIR = os.getenv("STUDENTS_DIR", str(BASE_DIR / "students"))
FRONTEND_DIR = BASE_DIR / "frontend"
MODEL = os.getenv("MODEL_NAME", "deepseek-chat")

# Global instances
data_loader: DataLoader = None
search_engine: MathSearchEngine = None
student_tracker: StudentTracker = None
orchestrator: Orchestrator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi tạo tất cả dependencies khi app start."""
    global data_loader, search_engine, student_tracker, orchestrator

    logger.info("🚀 Đang khởi động hệ thống Gia sư Toán Multi-Agent...")

    # Kiểm tra API key
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY chưa được cấu hình trong file .env!")

    # Init components
    data_loader = DataLoader(DATA_DIR)
    df = data_loader.load()
    logger.info(f"✅ Loaded {len(df)} lý thuyết từ {DATA_DIR}")

    search_engine = MathSearchEngine(data_loader)

    student_tracker = StudentTracker(STUDENTS_DIR)
    logger.info(f"✅ Student tracker ready, students dir: {STUDENTS_DIR}")

    # DeepSeek dùng OpenAI-compatible API
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
    )

    solution_agent = SolutionAgent(client, search_engine, student_tracker, model=MODEL)
    tutor_agent = TutorAgent(client, search_engine, student_tracker, model=MODEL)
    orchestrator = Orchestrator(client, solution_agent, tutor_agent, student_tracker)

    logger.info(f"✅ Tất cả agents đã sẵn sàng! Model: {MODEL}")
    logger.info("🎓 Hệ thống Gia sư Toán đã khởi động thành công!")

    yield

    logger.info("Đang tắt hệ thống...")


app = FastAPI(
    title="Hệ thống Gia sư Toán Multi-Agent",
    description="AI gia sư Toán lớp 6-12 với giải bài và dạy học cá nhân hóa",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── API Routes ────────────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "model": MODEL,
        "data_loaded": data_loader is not None,
        "total_theory": len(data_loader.load()) if data_loader else 0,
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Endpoint chính: học sinh gửi câu hỏi, nhận lời giải/giảng dạy.
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message không được rỗng")

    if len(req.message) > 2000:
        raise HTTPException(status_code=400, detail="Message quá dài (tối đa 2000 ký tự)")

    try:
        result = await orchestrator.process(
            student_id=req.student_id,
            message=req.message,
            grade=req.grade,
            book_series=req.book_series,
            force_agent=req.force_agent,
            conversation_history=req.conversation_history,
        )
        return result
    except Exception as e:
        logger.error(f"Chat error for {req.student_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý: {str(e)}")


@app.get("/api/profile/{student_id}")
async def get_profile(student_id: str):
    """Lấy hồ sơ học tập của học sinh."""
    try:
        profile = student_tracker.get_profile_for_api(student_id)
        return profile
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/profile")
async def update_profile(req: UpdateProfileRequest):
    """Cập nhật thông tin hồ sơ học sinh."""
    profile = student_tracker.load(req.student_id)
    if req.name:
        profile["name"] = req.name
    if req.grade:
        student_tracker.update_grade(req.student_id, req.grade, req.book_series)
    student_tracker.save(req.student_id)
    return {"success": True, "profile": student_tracker.get_profile_for_api(req.student_id)}


@app.get("/api/analytics/{student_id}")
async def get_analytics(student_id: str):
    """Thống kê học tập chi tiết."""
    profile = student_tracker.load(student_id)
    api_profile = student_tracker.get_profile_for_api(student_id)

    # Tính thêm thống kê
    total = profile["total_questions"]
    analytics = {
        **api_profile,
        "solve_ratio": round(profile["solve_questions"] / total, 2) if total > 0 else 0,
        "theory_ratio": round(profile["theory_questions"] / total, 2) if total > 0 else 0,
        "sessions": profile.get("sessions", 0),
        "weak_topics_count": len(profile["weak_topics"]),
        "topics_explored": len(profile["topic_frequency"]),
    }
    return analytics


@app.post("/api/search")
async def search_theory(req: SearchRequest):
    """Tìm kiếm lý thuyết liên quan đến một chủ đề."""
    results = search_engine.search(
        query=req.query,
        grade=req.grade,
        book_series=req.book_series,
        top_k=req.top_k,
    )
    return {"results": results, "total": len(results)}


@app.get("/api/data/stats")
async def data_stats():
    """Thống kê dữ liệu lý thuyết đã load."""
    return data_loader.get_stats()


@app.get("/api/data/grades")
async def get_grades():
    return {"grades": data_loader.get_grades()}


@app.get("/api/data/book-series")
async def get_book_series(grade: int = None):
    return {"book_series": data_loader.get_book_series(grade)}


@app.get("/api/students")
async def list_students():
    return {"students": student_tracker.list_students()}


# ─── Serve Frontend ─────────────────────────────────────────────────────────

if FRONTEND_DIR.exists():
    @app.get("/")
    async def serve_frontend():
        return FileResponse(FRONTEND_DIR / "index.html")

    # Serve static files nếu có
    if (FRONTEND_DIR / "static").exists():
        app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=[str(Path(__file__).parent)],
    )
