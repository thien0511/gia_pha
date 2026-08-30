# Ứng dụng cây gia phả

Dự án hướng tới một ứng dụng cây gia phả tiếng Việt đơn giản, an toàn và dễ sử dụng với người cao tuổi.

## Tài liệu dự án

- [Yêu cầu sản phẩm](docs/PRODUCT_REQUIREMENTS.md): mục tiêu, người dùng, phạm vi MVP, nguyên tắc trải nghiệm và quy tắc dữ liệu.
- [Kế hoạch triển khai](docs/IMPLEMENTATION_PLAN.md): giả định, quyết định cần chốt, các giai đoạn, tiêu chí hoàn thành, kiểm thử và rủi ro.
- [Hướng dẫn kiểm chứng mock-up](docs/MOCKUP_TEST_GUIDE.md): kịch bản và phiếu quan sát dành cho thử nghiệm với người cao tuổi.
- [Hướng dẫn quản trị](docs/ADMIN_GUIDE.md): thiết lập lần đầu, chạy LAN, tài khoản, nhập dữ liệu, backup và xử lý sự cố.
- [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG_GIA_PHA.pdf): sổ tay cho thành viên và quản trị viên; cũng có thể mở trực tiếp từ màn hình đăng nhập hoặc Trang chủ.
- [Phiếu nghiệm thu MVP](docs/USER_ACCEPTANCE_TEST.md): kiểm thử trên điện thoại/máy tính bảng với hai người cao tuổi và quản trị viên.

## Mock-up tương tác

Mở [mockups/index.html](mockups/index.html) bằng trình duyệt. Prototype không cần cài đặt và không sử dụng dữ liệu thật.

- Thành viên: `0912 345 678`, PIN `123456`.
- Quản trị viên: `0987 000 000`, PIN `654321`.

## Chạy ứng dụng Django

Yêu cầu: Windows và Python 3.12. Tại thư mục dự án, chạy PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\start_app.ps1
```

Để tạo dữ liệu gia đình thật thay cho tài khoản mẫu, bỏ lệnh `seed_demo` và chạy `first_setup.ps1` một lần trước `start_app.ps1`.

Sau đó mở `http://127.0.0.1:8000` trên máy chạy ứng dụng. Điện thoại trong cùng mạng Wi-Fi dùng địa chỉ LAN được in ra khi khởi động. Nhấn `Ctrl+C` để dừng.

Thông tin ứng dụng ở cuối mỗi trang mặc định hiển thị phiên bản `1.0.0` và bản quyền thuộc `Gia đình`. Có thể cấu hình lại bằng các biến môi trường `APP_NAME`, `APP_VERSION` và `APP_COPYRIGHT_HOLDER` trước khi khởi động.

Nếu điện thoại không truy cập được, mở PowerShell bằng **Run as administrator** và chạy một lần:

```powershell
.\setup_firewall.ps1
```

Script chỉ mở cổng 8000 cho mạng Windows có loại **Private**, không mở trên mạng Public.

Hai tài khoản mẫu dùng cùng thông tin đăng nhập với mock-up. Lệnh `seed_demo` có thể chạy lại mà không nhân đôi dữ liệu.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py check
.\release_check.ps1
.\rehearse_backup.ps1
```

`release_check.ps1` kiểm tra migration, quyền ghi, quy mô dữ liệu, thủy tổ, quản trị viên, thư viện cây local, khả năng tạo ZIP, trạng thái mạng Private và Firewall. `rehearse_backup.ps1` khôi phục rồi xuất lại ZIP trong cơ sở dữ liệu và thư mục ảnh tạm; lệnh không sửa dữ liệu đang dùng.

## Trạng thái

MVP local đã có đăng nhập số điện thoại/PIN, cây và tìm kiếm, lịch giỗ, hướng dẫn sử dụng trực tuyến/PDF, quản trị thành viên–quan hệ–tài khoản, xoá mềm, ZIP backup/khôi phục và xuất cây PNG/PDF. PDF sơ đồ được tạo từ chính cây tương tác đang hiển thị để giữ nguyên bố cục và kiểu dáng. Bộ 58 kiểm thử bao phủ quy mô 200 người, 10 tài khoản, 200 ảnh; cây 200 người được tạo bằng ba truy vấn và trang cây đạt phép đo kỹ thuật ở 390 px và 768 px. Diễn tập backup biệt lập đã đạt. Cổng duyệt còn lại là thử nghiệm trực tiếp với hai người cao tuổi và truy cập từ thiết bị thật trong mạng gia đình.
