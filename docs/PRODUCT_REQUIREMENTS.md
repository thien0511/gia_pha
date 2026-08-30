# Yêu cầu sản phẩm: Ứng dụng cây gia phả

## 1. Mục tiêu

Xây dựng một ứng dụng web tiếng Việt để lưu cây gia phả của một dòng họ. Ứng dụng phải đủ đơn giản để người cao tuổi có thể tự đăng nhập, tìm người thân, xem quan hệ gia đình và ngày giỗ mà không cần hướng dẫn thường xuyên.

Ba ưu tiên cao nhất:

1. Dễ hiểu và ít thao tác.
2. Quan hệ gia đình chính xác, khó bị sửa nhầm.
3. Dữ liệu có thể xuất, kiểm tra và khôi phục an toàn.

## 2. Phạm vi vận hành MVP

- Chạy thủ công trên một máy Windows trong mạng Wi-Fi gia đình.
- Điện thoại, máy tính bảng và máy tính trong cùng mạng truy cập bằng trình duyệt.
- Chưa mở cổng hoặc publish ứng dụng lên Internet.
- Phục vụ một dòng họ với tối đa 500 người, 10 tài khoản và 200 ảnh đại diện.
- Cây bắt đầu từ một thủy tổ, mở rộng các thế hệ hậu duệ và hiển thị vợ/chồng gắn kèm. Không mở rộng cha mẹ hoặc dòng họ của vợ/chồng.
- Quản trị viên chịu trách nhiệm chạy ứng dụng và lưu bản sao lưu ra USB hoặc ổ đĩa khác.

## 3. Người dùng và quyền

### Thành viên dòng họ

- Đăng nhập bằng số điện thoại và PIN sáu chữ số.
- Xem cây gia phả và hồ sơ thành viên.
- Tìm kiếm người thân.
- Xem ngày giỗ hôm nay và trong 30 ngày tới.
- Không được thêm, sửa, xoá hoặc gửi đề nghị chỉnh sửa trong MVP.

### Quản trị viên dòng họ

- Có toàn bộ quyền xem của thành viên.
- Tạo, khóa và đặt lại PIN cho tài khoản.
- Thêm, chỉnh sửa, xoá mềm và khôi phục thành viên.
- Quản lý quan hệ cha/mẹ-con và vợ/chồng.
- Quản trị viên có thể sửa, gỡ hoặc thay loại một quan hệ đã tạo mà không xóa hồ sơ của hai người.
- Chọn thủy tổ của cây.
- Quản lý ngày giỗ.
- Xuất và khôi phục bản sao lưu.

Không có chức năng tự đăng ký tài khoản trong MVP.

## 4. Phạm vi chức năng MVP

### 4.1. Đăng nhập

- Nhập số điện thoại và PIN sáu chữ số.
- Số điện thoại được chuẩn hoá về định dạng Việt Nam thống nhất.
- Thông báo rõ khi PIN sai hoặc tài khoản bị khóa.
- Quản trị viên có thể đặt lại PIN khi người dùng quên.

### 4.2. Trang chủ

- Ba hành động chính: **Xem gia phả**, **Tìm người**, **Ngày giỗ**.
- Hiển thị ba ngày giỗ gần nhất.
- Quản trị viên có thêm nút **Quản lý dữ liệu**.
- Mọi màn hình con đều có **Quay lại** và **Trang chủ**.

### 4.3. Cây gia phả

- Hiển thị thủy tổ, vợ/chồng và các thế hệ hậu duệ.
- Cho phép xem theo từng nhánh hoặc một người làm trung tâm.
- Có nút phóng to, thu nhỏ và đưa cây về vị trí ban đầu.
- Chạm vào một người để chọn họ làm trung tâm và mở hồ sơ.
- Không tự mở rộng gia đình bên vợ/chồng.

### 4.4. Hồ sơ thành viên

Mỗi hồ sơ hỗ trợ:

- Họ và tên, tên thường gọi.
- Một ảnh đại diện, tối đa 5 MB.
- Giới tính.
- Ngày sinh và ngày mất; cho phép chỉ biết năm hoặc chưa biết.
- Quê quán và nơi ở.
- Cha mẹ, vợ/chồng và con cái.
- Tiểu sử hoặc ghi chú ngắn.
- Ngày giỗ âm hoặc dương, bao gồm thông tin tháng nhuận khi cần.

### 4.5. Tìm kiếm

- Tìm theo họ tên hoặc tên thường gọi.
- Không phân biệt chữ hoa, chữ thường hoặc dấu tiếng Việt.
- Kết quả có ảnh, năm sinh và tên cha mẹ để phân biệt người trùng tên.
- Có hành động **Xem hồ sơ** và **Xem trên cây**.

### 4.6. Thêm và chỉnh sửa quan hệ

- Từ hồ sơ hiện tại, quản trị viên có thể chọn **Thêm cha/mẹ**, **Thêm vợ/chồng** hoặc **Thêm con**. Quan hệ anh/chị/em được suy ra từ cha/mẹ chung, không được lưu thành một loại liên kết riêng.
- Luồng thêm con có tối đa ba bước chính: thông tin cơ bản, quan hệ, xác nhận.
- Hệ thống tự tạo các liên kết liên quan; người dùng không tự vẽ đường nối.
- Cảnh báo quan hệ không hợp lệ, vòng lặp hoặc người có nguy cơ bị nhập trùng.
- Xoá là xoá mềm, cần xác nhận và có thể khôi phục từ thùng rác.

### 4.7. Ngày giỗ

- Ngày giỗ và nhắc ngày giỗ thuộc MVP.
- Trang chủ hiển thị ngày giỗ hôm nay và trong 30 ngày tới.
- Danh sách chi tiết chia thành **Hôm nay**, **7 ngày tới** và **30 ngày tới**.
- Mỗi mục hiển thị ảnh, họ tên, ngày âm và ngày dương tương ứng.
- Nhắc chỉ xuất hiện trong ứng dụng; chưa có thông báo nền hoặc SMS.

### 4.8. Sao lưu và khôi phục

- **Xuất sao lưu** tạo một tệp ZIP chứa workbook Excel và thư mục ảnh.
- Workbook có các sheet dữ liệu người, quan hệ cha/mẹ-con, hôn nhân, tài khoản không kèm PIN và danh sách ảnh.
- Khôi phục backup chỉ dùng để thay toàn bộ dữ liệu, không gộp hai cây và không dùng workbook trong ZIP như giao diện chỉnh sửa.
- Trước khi khôi phục, hệ thống kiểm tra gói, hiển thị số bản ghi và yêu cầu xác nhận.
- Nếu khôi phục lỗi, dữ liệu hiện tại phải được giữ nguyên.
- Hiển thị ngày sao lưu gần nhất và cảnh báo khi đã quá bảy ngày.
- Quản trị viên lưu thêm một bản ZIP ngoài máy chạy ứng dụng.

### 4.9. Nhập nhiều người từ Excel

- Quản trị viên tải mẫu `.xlsx` dành riêng cho nhập dữ liệu; mẫu cây mới không có tham chiếu hiện hữu, mẫu bổ sung có danh mục người đang có.
- Workbook gồm hướng dẫn, thành viên, quan hệ cha/mẹ-con, vợ/chồng và danh mục tham chiếu.
- Phiên bản đầu chỉ thêm người và quan hệ; không sửa, xóa, nhập ảnh, tài khoản hoặc PIN.
- Hệ thống kiểm tra mã tham chiếu, ngày tháng, dữ liệu bắt buộc, giới hạn 500 người, quan hệ trùng, số cha/mẹ, thứ bậc người vợ và vòng lặp.
- Người trùng tên hoặc năm sinh chỉ tạo cảnh báo; hệ thống không tự gộp hồ sơ.
- Trước khi xác nhận, quản trị viên xem số bản ghi, lỗi và cảnh báo, đồng thời có thể tải báo cáo kiểm tra.
- Import chạy trong một giao dịch: nếu bất kỳ thao tác nào lỗi thì không bản ghi nào được lưu.
- Hệ thống tự tạo một bản sao lưu an toàn trước khi ghi dữ liệu.

### 4.10. Xuất để in

- Xuất toàn cây hoặc một nhánh thành PDF hoặc PNG.
- Bản xuất để in không được xem là bản sao lưu.

## 5. Nguyên tắc trải nghiệm cho người cao tuổi

- Thiết kế mobile-first, khung chính 390 px và kiểm tra responsive ở 768 px.
- Chữ mặc định 18 px; tiêu đề trang 26-28 px.
- Nút chính cao tối thiểu 52 px; mọi vùng chạm tối thiểu 44 x 44 px.
- Tương phản đạt WCAG AA và không dùng màu sắc làm tín hiệu duy nhất.
- Mỗi màn hình chỉ nhấn mạnh một hành động chính.
- Nút quan trọng luôn có biểu tượng kèm nhãn chữ.
- Không dùng vuốt, kéo thả hoặc nhấn giữ làm cách duy nhất để thực hiện chức năng.
- Biểu mẫu ngắn, chia từng bước và cho phép bỏ qua dữ liệu chưa biết.
- Thông báo kết quả bằng câu rõ ràng, ví dụ: “Đã lưu thông tin của Nguyễn Văn A”.
- Hỗ trợ tăng cỡ chữ và điều hướng bằng bàn phím.
- Phong cách ấm áp truyền thống: đỏ nâu, nền kem và vàng nâu tiết chế.

## 6. Quy tắc dữ liệu quan trọng

- Mỗi người có UUID riêng, kể cả khi trùng họ tên.
- Một người không thể là tổ tiên, hậu duệ hoặc vợ/chồng của chính mình.
- Không cho phép quan hệ cha mẹ tạo vòng lặp.
- Quan hệ vợ/chồng và cha mẹ-con phải nhất quán ở cả hai phía.
- Một cặp người không thể đồng thời có quan hệ vợ/chồng và cha mẹ-con; thay loại quan hệ phải được xác nhận và thực hiện nguyên tử.
- Quan hệ vợ/chồng phải gồm đúng một người thuộc dòng họ và một người ngoài dòng họ.
- Mỗi người có tối đa một cha ruột và một cha nuôi, đồng thời tối đa một mẹ ruột và một mẹ nuôi.
- Con của người cha nam thuộc dòng họ được tự động đánh dấu là thuộc dòng họ.
- Danh sách chọn khi tạo hoặc sửa liên kết chỉ hiển thị những hồ sơ hợp lệ với loại quan hệ đang chọn.
- Ngày tháng có thể đầy đủ, chỉ có năm hoặc chưa xác định.
- Chỉ hồ sơ có đủ ngày và tháng giỗ mới xuất hiện trong lịch nhắc.
- Không xoá vĩnh viễn từ giao diện thông thường.
- Gói sao lưu có thời gian tạo và phiên bản schema.

## 7. Bảo mật và quyền riêng tư

- Chỉ tài khoản được quản trị viên cấp mới truy cập được ứng dụng.
- Thông tin người còn sống chỉ hiển thị sau khi đăng nhập.
- PIN được băm bằng cơ chế mật khẩu an toàn, không lưu hoặc xuất dạng rõ.
- Giới hạn số lần thử PIN sai và cho phép khóa tài khoản.
- Mọi quyền sửa dữ liệu phải được kiểm tra ở phía máy chủ.
- Bản sao lưu phải được bảo vệ như dữ liệu chính.

## 8. Tiêu chí nghiệm thu MVP

- Người cao tuổi có thể tự đăng nhập, tìm người, xem quan hệ, xem ngày giỗ và quay về trang chủ.
- Quản trị viên thêm một người con trong tối đa ba bước chính.
- Thành viên không thể thay đổi dữ liệu bằng giao diện hoặc yêu cầu trực tiếp.
- Cây 500 người vẫn có thể điều hướng trên điện thoại.
- Ngày giỗ âm/dương được đối chiếu với bộ ngày kiểm chứng.
- Xuất và khôi phục thử gói ZIP gồm Excel và ảnh thành công.
- Không thể vô tình xoá vĩnh viễn dữ liệu.

## 9. Sau MVP

- Album và tư liệu dòng họ.
- Đề nghị chỉnh sửa và quy trình duyệt.
- Nhật ký thay đổi chi tiết.
- Mời thành viên bằng mã QR.
- SMS hoặc thông báo nền cho ngày giỗ.
- Cập nhật hồ sơ hiện có và nhập ảnh hàng loạt từ Excel/ZIP.
- Nhiều dòng họ trong cùng hệ thống.
- Publish lên Internet với PostgreSQL, HTTPS và đánh giá lại OTP.

## 10. Ngoài phạm vi

- Mạng xã hội, trò chuyện hoặc gọi video.
- Thu phí hội viên và quản lý quỹ họ.
- Phân tích ADN hoặc tự động suy đoán quan hệ.
- Công cụ tự do để người dùng tự vẽ sơ đồ phức tạp.
