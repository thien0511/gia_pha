# Phiếu nghiệm thu MVP với người cao tuổi

## Chuẩn bị

- Chạy ứng dụng trên máy Windows bằng `start_app.ps1`.
- Chạy `release_check.ps1` và bảo đảm có `0 failure(s)`; xử lý cảnh báo mạng Private/Firewall trước khi dùng điện thoại.
- Chạy `rehearse_backup.ps1` và bảo đảm diễn tập khôi phục biệt lập đạt.
- Dùng điện thoại thật trong cùng Wi-Fi, chiều rộng gần 390 px; kiểm tra thêm máy tính bảng gần 768 px.
- Tạo một tài khoản **Thành viên** riêng cho mỗi người thử. Không dùng quyền quản trị.
- Dùng dữ liệu giả hoặc dữ liệu gia đình đã được người phụ trách cho phép.
- Có hai người thử từ nhóm người dùng cao tuổi. Người quan sát không chỉ vị trí nút.

## Sáu tác vụ cốt lõi

Đọc đúng mục tiêu, không mô tả cách thao tác:

1. “Bác hãy đăng nhập vào gia phả.”
2. “Bác hãy tìm Nguyễn Văn Minh và mở hồ sơ người này.”
3. “Bác hãy cho biết cha mẹ, vợ/chồng và các con của ông Minh.”
4. “Bác hãy xem ông Minh ở trên cây gia phả.”
5. “Bác hãy xem những ngày giỗ trong 30 ngày tới.”
6. “Bác hãy quay về trang chủ.”

## Phiếu ghi cho từng người

| Tác vụ | Hoàn thành | Bấm sai | Dừng >3 giây | Cần trợ giúp | Nội dung gây khó hiểu |
| --- | --- | ---: | --- | --- | --- |
| Đăng nhập | Có / Không |  | Có / Không | Có / Không |  |
| Tìm người | Có / Không |  | Có / Không | Có / Không |  |
| Đọc quan hệ | Có / Không |  | Có / Không | Có / Không |  |
| Xem trên cây | Có / Không |  | Có / Không | Có / Không |  |
| Xem ngày giỗ | Có / Không |  | Có / Không | Có / Không |  |
| Về trang chủ | Có / Không |  | Có / Không | Có / Không |  |

Thiết bị: __________  Trình duyệt: __________  Cỡ chữ hệ thống: __________

## Câu hỏi sau thử nghiệm

- Chữ có dễ đọc không?
- Nút nào khó hiểu nhất?
- Có lúc nào không biết phải làm gì tiếp theo không?
- Có thông tin nào thừa hoặc còn thiếu?

## Kiểm tra quản trị viên

1. Tạo một tài khoản thành viên và đặt lại PIN.
2. Thêm một người con trong tối đa ba bước.
3. Thêm vợ/chồng và kiểm tra phía thông gia không tự mở rộng trên cây.
4. Xuất ZIP, chọn lại ZIP, kiểm tra bản xem trước rồi hủy.
5. Lặp lại khôi phục trên bản dữ liệu thử và xác nhận dữ liệu giữ nguyên sau round-trip.
6. Tải ảnh PNG toàn cây và một nhánh; mở ảnh, kiểm tra không cắt tên.
7. Tải PDF sơ đồ đang xem; mở PDF và đối chiếu thẻ người, đường nối, màu sắc, trạng thái đang chọn với cây trên màn hình.

## Điều kiện duyệt

- Cả hai người cao tuổi hoàn thành sáu tác vụ mà không cần người quan sát chỉ vị trí nút.
- Không có nút quan trọng bị hiểu sai do chỉ dựa vào màu hoặc biểu tượng.
- Chữ, vùng bấm và thao tác quay về hoạt động trên cả điện thoại và máy tính bảng.
- Mọi lỗi gây dừng tác vụ được sửa và thử lại.
- Quản trị viên hoàn thành backup round-trip trên dữ liệu thử và lưu được một ZIP ra thiết bị khác.
