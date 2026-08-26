# Hướng dẫn kiểm chứng mock-up với người cao tuổi

## 1. Mục đích

Xác nhận người cao tuổi có thể tự hoàn thành các tác vụ cốt lõi trước khi đội phát triển bắt đầu backend. Không hướng dẫn trước cách dùng giao diện; chỉ nói mục tiêu của từng tác vụ.

## 2. Chuẩn bị

- Mở `mockups/index.html` trên điện thoại có chiều rộng gần 390 px.
- Phóng to trình duyệt ở mức mặc định 100% trong lần thử đầu.
- Dùng tài khoản thành viên mẫu: `0912 345 678`, PIN `123456`.
- Chuẩn bị phiếu ghi kết quả cho từng người, không ghi dữ liệu gia đình thật vào prototype.
- Có ít nhất hai người thử từ nhóm người dùng mục tiêu.

## 3. Kịch bản kiểm thử

Đọc lần lượt các yêu cầu sau, không chỉ vị trí nút:

1. “Bác hãy đăng nhập vào gia phả.”
2. “Bác hãy tìm Nguyễn Văn Minh và mở thông tin của người này.”
3. “Bác hãy cho biết cha mẹ, vợ và các con của ông Minh.”
4. “Bác hãy xem ông Minh ở trên cây gia phả.”
5. “Bác hãy xem những ngày giỗ trong 30 ngày tới.”
6. “Bác hãy quay về trang chủ.”

Sau khi hoàn thành, hỏi ngắn:

- Chữ có dễ đọc không?
- Nút nào khó hiểu nhất?
- Có lúc nào bác không biết phải làm gì tiếp theo không?
- Thông tin nào trên màn hình là thừa hoặc còn thiếu?

## 4. Phiếu quan sát

| Tác vụ | Hoàn thành | Số lần bấm sai | Dừng quá 3 giây | Cần trợ giúp | Ghi chú |
| --- | --- | ---: | --- | --- | --- |
| Đăng nhập | Có / Không |  | Có / Không | Có / Không |  |
| Tìm người | Có / Không |  | Có / Không | Có / Không |  |
| Xem quan hệ | Có / Không |  | Có / Không | Có / Không |  |
| Xem trên cây | Có / Không |  | Có / Không | Có / Không |  |
| Xem ngày giỗ | Có / Không |  | Có / Không | Có / Không |  |
| Về trang chủ | Có / Không |  | Có / Không | Có / Không |  |

## 5. Tiêu chí duyệt

Mock-up được duyệt khi:

- Cả hai người tự hoàn thành sáu tác vụ.
- Không tác vụ nào cần người quan sát chỉ vị trí nút.
- Người thử đọc được nội dung chính ở cỡ chữ mặc định.
- Không có thao tác quan trọng bị hiểu sai do chỉ dựa vào màu hoặc biểu tượng.
- Mọi vấn đề về luồng, nhãn, chữ và vùng bấm đã được sửa và thử lại.

## 6. Kiểm tra riêng cho quản trị viên

Dùng tài khoản `0987 000 000`, PIN `654321` và kiểm tra:

1. Mở **Quản lý dữ liệu**.
2. Thêm Nguyễn Văn Nam là con của Nguyễn Văn Minh trong ba bước.
3. Mở **Sao lưu** và mô phỏng xuất ZIP.
4. Chọn một tệp `.zip`, kiểm tra bản xem trước rồi hủy khôi phục.
5. Lặp lại và xác nhận khôi phục; kiểm tra thông báo thành công.

Đây là kiểm tra luồng prototype. Prototype không đọc, ghi hoặc thay đổi dữ liệu thật.
