# Kế hoạch triển khai ứng dụng cây gia phả

Kế hoạch này triển khai các yêu cầu trong `PRODUCT_REQUIREMENTS.md`. Chủ sản phẩm đã yêu cầu chuyển từ mock-up sang triển khai ngày 25/08/2026; kiểm chứng với người cao tuổi vẫn là cổng duyệt bắt buộc trước khi phát hành sử dụng chính thức.

## 1. Quyết định đã chốt

- Ứng dụng web tiếng Việt, mobile-first.
- MVP chạy thủ công trên máy Windows trong mạng Wi-Fi gia đình; chưa truy cập từ Internet.
- Đăng nhập bằng số điện thoại và PIN sáu chữ số.
- Quản trị viên tạo tài khoản; thành viên chỉ xem.
- Một dòng họ, một thủy tổ; chỉ mở rộng hậu duệ và gắn vợ/chồng.
- Tối đa 500 người, 10 tài khoản và 200 ảnh đại diện.
- Nhắc ngày giỗ âm/dương trong ứng dụng cho 30 ngày tới.
- Sao lưu là ZIP gồm Excel và ảnh; khôi phục backup thay toàn bộ dữ liệu. Nhập Excel là luồng riêng để thêm nhiều người và quan hệ.
- Quản trị viên chạy ứng dụng và giữ thêm bản sao lưu ngoài máy chủ.
- Album, đề nghị chỉnh sửa, SMS và publish Internet nằm sau MVP.

## 2. Kiến trúc mục tiêu

- Python 3.12 và Django 5.2 LTS.
- Giao diện render phía máy chủ; JavaScript chỉ dùng cho cây và tương tác cần thiết.
- SQLite cho giai đoạn mạng gia đình.
- Waitress chạy thủ công trên Windows.
- `family-chart` được đóng gói local để hiển thị cây.
- `lunar-vn` nằm sau lớp adapter và có bộ ngày kiểm chứng riêng.
- Cấu hình cơ sở dữ liệu, host, secret và media qua biến môi trường để chuẩn bị cho giai đoạn Internet.

## 3. Các giai đoạn thực hiện

### Giai đoạn 0 — Chốt yêu cầu

Kết quả:

- Hoàn thiện `PRODUCT_REQUIREMENTS.md` và tài liệu này.
- Ghi rõ phạm vi MVP, quyền người dùng, quy mô, lịch âm và backup.

Điều kiện hoàn thành:

- Không còn quyết định sản phẩm quan trọng chưa được chốt trước mock-up.

### Giai đoạn 1 — Mock-up tương tác

Kết quả:

- Prototype mobile-first tại `mockups/index.html`.
- Chín màn hình: đăng nhập, trang chủ, cây, tìm người, hồ sơ, ngày giỗ, quản lý, thêm con và sao lưu.
- Hai tài khoản mẫu để kiểm tra vai trò thành viên và quản trị viên.
- Các luồng tìm người, xem cây, xem ngày giỗ, thêm con và khôi phục hoạt động bằng dữ liệu giả.
- Responsive tại 390 px và 768 px.

Điều kiện hoàn thành kỹ thuật:

- Không có lỗi JavaScript hoặc liên kết điều hướng hỏng.
- Nút chính cao ít nhất 52 px, vùng chạm ít nhất 44 px và chữ cơ bản 18 px.
- Có trạng thái PIN sai, tài khoản khóa, dữ liệu trống, xác nhận và thành công.
- Thành viên không thấy chức năng chỉnh sửa.

### Giai đoạn 2 — Kiểm chứng với người dùng

Thử prototype với ít nhất hai người cao tuổi trên điện thoại thật. Mỗi người thực hiện:

1. Đăng nhập.
2. Tìm và mở hồ sơ một người.
3. Nhận biết cha mẹ, vợ/chồng và con cái.
4. Xem ngày giỗ sắp tới.
5. Quay về trang chủ.

Ghi số lần bấm sai, điểm dừng quá ba giây, nội dung gây khó hiểu và trợ giúp cần thiết.

Điều kiện hoàn thành:

- Cả hai người hoàn thành tác vụ cốt lõi mà không cần trợ giúp đáng kể.
- Các vấn đề về luồng, chữ và vùng bấm đã được sửa trong mock-up.
- Người phụ trách sản phẩm duyệt mock-up trước khi bắt đầu backend.

### Giai đoạn 3 — Nền tảng và mô hình dữ liệu

Kết quả:

- Khởi tạo Django, SQLite, kiểm thử tự động và cấu hình môi trường.
- Mô hình người, ngày không đầy đủ, cha/mẹ-con, hôn nhân, tài khoản, vai trò và xoá mềm.
- UUID cho mọi người và quan hệ.
- Ràng buộc chống vòng lặp, tự liên kết và quan hệ trùng.
- Dữ liệu mẫu nhiều thế hệ và nhiều cuộc hôn nhân.

Điều kiện hoàn thành:

- Kiểm thử chứng minh không thể tạo vòng lặp tổ tiên.
- Quan hệ được cập nhật nhất quán ở cả hai phía.
- Thành viên không thể thay đổi dữ liệu qua giao diện hoặc request trực tiếp.

### Giai đoạn 4 — Trải nghiệm xem và quản trị

Kết quả:

- Chuyển thiết kế đã duyệt thành template Django.
- Đăng nhập số điện thoại/PIN, giới hạn thử sai, khóa và đặt lại PIN.
- Trang chủ, cây theo nhánh/người trung tâm, hồ sơ và tìm kiếm không dấu.
- Luồng quản trị thêm/sửa người và quan hệ.
- Xoá mềm, thùng rác và khôi phục.

Điều kiện hoàn thành:

- Các luồng đã duyệt trong mock-up hoạt động với dữ liệu thật.
- Quản trị viên thêm con trong tối đa ba bước chính.
- Cây 500 người điều hướng được trên điện thoại trong mạng LAN.

### Giai đoạn 5 — Lịch âm, sao lưu và xuất bản

Kết quả:

- Adapter chuyển đổi âm/dương theo UTC+7.
- Danh sách ngày giỗ hôm nay, 7 ngày và 30 ngày.
- ZIP backup gồm workbook có phiên bản schema và thư mục ảnh.
- Khôi phục theo quy trình kiểm tra, xem trước, xác nhận và rollback khi lỗi.
- Cảnh báo backup quá bảy ngày.
- Xuất cây hoặc nhánh thành PDF/PNG.

Quy tắc lịch:

- Ngày giỗ tháng nhuận dùng đúng tháng nhuận nếu năm đó có; nếu không có thì dùng tháng thường cùng số.
- Ngày 30 trong tháng âm chỉ có 29 ngày được đưa về ngày cuối tháng.
- Ngày lịch sử ngoài phạm vi chuyển đổi vẫn được lưu và hiển thị như đã nhập.

Điều kiện hoàn thành:

- Bộ ngày kiểm chứng âm/dương chạy thành công.
- Backup round-trip giữ đủ người, quan hệ, tiếng Việt và ảnh.
- Gói lỗi không làm thay đổi dữ liệu hiện tại.
- Tệp PDF/PNG không cắt mất tên ở khổ giấy đã chọn.

### Giai đoạn 6 — Phát hành mạng gia đình

Kết quả:

- Script chạy Waitress thủ công và hiển thị địa chỉ LAN.
- Hướng dẫn Windows Firewall, IP máy chủ và dừng/khởi động ứng dụng.
- Hướng dẫn một trang cho quản trị viên.
- Diễn tập backup và khôi phục trên máy thử nghiệm.

Điều kiện hoàn thành:

- Điện thoại và máy tính bảng trong cùng Wi-Fi truy cập được.
- Không còn lỗi nghiêm trọng về mất dữ liệu, sai quan hệ hoặc vượt quyền.
- Quản trị viên tự chạy ứng dụng, xuất backup và lưu ra thiết bị khác.

### Giai đoạn 7 — Publish Internet sau MVP

Chỉ bắt đầu sau một kế hoạch bảo mật riêng:

- Chuyển SQLite sang PostgreSQL.
- Triển khai HTTPS và reverse proxy.
- Bật secure cookie, bảo vệ CSRF và rate limit ở hạ tầng.
- Tự động hóa backup và giám sát.
- Đánh giá lại PIN, OTP/SMS và chi phí vận hành.
- Thực hiện kiểm tra bảo mật trước khi mở public.

## 4. Giao diện kỹ thuật dự kiến

Các tuyến chính:

- `/login`
- `/`
- `/tree`
- `/people/search`
- `/people/<uuid>`
- `/anniversaries`
- `/admin-family`
- `/backup/`
- `/backup/export/`

Endpoint cây trả danh sách `nodes` và `relationships` thuộc nhánh đang xem. Mọi thao tác thay đổi dùng POST, CSRF và kiểm tra vai trò quản trị viên phía máy chủ.

Workbook backup gồm:

- `Metadata`
- `People`
- `ParentChild`
- `Marriages`
- `Accounts`
- `Photos`

Workbook và ZIP chứa `schema_version`. Dữ liệu tài khoản không chứa PIN hoặc mã băm; tài khoản phục hồi sang máy mới phải được quản trị viên cấp PIN lại.

## 5. Chiến lược kiểm thử

- **Đơn vị:** quan hệ, vòng lặp, ngày không đầy đủ, lịch âm và quyền.
- **Tích hợp:** thêm/sửa/xoá/khôi phục người, đăng nhập, tìm kiếm và backup.
- **Đầu cuối:** hành trình thành viên và quản trị viên trên điện thoại, máy tính bảng và desktop.
- **Bảo mật:** CSRF, vượt quyền, thử PIN liên tục, tệp ZIP lỗi và đường dẫn nguy hiểm.
- **Dữ liệu:** 500 người, 200 ảnh, trùng tên, nhiều hôn nhân và tiếng Việt.
- **Khả năng truy cập:** cỡ chữ lớn, tương phản, bàn phím và nhãn trình đọc màn hình.
- **Khả năng sử dụng:** kiểm chứng trực tiếp với ít nhất hai người cao tuổi.

## 6. Rủi ro và giảm thiểu

| Rủi ro | Giảm thiểu |
| --- | --- |
| Cây lớn khó đọc trên điện thoại | Mặc định xem theo nhánh/người trung tâm, có zoom và reset |
| Nhập sai làm hỏng quan hệ | Kiểm tra vòng lặp, cảnh báo trùng, xác nhận và xoá mềm |
| Trùng tên bị ghép nhầm | Hiển thị ảnh, năm sinh và cha mẹ khi chọn người |
| Mất dữ liệu | ZIP backup, cảnh báo quá hạn, rollback và lưu thêm ngoài máy chủ |
| Sai ngày âm/dương | Adapter riêng và bộ ngày đối chiếu |
| PIN sáu số bị thử đoán | Giới hạn thử sai, khóa tài khoản và chỉ dùng LAN trong MVP |
| Giao diện khó dùng với người già | Kiểm chứng mock-up trước backend và sửa theo quan sát |

## 7. Trạng thái và bước tiếp theo

- Yêu cầu và quyết định sản phẩm: đã chốt.
- Mock-up tương tác: đã triển khai tại `mockups/index.html` và đã qua kiểm tra kỹ thuật ở 390 px và 768 px.
- Kiểm chứng với người cao tuổi: chờ thực hiện trên thiết bị thật.
- Giai đoạn 3 — nền tảng và mô hình dữ liệu: đã triển khai, có migration và kiểm thử tự động.
- Giai đoạn 4 — trải nghiệm xem và quản trị: đã triển khai chỉnh sửa, xoá mềm, khôi phục, cha/mẹ, vợ/chồng, quan hệ anh/chị/em suy ra từ cha/mẹ chung, chọn thủy tổ, tài khoản, khóa và đặt lại PIN.
- Cây tương tác: đã tích hợp `family-chart` 0.9.0 và D3 7.9.0 đóng gói local; khối quan hệ gần server-rendered được giữ làm fallback dễ đọc.
- Giai đoạn 5 — lịch âm và backup: danh sách 30 ngày, bộ ngày kiểm chứng, ZIP chứa Excel + ảnh, xem trước, bản an toàn trước khôi phục và rollback giao dịch đã triển khai. Xuất toàn cây hoặc nhánh thành PNG và xuất sơ đồ tương tác đang xem thành PDF đã triển khai, kiểm tra trực quan.
- Nhập Excel hàng loạt: hai mẫu cây mới/bổ sung, mã tham chiếu người hiện có, xem trước lỗi/cảnh báo, báo cáo Excel, backup an toàn và import giao dịch đã triển khai.
- Quy mô MVP: kiểm thử tự động bao phủ giới hạn 500 người, 10 tài khoản và 200 ảnh.
- Hiệu năng cây: dữ liệu cây 500 người được dựng bằng đúng ba truy vấn cơ sở dữ liệu; không còn truy vấn lặp theo từng người.
- Responsive kỹ thuật: trang cây đạt phép đo ở 390 px và 768 px, chữ 18 px, không tràn ngang và vùng bấm nhỏ nhất trên 44 px.
- Preflight phát hành: lệnh tự động kiểm tra migration, thư mục ghi dữ liệu, giới hạn 500/10/200, thủy tổ, quản trị viên, static offline và ZIP; lần chạy ngày 25/08/2026 đạt 0 lỗi.
- Backup: diễn tập khôi phục và xuất lại trong SQLite/media tạm đã đạt, không thay đổi dữ liệu đang dùng.
- Kiểm thử tự động: 31/31 kiểm thử đạt, Django system check không có lỗi.
- Giai đoạn 6 — phát hành mạng gia đình: đã có thiết lập lần đầu, Waitress, địa chỉ LAN, Firewall chỉ cho mạng Private và hướng dẫn quản trị. Máy hiện tại chưa đặt Wi-Fi ở loại Private và chưa bật rule TCP 8000; thử trên điện thoại/máy khác chưa hoàn tất.
- Bước tiếp theo: đặt Wi-Fi máy chủ thành Private, chạy `setup_firewall.ps1` bằng quyền Administrator, sau đó thực hiện `USER_ACCEPTANCE_TEST.md` với hai người cao tuổi trên thiết bị thật.
