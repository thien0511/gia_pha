"""Nội dung dùng chung cho trang hướng dẫn trong ứng dụng và bản PDF."""

GUIDE_META = {
    "title": "Hướng dẫn sử dụng ứng dụng Gia phả",
    "subtitle": "Sổ tay thao tác dành cho thành viên và quản trị viên gia đình",
    "version": "Phiên bản 1.0",
    "updated": "Cập nhật ngày 30/08/2026",
}

QUICK_START = [
    "Mở địa chỉ ứng dụng do quản trị viên cung cấp trên điện thoại hoặc máy tính.",
    "Đăng nhập bằng số điện thoại và mã PIN 6 số của bạn.",
    "Từ Trang chủ, chọn Xem gia phả, Tìm người hoặc Ngày giỗ theo nhu cầu.",
    "Khi dùng xong, trở về Trang chủ và chọn Đăng xuất.",
]

GUIDE_SECTIONS = [
    {
        "id": "dang-nhap",
        "title": "1. Đăng nhập và bảo vệ tài khoản",
        "summary": "Mọi thành viên đăng nhập bằng số điện thoại và mã PIN 6 số.",
        "steps": [
            "Mở địa chỉ ứng dụng do quản trị viên gia đình cung cấp.",
            "Nhập số điện thoại. Có thể nhập có hoặc không có khoảng trắng.",
            "Nhập đúng mã PIN 6 số, rồi chọn Đăng nhập.",
        ],
        "bullets": [
            "Nếu nhập sai 3 lần, tài khoản sẽ bị khóa tạm thời. Hãy nhờ quản trị viên mở khóa hoặc đặt lại PIN.",
            "Không gửi mã PIN qua nhóm chat đông người và không ghi PIN ở nơi người lạ có thể nhìn thấy.",
        ],
        "note": "Ứng dụng có hai quyền: Thành viên chỉ xem; Quản trị viên được chỉnh sửa dữ liệu và tài khoản.",
    },
    {
        "id": "trang-chu",
        "title": "2. Làm quen với Trang chủ",
        "summary": "Trang chủ tập trung các chức năng thường dùng và ba ngày giỗ gần nhất.",
        "bullets": [
            "Xem gia phả: mở sơ đồ các thế hệ trong dòng họ.",
            "Tìm người: tìm theo họ tên hoặc tên thường gọi, kể cả khi gõ không dấu.",
            "Ngày giỗ: xem các ngày giỗ hôm nay, trong 7 ngày và trong 30 ngày tới.",
            "Hướng dẫn sử dụng: mở lại sổ tay này hoặc tải bản PDF.",
            "Quản lý dữ liệu: chỉ hiện với quản trị viên.",
        ],
    },
    {
        "id": "xem-cay",
        "title": "3. Xem và tải cây gia phả",
        "summary": "Sơ đồ cho phép phóng to, thu nhỏ, đổi người đang xem và mở hồ sơ.",
        "steps": [
            "Từ Trang chủ, chọn Xem gia phả.",
            "Chạm một lần vào một người để đưa người đó về giữa sơ đồ.",
            "Chạm lại người đang được chọn để mở hồ sơ chi tiết.",
            "Dùng Thu nhỏ, Về giữa và Phóng to khi sơ đồ khó quan sát.",
        ],
        "bullets": [
            "Tải ảnh toàn cây để lưu toàn bộ gia phả dưới dạng PNG.",
            "Tải ảnh nhánh này để chỉ lưu nhánh đang tập trung.",
            "Tải PDF sơ đồ đang xem để lưu hoặc in bố cục hiện tại.",
            "Đường nét đứt và nhãn Con nuôi biểu thị quan hệ nhận nuôi.",
        ],
        "note": "Trước khi tải PDF, hãy phóng to hoặc thu nhỏ đến bố cục bạn muốn lưu.",
    },
    {
        "id": "tim-ho-so",
        "title": "4. Tìm người và xem hồ sơ",
        "summary": "Có thể tìm nhanh một người rồi xem thông tin và quan hệ gần của họ.",
        "steps": [
            "Chọn Tìm người trên Trang chủ.",
            "Nhập họ tên hoặc tên thường gọi; có thể gõ không dấu.",
            "Chọn kết quả phù hợp để mở hồ sơ.",
            "Trong hồ sơ, chọn Xem trên cây để đặt người đó làm trung tâm.",
        ],
        "bullets": [
            "Hồ sơ có thể hiển thị năm sinh - mất, quê quán, nơi ở, ngày giỗ và ảnh.",
            "Các tên trong mục Cha mẹ, Vợ/chồng và Con cái là liên kết có thể chạm để mở.",
        ],
    },
    {
        "id": "ngay-gio",
        "title": "5. Theo dõi ngày giỗ",
        "summary": "Ứng dụng gom các ngày giỗ sắp tới theo khoảng thời gian để dễ chuẩn bị.",
        "steps": [
            "Chọn Ngày giỗ trên Trang chủ.",
            "Xem lần lượt các nhóm Hôm nay, 7 ngày tới và 30 ngày tới.",
            "Chọn tên một người để mở hồ sơ nếu cần kiểm tra thêm.",
        ],
        "note": "Ngày giỗ chỉ xuất hiện khi hồ sơ đã có ngày, tháng và loại lịch âm hoặc dương.",
    },
    {
        "id": "quan-ly-du-lieu",
        "title": "6. Quản lý thành viên và quan hệ",
        "summary": "Phần này chỉ dành cho quản trị viên.",
        "admin_only": True,
        "steps": [
            "Vào Quản lý dữ liệu và chọn Thêm thành viên để tạo hồ sơ độc lập.",
            "Mở một hồ sơ rồi chọn Thêm con hoặc Thêm người thân để tạo người mới có quan hệ.",
            "Nếu cả hai người đã tồn tại, chọn Liên kết người đã có để tránh tạo trùng.",
            "Chọn Chỉnh sửa để bổ sung tên thường gọi, năm sinh - mất, quê quán, nơi ở, ảnh và ngày giỗ.",
            "Trong mục Quan hệ gia đình, chọn Sửa cạnh một người để sửa hoặc gỡ liên kết đã khai báo.",
        ],
        "bullets": [
            "Có thể thêm quan hệ cha/mẹ, con hoặc vợ/chồng; anh/chị/em được suy ra từ cha/mẹ chung.",
            "Có thể đánh dấu quan hệ cha - con là con ruột hoặc con nuôi.",
            "Gỡ một quan hệ không xóa hồ sơ của hai người. Nếu quan hệ bị khai báo sai loại, dùng luồng Thay loại quan hệ và đọc kỹ cảnh báo trước khi xác nhận.",
            "Danh sách liên kết chỉ hiện hồ sơ hợp lệ: vợ/chồng gồm một người trong họ và một người ngoài họ; mỗi người có tối đa một cha ruột, một cha nuôi, một mẹ ruột và một mẹ nuôi.",
            "Con của người cha nam thuộc dòng họ được tự động đánh dấu là thuộc dòng họ.",
            "Nếu một người có nhiều vợ, dùng Chỉnh thứ bậc để ghi vợ cả, vợ hai và các thứ bậc tiếp theo.",
            "Dùng Chọn làm thủy tổ để đổi điểm bắt đầu của toàn cây.",
            "Chuyển hồ sơ vào thùng rác không xóa vĩnh viễn; có thể Khôi phục từ trang Quản lý dữ liệu.",
        ],
    },
    {
        "id": "nhap-excel",
        "title": "7. Nhập nhiều người từ Excel",
        "summary": "Quản trị viên có thể thêm nhiều thành viên và quan hệ sau một lần kiểm tra.",
        "admin_only": True,
        "steps": [
            "Vào Quản lý dữ liệu, chọn Nhập từ Excel.",
            "Tải Mẫu bổ sung nếu cây đã có dữ liệu, hoặc Mẫu nhập cây mới nếu bắt đầu từ đầu.",
            "Nhập mỗi người trên một dòng, rồi khai báo mã tại các sheet Cha mẹ - Con và Vợ chồng.",
            "Tải file lên, đọc toàn bộ lỗi và cảnh báo; sửa file nếu còn lỗi.",
            "Chỉ chọn Xác nhận nhập dữ liệu khi số người và quan hệ trong bản xem trước đã đúng.",
        ],
        "bullets": [
            "Mã P... dùng cho người mới; mã HT... trong sheet Danh mục dùng để liên kết người đã có.",
            "Hệ thống không tự gộp hai người chỉ vì trùng tên hoặc năm sinh.",
            "File Excel không nhập ảnh đại diện, tài khoản hoặc PIN.",
            "Trước khi nhập, hệ thống tự tạo một bản sao lưu an toàn.",
        ],
        "warning": "Không dùng workbook bên trong ZIP backup làm mẫu nhập và không đổi tên sheet hoặc tiêu đề cột.",
    },
    {
        "id": "tai-khoan",
        "title": "8. Quản lý tài khoản",
        "summary": "Quản trị viên có thể tạo tối đa 10 tài khoản và phân quyền cho từng người.",
        "admin_only": True,
        "bullets": [
            "Tạo tài khoản bằng số điện thoại, tên hiển thị, quyền và PIN 6 số.",
            "Liên kết tài khoản thành viên với đúng hồ sơ trong cây khi có thể.",
            "Đặt lại PIN khi người dùng quên PIN.",
            "Khóa tài khoản không còn sử dụng hoặc mở lại khi cần.",
            "Bỏ khóa tạm thời sau khi người dùng nhập sai PIN 3 lần.",
        ],
        "note": "Không thể tự khóa tài khoản quản trị viên đang đăng nhập.",
    },
    {
        "id": "sao-luu",
        "title": "9. Sao lưu và khôi phục",
        "summary": "Sao lưu hằng tuần giúp bảo vệ dữ liệu và toàn bộ ảnh gia đình.",
        "admin_only": True,
        "steps": [
            "Vào Quản lý dữ liệu, chọn Sao lưu & khôi phục.",
            "Chọn Tải ZIP sao lưu, rồi chép tệp sang USB hoặc ổ đĩa khác.",
            "Khi cần khôi phục, chọn đúng tệp ZIP do ứng dụng đã tạo và chọn Kiểm tra tệp ZIP.",
            "Đọc kỹ số thành viên, quan hệ, hôn nhân và ảnh trước khi chọn Xác nhận khôi phục.",
        ],
        "bullets": [
            "Khôi phục thay toàn bộ dữ liệu hiện tại; ứng dụng không gộp hai cây.",
            "Ứng dụng tự giữ một bản an toàn của dữ liệu cũ trước khi khôi phục.",
            "Không chỉnh sửa các tệp bên trong gói ZIP sao lưu.",
        ],
        "note": "Nếu ứng dụng báo đã quá 7 ngày chưa sao lưu, hãy tạo bản ZIP mới ngay.",
        "warning": "Chỉ xác nhận khôi phục sau khi đã kiểm tra đúng gói sao lưu cần dùng.",
    },
    {
        "id": "dang-xuat",
        "title": "10. Đăng xuất an toàn",
        "summary": "Đăng xuất khi dùng xong, nhất là trên điện thoại hoặc máy tính dùng chung.",
        "steps": [
            "Chọn Trang chủ ở góc trên nếu bạn đang ở màn hình khác.",
            "Chọn Đăng xuất ở góc trên bên phải.",
            "Kiểm tra màn hình đăng nhập đã xuất hiện trước khi rời thiết bị.",
        ],
    },
    {
        "id": "su-co",
        "title": "11. Xử lý sự cố nhanh",
        "summary": "Thử các cách dưới đây trước khi nhờ hỗ trợ.",
        "bullets": [
            "Không đăng nhập được: kiểm tra số điện thoại và PIN; nếu đã sai 3 lần, nhờ quản trị viên mở khóa.",
            "Điện thoại không mở được ứng dụng: kiểm tra điện thoại và máy chủ đang cùng Wi-Fi, cửa sổ chạy ứng dụng vẫn mở và dùng đúng địa chỉ mạng.",
            "Không tìm thấy người: thử gõ một phần tên hoặc tên không dấu; hồ sơ có thể đang ở thùng rác.",
            "Cây sai nhánh: quản trị viên mở hồ sơ liên quan, chọn Sửa cạnh cha mẹ, vợ/chồng hoặc con cái, rồi sửa hoặc gỡ liên kết.",
            "Ngày giỗ không xuất hiện: kiểm tra hồ sơ đã có đủ ngày, tháng và loại lịch.",
            "Excel không nhập được: tải báo cáo kiểm tra, sửa đúng sheet, dòng và cột được báo rồi tải lại file.",
            "Backup báo lỗi: không sửa tệp ZIP; thử một bản sao lưu khác. Dữ liệu hiện tại không đổi nếu kiểm tra thất bại.",
        ],
        "note": "Khi cần hỗ trợ, hãy cho quản trị viên biết bạn đang ở màn hình nào và thông báo lỗi đang thấy.",
    },
]
