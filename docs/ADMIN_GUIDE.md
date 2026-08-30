# Hướng dẫn quản trị ứng dụng gia phả

## 1. Thiết lập lần đầu

Mở PowerShell tại thư mục dự án và chạy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\first_setup.ps1
```

Nhập tên dòng họ, tên quản trị viên, số điện thoại và PIN sáu số. PIN không hiện trên màn hình khi nhập.

Nếu muốn dùng dữ liệu giả để thử nghiệm thay vì tạo dữ liệu thật, chạy `manage.py seed_demo`. Không chạy lệnh này trên cơ sở dữ liệu gia đình đang sử dụng.

## 2. Chạy và dừng ứng dụng

Chạy:

```powershell
.\start_app.ps1
```

Màn hình hiển thị hai địa chỉ: `127.0.0.1` dùng trên máy chủ và địa chỉ Wi-Fi dùng trên điện thoại. Giữ cửa sổ PowerShell mở; nhấn `Ctrl+C` để dừng.

Nếu điện thoại không truy cập được, xác nhận Wi-Fi của Windows là mạng **Private**, sau đó mở PowerShell bằng **Run as administrator** và chạy `setup_firewall.ps1` một lần. Script không mở cổng trên mạng Public.

## 3. Nhập dữ liệu ban đầu

1. Đăng nhập bằng tài khoản quản trị.
2. Chọn **Quản lý dữ liệu → Thêm thành viên** để tạo thủy tổ đầu tiên.
3. Mở hồ sơ thủy tổ, chọn **Thêm con** hoặc **Thêm người thân**.
4. Nếu cả hai hồ sơ đã tồn tại, mở một hồ sơ và chọn **Liên kết người đã có**; sau đó chọn người còn lại và quan hệ cha/mẹ, con hoặc vợ/chồng. Quan hệ anh/chị/em được hệ thống suy ra khi họ có cha/mẹ chung.
5. Dùng **Chọn làm thủy tổ** nếu cần đổi điểm bắt đầu của cây.
6. Dùng **Chỉnh sửa** để thêm ngày sinh–mất, quê quán, ảnh và ngày giỗ.

Không thêm cha mẹ của người là vợ/chồng nếu không muốn mở rộng thông tin bên thông gia.

### Nhập nhiều người bằng Excel

1. Vào **Quản lý dữ liệu → Nhập từ Excel**.
2. Tải **Mẫu bổ sung vào cây hiện tại** nếu cần liên kết với người đã có; dùng **Mẫu nhập cây mới** nếu bắt đầu từ một cây trống.
3. Nhập mỗi người mới trên một dòng trong sheet **Thành viên**. Mã người như `P001` chỉ cần duy nhất trong file.
4. Khai báo liên kết tại sheet **Cha mẹ - Con** và **Vợ chồng**. Với mẫu bổ sung, mã `HT...` trong sheet **Danh mục** đại diện cho người đã có trong hệ thống.
5. Tải file lên và đọc bản xem trước. Nếu có lỗi, tải báo cáo, sửa đúng sheet/dòng/cột rồi kiểm tra lại.
6. Đọc kỹ các cảnh báo trùng tên. Hệ thống không tự gộp người trùng tên hoặc năm sinh.
7. Chỉ chọn **Xác nhận nhập dữ liệu** khi số người và quan hệ đã đúng.

Import Excel chỉ thêm dữ liệu, không sửa hoặc xóa hồ sơ hiện có. Ảnh, tài khoản và PIN không được nhập từ Excel. Hệ thống tự tạo một ZIP an toàn trong `media/backups` trước khi ghi và hủy toàn bộ lần nhập nếu có lỗi.

Không dùng workbook bên trong ZIP backup làm mẫu nhập; chức năng khôi phục backup và nhập Excel là hai luồng riêng biệt.

## 4. Quản lý tài khoản

Vào **Quản lý dữ liệu → Tài khoản** để:

- tạo tài khoản bằng số điện thoại và PIN sáu số;
- liên kết tài khoản với đúng hồ sơ trong cây;
- đặt lại PIN;
- khóa hoặc mở tài khoản;
- bỏ khóa tạm thời sau nhiều lần nhập sai.

Không thể tự khóa tài khoản đang đăng nhập. MVP giới hạn 10 tài khoản.

## 5. Sao lưu hằng tuần

1. Vào **Quản lý dữ liệu → Sao lưu & khôi phục**.
2. Chọn **Tải ZIP sao lưu**.
3. Chép tệp ZIP vừa tải sang USB hoặc ổ đĩa khác.
4. Không chỉnh sửa workbook Excel bên trong ZIP.

Ứng dụng cảnh báo nếu chưa sao lưu hoặc bản gần nhất đã quá bảy ngày.

## 6. Khôi phục

1. Chọn tệp ZIP do ứng dụng đã xuất.
2. Chọn **Kiểm tra tệp ZIP** và đọc số người, quan hệ, hôn nhân, ảnh.
3. Chỉ chọn **Xác nhận khôi phục** khi đúng gói cần dùng.

Khôi phục thay toàn bộ dữ liệu, không gộp hai cây. Trước khi thay dữ liệu, ứng dụng tự lưu thêm một bản an toàn của dữ liệu hiện tại trong thư mục `media/backups`.

## 7. Kiểm tra định kỳ

Mỗi tuần:

- mở trang chủ và kiểm tra ba ngày giỗ gần nhất;
- tải một bản ZIP và chép ra thiết bị khác;
- kiểm tra máy chủ còn đủ dung lượng;
- xác nhận điện thoại trong cùng Wi-Fi vẫn truy cập được.

Sau thay đổi lớn, tải ảnh cây hoặc PDF sơ đồ đang xem từ màn hình **Cây gia phả** để rà soát nhanh tên, các nhánh và bố cục trước khi in.

Trước lần sử dụng chính thức hoặc sau khi nâng cấp, đóng các thao tác quản trị đang mở rồi chạy:

```powershell
.\release_check.ps1
.\rehearse_backup.ps1
```

Lệnh đầu phải có `0 failure(s)`. Cảnh báo về secret và debug được chấp nhận khi ứng dụng chỉ chạy trong mạng gia đình; phải xử lý trước khi publish Internet. Cảnh báo mạng hoặc Firewall cần được xử lý trước khi thử bằng điện thoại.

Lệnh diễn tập tạo SQLite và thư mục ảnh tạm, khôi phục ZIP vào đó rồi xuất lại để đối chiếu. Dữ liệu đang dùng không bị thay đổi. Việc này không thay cho thao tác tải ZIP và chép sang USB hoặc ổ đĩa khác.

## 8. Xử lý sự cố nhanh

- **Không đăng nhập được:** kiểm tra đúng số điện thoại; quản trị viên khác có thể bỏ khóa hoặc đặt PIN mới.
- **Điện thoại không mở được:** giữ cửa sổ chạy ứng dụng, dùng đúng địa chỉ Wi-Fi, kiểm tra mạng Private và Firewall.
- **Cây sai nhánh:** mở hồ sơ liên quan, chọn **Sửa** cạnh cha mẹ, vợ/chồng hoặc con cái. Có thể thay người, đổi con ruột/con nuôi, sửa thông tin hôn nhân, gỡ liên kết hoặc dùng luồng **Thay loại quan hệ**. Gỡ liên kết không xóa hồ sơ của hai người.
- **Không thấy người trong danh sách liên kết:** danh sách chỉ hiện người hợp lệ. Vợ/chồng phải gồm một người trong họ và một người ngoài họ; mỗi người chỉ có một cha ruột, một cha nuôi, một mẹ ruột và một mẹ nuôi.
- **Excel báo lỗi:** tải báo cáo kiểm tra, sửa đúng sheet, dòng và cột được nêu; không đổi tên sheet hoặc tiêu đề cột.
- **Backup báo lỗi:** không cố sửa ZIP; dùng bản sao lưu trước đó. Dữ liệu hiện tại không bị đổi nếu kiểm tra hoặc khôi phục thất bại.
