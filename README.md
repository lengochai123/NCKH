# 🎓 Hệ Thống Gia Sư Toán AI — Multi-Agent

> Gia sư Toán thông minh cho học sinh lớp 6–12, tích hợp DeepSeek AI, tự động giải bài và dạy học cá nhân hóa. Chạy hoàn toàn trên trình duyệt, không cần server.

---

## ✨ Tính năng nổi bật

| Tính năng | Mô tả |
|---|---|
| 🔢 **Solution Agent** | Giải bài toán từng bước, trích dẫn lý thuyết từ sách giáo khoa |
| 📚 **Tutor Agent** | Dạy lý thuyết theo phong cách Socratic, cá nhân hóa từng học sinh |
| 🤖 **Tự động phân loại** | Tự nhận biết câu hỏi là "giải bài" hay "hỏi lý thuyết" |
| 📊 **Tracking học tập** | Ghi nhận điểm yếu, chủ đề hay hỏi, chương đã học |
| 🔍 **Tìm kiếm lý thuyết** | BM25 search trên 4.693 mục lý thuyết từ sách giáo khoa Việt Nam |
| 🧮 **Render LaTeX** | Hiển thị công thức toán học đẹp ngay trong chat |
| 💾 **Lưu tiến trình** | Hồ sơ học sinh lưu trên trình duyệt, không mất khi tắt tab |

---

## 📋 Yêu cầu

- **Python 3.8+** — chỉ dùng để chuyển đổi dữ liệu (một lần duy nhất)
- **Trình duyệt hiện đại** — Chrome, Edge, Firefox (phiên bản mới)
- **DeepSeek API Key** — đăng ký miễn phí tại [platform.deepseek.com](https://platform.deepseek.com)

---

## 🚀 Hướng dẫn cài đặt & chạy

### Bước 1 — Cài thư viện Python

```bash
pip install pandas
```

### Bước 2 — Chuyển đổi dữ liệu CSV sang JSON

Chạy lệnh này **một lần duy nhất** trong thư mục gốc của dự án:

```bash
cd NCKH_giasu
python convert_data.py
```

Kết quả: file `frontend/data.json` (~4MB) chứa toàn bộ lý thuyết Toán lớp 6–12.

> ⚠️ **Lưu ý:** Nếu bạn cập nhật file CSV trong thư mục `data/`, hãy chạy lại lệnh này.

### Bước 3 — Mở ứng dụng

**Cách 1 — Mở trực tiếp** (đơn giản nhất):

```
Mở file:  frontend/index.html  bằng trình duyệt Chrome/Edge
```

**Cách 2 — Dùng HTTP server** (nếu trình duyệt báo lỗi CORS):

```bash
# Trong thư mục NCKH_giasu/
python -m http.server 8080
```
Sau đó mở: [http://localhost:8080/frontend/](http://localhost:8080/frontend/)

### Bước 4 — Nhập API Key

Lần đầu mở, hệ thống sẽ hiện popup yêu cầu nhập **DeepSeek API Key**:

1. Truy cập [platform.deepseek.com](https://platform.deepseek.com) → Đăng ký tài khoản
2. Vào **API Keys** → Tạo key mới
3. Copy key (dạng `sk-xxxxxxxxxxxxxxxx`) → Dán vào ô nhập trong ứng dụng
4. Nhấn **"Lưu & Bắt đầu học"**

> 🔒 API key được lưu trong `localStorage` của trình duyệt, **không gửi đến đâu ngoài DeepSeek**.

---

## 🖥️ Hướng dẫn sử dụng

### Giao diện chính

```
┌──────────────────────┬──────────────────────────────────────────┐
│      SIDEBAR         │            CHAT CHÍNH                    │
│                      │                                          │
│  • Tên học sinh      │  [Tin nhắn học sinh]          👤         │
│  • Chọn lớp (6-12)   │                                          │
│  • Bộ sách           │  📚 [Gia sư giải thích]                  │
│  • Chế độ học        │     [Câu hỏi gợi mở...]                  │
│                      │                                          │
│  📊 Hồ sơ học tập:   │  ✏️ [Solution Agent giải bài]            │
│  • Chủ đề hay hỏi    │     Bước 1: ...                          │
│  • Điểm yếu          │     Bước 2: ...                          │
│  • Chương đã học     │                                          │
│                      │  [Nhập câu hỏi...] [➤]                  │
└──────────────────────┴──────────────────────────────────────────┘
```

### Cách đặt câu hỏi

**Giải bài toán:**
```
Giải phương trình: x² - 5x + 6 = 0
Tính diện tích hình thang có đáy lớn 10cm, đáy nhỏ 6cm, chiều cao 4cm
Tìm x biết: 2x + 3 = 11
Chứng minh tổng 3 góc trong tam giác bằng 180°
```

**Hỏi lý thuyết:**
```
Đạo hàm là gì? Giải thích trực quan cho em
Em chưa hiểu tính đơn điệu của hàm số
Phân biệt hàm số đồng biến và nghịch biến
Công thức nghiệm của phương trình bậc hai là gì?
```

**Ôn tập:**
```
Ôn tập phương trình bậc hai giúp em
Tóm tắt lý thuyết về đường tròn cho em
```

### Chế độ học

| Chế độ | Khi nào dùng |
|---|---|
| 🤖 **Tự động** | Hệ thống tự nhận biết — phù hợp cho hầu hết trường hợp |
| 📚 **Lý thuyết** | Khi muốn hỏi khái niệm, ôn tập, giải thích định lý |
| ✏️ **Giải bài** | Khi có bài toán cụ thể cần giải từng bước |

### Sidebar — Hồ sơ học tập

- **Chủ đề hay hỏi**: Những chủ đề em hỏi nhiều nhất (tự động cập nhật)
- **Cần cải thiện**: Điểm yếu được phát hiện qua các câu hỏi
- **Chương đã học**: Các chương lý thuyết đã được học đến
- **🔑 Đổi API Key**: Cập nhật hoặc thay đổi key
- **🗑 Xoá hồ sơ**: Xoá dữ liệu học tập và bắt đầu lại

---

## 🏗️ Kiến trúc hệ thống

```
                     ┌─────────────────────┐
                     │   frontend/index.html│
                     │   (Toàn bộ logic JS) │
                     └─────────┬───────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
    ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐
    │  Data Loader │  │   Orchestrator│  │ Student Tracker │
    │ (data.json)  │  │ (Intent Router│  │ (localStorage)  │
    └──────┬───────┘  └──────┬───────┘  └─────────────────┘
           │                 │
           ▼          ┌──────┴──────┐
    ┌────────────┐    ▼             ▼
    │   BM25     │ ┌──────────┐ ┌──────────┐
    │  Search    │ │ Solution │ │  Tutor   │
    │  Engine   ◄├─│  Agent   │ │  Agent   │
    └────────────┘ └────┬─────┘ └────┬─────┘
                        │             │
                        └──────┬──────┘
                               ▼
                    ┌──────────────────────┐
                    │    DeepSeek API      │
                    │  (deepseek-chat)     │
                    │ api.deepseek.com     │
                    └──────────────────────┘
```

### Các thành phần

| Thành phần | File | Mô tả |
|---|---|---|
| **Convert Script** | `convert_data.py` | Chuyển CSV → JSON |
| **Frontend App** | `frontend/index.html` | Toàn bộ ứng dụng (897 dòng JS) |
| **Theory Data** | `frontend/data.json` | 4.693 mục lý thuyết đã index |
| **Raw Data** | `data/*.csv` | Nguồn dữ liệu gốc |

### Luồng xử lý một câu hỏi

```
Học sinh gõ câu hỏi
        │
        ▼
Orchestrator phân loại intent
(keyword matching + heuristic)
        │
   ┌────┴────┐
   ▼         ▼
"giải bài" "lý thuyết"
   │         │
   ▼         ▼
Solution   Tutor
Agent      Agent
   │         │
   └────┬────┘
        ▼
BM25 Search → Lấy lý thuyết liên quan từ data.json
        │
        ▼
Build prompt = System + Hồ sơ học sinh + Lý thuyết + Câu hỏi
        │
        ▼
Gọi DeepSeek API (JSON mode)
        │
        ▼
Parse kết quả → Cập nhật Student Tracker → Render chat
```

---

## 📂 Cấu trúc thư mục

```
NCKH_giasu/
│
├── 📄 convert_data.py          ← Chạy để tạo data.json
├── 📄 README.md                ← File này
├── 📄 .env.example             ← Mẫu cấu hình (dành cho backend)
│
├── 📁 data/                    ← Dữ liệu lý thuyết gốc (CSV)
│   ├── lý thuyết - 6,7.csv    (lớp 6–7)
│   ├── lý thuyết - 8,9.csv    (lớp 8–9)
│   ├── lý thuyết - 10,12.csv  (lớp 10–12)
│   └── lý thuyết - 11.csv     (lớp 11)
│
├── 📁 frontend/                ← Ứng dụng web
│   ├── index.html              ← Mở file này để dùng
│   └── data.json               ← Sinh ra bởi convert_data.py
│
├── 📁 backend/                 ← (Tuỳ chọn) FastAPI backend
│   ├── main.py
│   ├── requirements.txt
│   ├── agents/
│   │   ├── solution_agent.py
│   │   ├── tutor_agent.py
│   │   └── orchestrator.py
│   └── core/
│       ├── data_loader.py
│       ├── search.py
│       └── student_tracker.py
│
└── 📁 students/                ← (Dành cho backend) Hồ sơ học sinh
```

---

## 📚 Dữ liệu lý thuyết

| File CSV | Lớp | Số mục |
|---|---|---|
| lý thuyết - 6,7.csv | 6, 7 | ~2.304 |
| lý thuyết - 8,9.csv | 8, 9 | ~2.556 |
| lý thuyết - 10,12.csv | 10, 12 | ~1.442 |
| lý thuyết - 11.csv | 11 | ~984 |
| **Tổng** | **6–12** | **~4.693** |

**Bộ sách được hỗ trợ:**
- Kết nối tri thức với cuộc sống
- Cánh Diều
- Chân Trời Sáng Tạo

**Các loại nội dung:** Định nghĩa · Định lý · Công thức · Nhận xét · Phương pháp · Ví dụ

---

## ❓ Câu hỏi thường gặp

**Q: Tôi không thấy popup nhập API key?**
> Nhấn nút **🔑 Đổi API Key** ở góc dưới bên trái sidebar.

**Q: Trình duyệt báo lỗi "Failed to fetch data.json"?**
> Bạn cần chạy qua HTTP server thay vì mở file trực tiếp:
> ```bash
> python -m http.server 8080
> ```
> Sau đó mở: `http://localhost:8080/frontend/`

**Q: Lỗi "401 Unauthorized" từ DeepSeek?**
> API key không hợp lệ hoặc đã hết hạn. Vào [platform.deepseek.com](https://platform.deepseek.com) để tạo key mới.

**Q: Lỗi "429 Too Many Requests"?**
> Tài khoản DeepSeek đã vượt giới hạn request. Chờ vài giây rồi thử lại, hoặc nạp thêm credits.

**Q: Công thức toán học không hiển thị đẹp?**
> Đảm bảo trình duyệt đã load xong (có thể thử reload trang). KaTeX cần thời gian khởi động lần đầu.

**Q: Muốn thêm dữ liệu lý thuyết mới?**
> Thêm file CSV vào thư mục `data/` theo đúng cấu trúc cột:
> ```
> book_series, grade, chapter, lesson, section, type, content, keywords
> ```
> Sau đó chạy lại `python convert_data.py`.

**Q: Dữ liệu học sinh có bị mất không?**
> Dữ liệu lưu trong `localStorage` của trình duyệt. Xoá cache trình duyệt = mất dữ liệu. Không bị mất khi tắt tab hoặc restart máy.

---

## 🛠️ Tuỳ chọn nâng cao — Chạy với Backend FastAPI

Nếu muốn chạy với backend Python đầy đủ (lưu dữ liệu học sinh dưới dạng file JSON thay vì localStorage):

```bash
# 1. Cài đặt
cd backend
pip install -r requirements.txt

# 2. Tạo file .env
cp ../.env.example ../.env
# Mở .env và điền DEEPSEEK_API_KEY của bạn

# 3. Chạy server
python main.py
```

Mở: [http://localhost:8000](http://localhost:8000)

**API Endpoints:**

| Method | Endpoint | Mô tả |
|---|---|---|
| `POST` | `/api/chat` | Gửi câu hỏi, nhận lời giải |
| `GET` | `/api/profile/{id}` | Lấy hồ sơ học sinh |
| `PUT` | `/api/profile` | Cập nhật hồ sơ |
| `GET` | `/api/analytics/{id}` | Thống kê học tập |
| `POST` | `/api/search` | Tìm kiếm lý thuyết |
| `GET` | `/api/data/stats` | Thống kê dữ liệu |

---

## 📝 Ghi chú kỹ thuật

- **Model AI:** `deepseek-chat` (DeepSeek-V3) — mặc định; có thể đổi sang `deepseek-reasoner` trong code
- **Search:** BM25-like scoring, ưu tiên content (×3) > keywords (×2) > chapter/lesson (×1)
- **Intent routing:** Keyword matching nhanh, không tốn API call
- **Response format:** JSON mode (`response_format: { type: "json_object" }`) để parse ổn định
- **LaTeX rendering:** KaTeX — hỗ trợ `$...$` (inline) và `$$...$$` (block)
- **Markdown:** Marked.js — hỗ trợ bảng, code block, bold, italic

---

## 📄 Giấy phép

Dự án phát triển cho mục đích nghiên cứu khoa học (NCKH). Dữ liệu lý thuyết trích xuất từ sách giáo khoa Toán phổ thông Việt Nam.
