# Kế hoạch Nâng cấp: Biến Editor thành True Agent theo chuẩn P.A.T.H

## 1. Mục tiêu và Lý do
Hiện tại `editor_agent.py` chỉ là một LLM Node (Nhận text -> Trả text). Để báo cáo môn học Đạt điểm tuyệt đối ở khía cạnh thiết kế "Tác nhân tự trị", ta sẽ tiến hóa Editor này thỏa mãn 4 tiêu chí:

Nhận thức (**P**erception): Đọc biến RSS gốc.
Hành động (**A**ction): Gọi công cụ *Web Search* để lấy thêm dữ liệu.
Tư duy (**T**hinking): Tự quan sát xem dữ liệu có sơ sài không, nếu có tự động yêu cầu dùng Search, tự quan sát kết quả Search để viết bài.
Ký ức (**H**istory): Nạp toàn bộ vòng lặp giao tiếp (Lịch sử hội thoại công cụ) để nhớ đã tìm kiếm gì.

## 2. Phần Cần Người Dùng Bổ Sung (User Review Required)
> [!IMPORTANT]
> Phương án nâng cấp này cần cài thêm 1 thư viện mã nguồn mở vào môi trường của bạn: `duckduckgo-search`. Đây là thư viện cào kết quả tìm kiếm (như Google) nhưng hoàn toàn miễn phí, không bắt bạn phải đi đăng ký API Key phức tạp nào cả. Bạn đồng ý cài thêm thư viện này chứ?

## 3. Kiến trúc Thay đổi (Proposed Changes)

### [MODIFY] `requirements.txt`
- Thêm `duckduckgo-search>=5.0.0` vào danh sách cài đặt.

### [MODIFY] `modules/agents/editor_agent.py`
Sẽ viết lại hoàn toàn cơ chế chạy của Editor Agent (Chuyển sang dùng Tool Calling API của Groq):
- **Bổ sung Tool Function:** Xây dựng hàm `search_web_tool(query)` dùng thư viện DuckDuckGo.
- **Xây dựng Vòng lặp ReAct (Reason/Act):** 
  - Khởi tạo lịch sử `messages` (History).
  - Khai báo các `tools` cho LLaMA-3.
  - Vòng lặp `while/for` (Tối đa 3 bước): 
    - LLM suy nghĩ -> Quyết định gọi Tool hay Ra bài luôn.
    - Nếu gọi Tool: Chạy hàm `search_web_tool` -> Gắn kết quả vào History.
    - LLM đọc kết quả -> Ra Kịch bản cuối.

Điều này biến file `editor_agent.py` của bạn trở thành bài mẫu (Sample) kinh điển nhất cho việc triển khai AI Agent từ số 0 mà không lệ thuộc vào LangChain!

## 4. Kiểm tra và Nghiệm thu (Verification)
- Khởi chạy thử hệ thống.
- In Log ra Terminal rõ ràng: Khi nào Agent suy nghĩ, khi nào Agent dùng Tool Search, Query nó đưa vào tìm kiếm là gì. 
- Log này cũng chính là thứ bạn bỏ vào báo cáo ở phần (Minh chứng thực hiện - Log chạy thử).
