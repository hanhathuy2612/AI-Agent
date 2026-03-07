# PostgreSQL cho Kids Plan

Kế hoạch Kids được lưu vào bảng `saved_kids_plans` (tự tạo khi khởi động API).

## Cấu hình

1. Cài PostgreSQL và tạo database, ví dụ:

   ```bash
   createdb ai_agent
   ```

2. Đặt biến môi trường `DATABASE_URL`:

   ```bash
   export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/ai_agent"
   ```

   Mặc định (nếu không set): `postgresql://postgres:postgres@localhost:5432/ai_agent`

3. Chạy API; nếu kết nối DB lỗi, API vẫn chạy nhưng tính năng "Lưu vào máy chủ" / "Khôi phục từ máy chủ" sẽ báo lỗi.
