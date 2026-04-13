# 🎬 AI Media Factory (V5) - Fully Autonomous Multi-Agent System 🤖

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![AI Backend](https://img.shields.io/badge/AI-Groq%20%7C%20Gemini-orange.svg)
![Status](https://img.shields.io/badge/Status-Production%20Ready-success.svg)

**News2Video** là một dự án "Nhà máy AI Hoàn toàn Tự trị" (Autonomic AI Factory) được thiết kế theo tiêu chuẩn công nghiệp hiện đại. Hệ thống tự động thu thập tin tức thời sự rải rác từ các đầu báo RSS, cho đi qua dây chuyền **6 Tác nhân AI (6-Agent System)** để đánh giá, viết kịch bản, làm mềm nội dung, thiết kế âm thanh/hình ảnh, chỉnh sửa video, và đóng gói tài nguyên SEO hoàn thiện đem đăng tải lên TikTok / YouTube Shorts mà không cần con người can thiệp.

---

## 🏗 Kiến trúc Đa tác vụ: Sequential Pipeline

Khác với các hệ thống Multi-Agent dạng hội thoại vòng vo (Conversational Debate) thường gây lãng phí tokens, dự án này áp dụng kiến trúc **Sequential Pipeline (Dây chuyền lắp ráp)**. Output của AI trước là Input của AI sau. Các tác nhân này không chỉ gọi hàm API đơn giản, mà mang cấu trúc **True Agent (ReAct Loop)** đáp ứng chuẩn P.A.T.H:
- **P**erception (Nhận thức văn bản thô).
- **A**ction (Kích hoạt Tools: DuckDuckGo Search, DB Checker).
- **T**hinking (Suy luận tối đa 3 vòng lặp để chốt phương án).
- **H**istory (Lưu trữ lịch sử ngữ cảnh tự sửa lỗi).

## 🧩 Hệ sinh thái 6 Tác nhân (The 6-Agent Ecosystem)

Hệ thống được chia làm 3 Block / Node chính:

### Block 1: Thu Thập & Chọn Lọc (Scraper Node)
* **🕵️ Curation Agent:** Nhận hàng trăm tin RSS đầu vào. Thay vì lọc từ khóa thủ công, tác nhân này suy luận bằng LLM xem nội dung "có tiềm năng viral hay không" (như tin chiến tranh, tin sốc toàn cầu) để duyệt bản tin đi tiếp hoặc loại bỏ.

### Block 2: Trái Tim Xử Lý (Brain Node)
* **✍️ Editor Agent:** Nhận nguồn tin thô. Nếu cảm thấy thiếu số liệu (như thương vong, thiệt hại tài sản), mô hình sẽ tự động kích hoạt Tool `ddgs` lên Web để search bù trừ thông tin và xuất ra bản thảo kịch bản MC hấp dẫn.
* **🛡️ QA Agent:** Một Auditor kiểm duyệt độc lập. Nó sẽ quét bản kịch bản của biên tập viên, đối chiếu các từ có khả năng gây cấm kênh (như "giết", "máu") trên máy chủ luật lệ mộc, và sửa đổi uyển chuyển thành "tử vong", "khốc liệt" để an toàn vượt qua trạm kiểm duyệt TikTok.
* **🎨 Director Agent:** Phân tích kịch bản MC thành một dải các Prompt mô tả chi tiết để phục vụ kỹ thuật sinh Hình ảnh AI (Text-to-Image).
* **⚙️ Producer Agent:** Kỹ thuật viên hệ thống nén mọi dữ liệu thành định dạng JSON cực chặt chẽ, đồng thời băm nhỏ cụm từ phục vụ làm Subtitles. Được trang bị thiết chế **Mult-LLM Fallback** (Tự động gạt sang Groq Llama3 nếu Google Gemini chết API).

### Block 3: Kết Xuất & Đăng Tải (Uploader Node)
* **🚀 Publisher Agent:** Quét kho Video `.mp4` đã được Render xong. Agent này sẽ tự suy luận nội dung, sử dụng Tool Web Search cập nhật "Trend TikTok đang hot hôm nay", viết tiêu đề giật gân, Hashtag viral và chốt khung giờ vàng. Thành phẩm cuối là file `_upload_ready.json` gắn liền Video định kỳ.

---

## 🛠 Hướng dẫn Cài đặt & Khởi chạy

**1. Khởi tạo Cơ sở dữ liệu:**
Chạy file `setup.sql` trong SQL Editor của hệ thống Supabase của bạn.

**2. Biến môi trường:**
Tạo file `.env` root và điền các khóa quan trọng (tham khảo `.env.example`):
- `SUPABASE_URL` / `SUPABASE_KEY`
- `GROQ_API_KEY` (Cho 5 con AI Llama-3.3-70b)
- `GEMINI_API_KEY` (Cho bộ định dạng Producer Gemini-2.0-Flash)

**3. Tải các gói thư viện phụ thuộc:**
Khuyến cáo sử dụng Python 3.10 trở lên.
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

**4. Khởi động Nhà máy:**
```bash
python main.py
```
> Hãy ngồi nhâm nhi cafe và theo dõi màn hình Console khi các Agent tự động tranh luận, tra Web Search và in ra log `[QA THINKING]`, `[Editor ACT]`, `[SUCCESS] Render hoàn tất` một cách trơn tru!
