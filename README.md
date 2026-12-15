---
title: ProctorAI
sdk: docker
app_port: 7860
pinned: false
---

# PROCTORAI – BẢN HOÀN CHỈNH CUỐI

Website Django cho đồ án CDIO “Phát hiện gian lận thi cử online”, tích hợp nguyên lý xử lý của mã AI gốc với luồng thi, bằng chứng và đánh giá của giảng viên.

## Chạy lần đầu trên Windows

Yêu cầu: Windows 10/11 64-bit, Python 3.11 64-bit, Chrome/Edge, camera, microphone, RAM tối thiểu 8 GB.

1. Giải nén ZIP vào một thư mục mới, ví dụ `D:\PROCTORAI_FINAL`.
2. Không chép đè lên các bản cũ.
3. Mở PowerShell trong thư mục vừa giải nén.
4. Chạy `./setup_windows.bat` (PowerShell dùng `./` hoặc `.\`).
5. Chờ đến khi xuất hiện `AI PIPELINE READY` và `HOAN TAT`; không bấm Ctrl+C khi đang tạo `.venv`.
6. Chạy `./run_windows.bat`.
7. Mở `http://127.0.0.1:8000`.

Những lần sau chỉ chạy `./run_windows.bat`.

## Tài khoản mẫu

| Vai trò | Tài khoản | Mật khẩu |
|---|---|---|
| Quản trị | `admin` | `Admin@123` |
| Giảng viên | `teacher` | `Teacher@123` |
| Sinh viên | `student` | `Student@123` |
| Báo cáo mẫu | `student2` | `Student@123` |

Sinh viên mới có thể tự đăng ký tại `/dang-ky/`. Sau đó admin phân công tại **Admin → Assignments**, hoặc chọn kỳ thi và dùng hành động **Phân công cho tất cả sinh viên**.

## Chức năng chính

- Đăng ký sinh viên: họ tên, mã sinh viên, email, giới tính, ngày sinh và mật khẩu.
- Một sinh viên có nhiều lượt thi theo `max_attempts`; chỉ lượt có điểm cao nhất là kết quả chính thức để giảng viên đánh giá. Các lượt khác vẫn được lưu đối soát.
- Admin thêm câu hỏi và đáp án ngay cùng một màn hình; thêm câu hỏi, phân công và quy tắc AI ngay trong kỳ thi.
- Autosave, đếm giờ, tự động nộp, chấm trắc nghiệm và đánh dấu câu.
- Phát hiện người/khuôn mặt, nhiều người, hướng đầu, ánh mắt, miệng, tiếng ồn, điện thoại, sách, laptop và máy tính cầm tay.
- Ghi nhận rời tab, thoát toàn màn hình, tắt camera, mất mạng và copy/paste.
- Lưu ảnh bằng chứng, SHA-256, confidence, số lần xuất hiện và điểm nghi vấn.
- Giảng viên xác nhận, bác bỏ hoặc yêu cầu xem thêm từng cảnh báo; kết luận cuối và xuất Excel.
- Nhãn `cheating` tổng quát của model custom bị loại bỏ vì có tỷ lệ báo sai cao; kết luận dựa trên các dấu hiệu cụ thể và giảng viên.

## Các file Windows

- `setup_windows.bat`: tạo `.venv`, cài thư viện, migrate, tạo dữ liệu mẫu và kiểm tra AI.
- `run_windows.bat`: migrate an toàn rồi chạy website có AI.
- `run_without_ai_windows.bat`: chạy nghiệp vụ web khi cần chẩn đoán AI.
- `check_ai_windows.bat`: kiểm tra Torch/OpenCV/Dlib/Ultralytics/model.
- `test_webcam_windows.bat`: kiểm tra AI trực tiếp bằng webcam, không mở web.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

AI chỉ đưa ra cảnh báo nghi vấn. Giảng viên phải xem bằng chứng trước khi kết luận. Khi triển khai thực tế cần HTTPS, PostgreSQL, tắt DEBUG, thay SECRET_KEY và kiểm thử tải nhiều sinh viên đồng thời.

## Triển khai (production)

Camera/micro của trình duyệt chỉ hoạt động trên **HTTPS** (trừ `localhost`), nên cần tên miền có chứng chỉ TLS (reverse proxy/PaaS cung cấp và gửi `X-Forwarded-Proto`).

1. Sao chép `.env.example` và đặt biến môi trường trên máy chủ/nền tảng: `DJANGO_SECRET_KEY` (bắt buộc), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://tên-miền`. `DJANGO_DEBUG` mặc định là `0`; các file `.bat` trên Windows tự đặt `DJANGO_DEBUG=1` để chạy cục bộ.
2. Build và chạy bằng Docker (đã gồm Torch CPU, dlib, YOLO/ONNX, gunicorn, tự `migrate`):

```bash
docker build -t proctorai .
docker run -d -p 8000:8000 --env-file .env -v proctorai-data:/data proctorai
docker exec -it <container> python manage.py createsuperuser
```

   Volume `/data` chứa `db.sqlite3` và ảnh bằng chứng (`media/`); hãy sao lưu định kỳ. Dùng PostgreSQL bằng cách đặt `DATABASE_URL=postgres://...`.
3. Không chạy `seed_demo` trên production (lệnh sẽ từ chối khi `DJANGO_DEBUG=0`).
4. Kiểm tra sống: `GET /healthz`.

Lưu ý vận hành:
- Chạy **một worker gunicorn** (nhiều luồng): pipeline AI giữ trạng thái theo từng phiên thi trong RAM, nhiều worker sẽ làm mất tính liên tục. Suy luận AI được tuần tự hóa (~0,5 giây/khung CPU, mỗi sinh viên gửi 1 khung/giây), vì vậy một máy CPU chỉ phục vụ được một số ít thí sinh đồng thời; kiểm thử tải trước kỳ thi thật và tăng CPU/tách máy chủ AI nếu cần.
- Ảnh bằng chứng chỉ phục vụ qua `/media/...` cho giảng viên sở hữu kỳ thi và quản trị viên.
- Chạy không Docker: `pip install -r requirements.txt -r requirements-ai.txt` (+ Torch CPU, `dlib-bin` trên Linux), `python manage.py migrate`, `python manage.py collectstatic --noinput`, rồi `gunicorn config.wsgi --workers 1 --threads 8 --timeout 120`.