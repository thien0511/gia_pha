# Chuyển ứng dụng sang mạng gia đình khác và chạy nền cùng Windows

Tài liệu này dành cho quản trị viên cần:

1. chuyển nguyên trạng ứng dụng cây gia phả sang một máy chủ hoặc mạng gia đình khác bằng phương pháp **cold copy**;
2. cấu hình ứng dụng tự chạy nền khi Windows khởi động bằng **Windows Task Scheduler**.

## Phần I — Chuyển nguyên trạng bằng cold copy

Cold copy nghĩa là dừng hoàn toàn ứng dụng trước khi sao chép cơ sở dữ liệu và ảnh. Đây là phương án phù hợp nhất khi cần giữ nguyên cây gia phả, ảnh, tài khoản, PIN và phân quyền.

### 1. Chuẩn bị máy chủ mới

Máy mới nên có:

- Windows 10 hoặc Windows 11;
- Python 3.12;
- kết nối vào mạng gia đình mới bằng Wi-Fi hoặc cáp LAN;
- địa chỉ IP nội bộ ổn định, tốt nhất được cấu hình DHCP Reservation trên router;
- đủ dung lượng cho mã nguồn, cơ sở dữ liệu, ảnh và các bản sao lưu.

Ví dụ thư mục cài đặt mới:

```text
D:\GiaPha
```

### 2. Tạo bản sao lưu dự phòng trên máy cũ

Trong ứng dụng, vào:

**Quản lý dữ liệu → Sao lưu & khôi phục → Tải ZIP sao lưu**

Chép tệp ZIP này sang USB hoặc ổ đĩa khác và giữ lại như một lớp dự phòng.

Lưu ý: ZIP do ứng dụng xuất giữ dữ liệu và ảnh nhưng không giữ đầy đủ PIN của các tài khoản phụ. Vì vậy, ZIP phù hợp cho cứu hộ; cold copy vẫn là phương án chính để chuyển nguyên trạng.

### 3. Dừng hoàn toàn ứng dụng trên máy cũ

- Nếu ứng dụng đang chạy trong cửa sổ PowerShell, nhấn `Ctrl+C`.
- Nếu ứng dụng đang chạy bằng Task Scheduler, mở PowerShell bằng quyền Administrator và chạy:

```powershell
Stop-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Không sao chép `db.sqlite3` khi ứng dụng vẫn đang chạy hoặc đang có người chỉnh sửa dữ liệu.

### 4. Sao chép dữ liệu và mã nguồn

Chép các thành phần sau sang USB hoặc ổ cứng ngoài:

- toàn bộ mã nguồn ứng dụng;
- tệp `db.sqlite3`;
- toàn bộ thư mục `media`, bao gồm ảnh và các bản backup nội bộ;
- các tệp cấu hình riêng nếu quản trị viên đã tạo ngoài mã nguồn.

Không cần chép:

- `.venv`;
- `__pycache__`;
- `.git`;
- `staticfiles`;
- các tệp log tạm.

Không chạy `first_setup.ps1` hoặc `manage.py seed_demo` trên máy mới vì hai lệnh này dành cho cơ sở dữ liệu mới.

### 5. Chép ứng dụng sang máy mới

Ví dụ cấu trúc sau khi chép:

```text
D:\GiaPha
├── db.sqlite3
├── media
├── genealogy
├── familytree
├── static
├── templates
├── manage.py
├── requirements.txt
└── start_app.ps1
```

Mở PowerShell và kiểm tra:

```powershell
Test-Path D:\GiaPha\db.sqlite3
Test-Path D:\GiaPha\media
```

Cả hai lệnh phải trả về `True`.

### 6. Tạo môi trường Python mới

Thay `D:\GiaPha` bằng thư mục cài đặt thực tế nếu khác:

```powershell
Set-Location -LiteralPath "D:\GiaPha"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Không chép `.venv` từ máy cũ vì môi trường này có thể chứa đường dẫn và thành phần gắn với máy cũ.

### 7. Kiểm tra và cập nhật cấu trúc cơ sở dữ liệu

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\release_check.ps1
.\rehearse_backup.ps1
```

`migrate` không xóa dữ liệu hiện có; nó chỉ áp dụng các thay đổi cấu trúc còn thiếu. `release_check.ps1` phải báo `0 failure(s)` và diễn tập backup phải thành công.

### 8. Cấu hình mạng và Firewall

Trong Windows, đặt mạng gia đình hiện tại thành **Private network**.

Sau đó mở PowerShell bằng **Run as administrator** và chạy:

```powershell
Set-Location -LiteralPath "D:\GiaPha"
.\setup_firewall.ps1
```

Script mở TCP port `8000` trên mạng Private, không mở trên mạng Public.

Không cấu hình Port Forwarding trên router. Ứng dụng được thiết kế để dùng trong mạng gia đình, không nên công khai trực tiếp ra Internet.

Nếu thiết bị cùng Wi-Fi vẫn không truy cập được, kiểm tra router có bật Guest Wi-Fi isolation, AP isolation hoặc Client isolation hay không.

### 9. Khởi động và kiểm tra

```powershell
.\start_app.ps1
```

Ứng dụng sẽ in địa chỉ tương tự:

```text
Trên máy này: http://127.0.0.1:8000
Trong mạng Wi-Fi: http://192.168.1.50:8000
```

Trên điện thoại hoặc máy tính khác cùng mạng, mở địa chỉ LAN thực tế được in ra. Không tiếp tục sử dụng IP của máy cũ.

Đăng nhập bằng tài khoản admin cũ và kiểm tra:

- tên dòng họ và thủy tổ;
- tổng số thành viên;
- quan hệ cha mẹ, con và vợ/chồng;
- ảnh thành viên;
- lịch giỗ;
- các tài khoản và PIN cũ;
- khả năng thêm hoặc sửa một hồ sơ;
- khả năng tải một bản ZIP backup mới.

Sau khi xác nhận máy mới hoạt động ổn định, vẫn nên giữ bản sao từ máy cũ thêm một thời gian. Không chỉnh sửa đồng thời ở cả hai máy vì ứng dụng không có cơ chế đồng bộ hai cơ sở dữ liệu.

## Phần II — Chạy nền khi Windows khởi động

Windows Task Scheduler có thể chạy ứng dụng khi máy khởi động, kể cả khi chưa có người đăng nhập. Đây không phải Windows Service theo nghĩa kỹ thuật của Service Control Manager, nhưng có hành vi vận hành tương đương cho ứng dụng này và không cần cài phần mềm ngoài.

### 1. Dừng phiên đang chạy thủ công

Nếu `start_app.ps1` đang chạy trong PowerShell, nhấn `Ctrl+C`. Hai phiên không thể cùng sử dụng port `8000`.

### 2. Tạo Scheduled Task

Mở PowerShell bằng **Run as administrator**.

Đặt `$ProjectDirectory` thành thư mục cài đặt thực tế rồi chạy toàn bộ đoạn sau:

```powershell
$ProjectDirectory = "D:\GiaPha"
$StartupScript = Join-Path $ProjectDirectory "start_app.ps1"
$TaskName = "GiaPha Family Tree Server"

if (-not (Test-Path -LiteralPath $StartupScript)) {
    throw "Không tìm thấy: $StartupScript"
}

$Action = New-ScheduledTaskAction `
    -Execute "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" `
    -Argument "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$StartupScript`"" `
    -WorkingDirectory $ProjectDirectory

$Trigger = New-ScheduledTaskTrigger -AtStartup

$Principal = New-ScheduledTaskPrincipal `
    -UserId "SYSTEM" `
    -LogonType ServiceAccount `
    -RunLevel Highest

$Settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -RestartCount 10 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Principal $Principal `
    -Settings $Settings `
    -Description "Khởi động ứng dụng cây gia phả trên cổng 8000 khi Windows khởi động." `
    -Force
```

Tác vụ chạy dưới tài khoản hệ thống `SYSTEM`, do đó không cần lưu mật khẩu của tài khoản quản trị Windows.

### 3. Chạy thử ngay

```powershell
Start-ScheduledTask -TaskName "GiaPha Family Tree Server"
Start-Sleep -Seconds 5
Get-ScheduledTaskInfo -TaskName "GiaPha Family Tree Server"
```

Kiểm tra port `8000`:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

Kiểm tra HTTP trên máy chủ:

```powershell
Invoke-WebRequest http://127.0.0.1:8000 -UseBasicParsing |
    Select-Object StatusCode
```

Nếu nhận được `StatusCode` bằng `200`, ứng dụng đang phản hồi bình thường. Tiếp tục thử từ một điện thoại hoặc máy tính khác trong cùng mạng.

### 4. Kiểm tra sau khi khởi động lại Windows

Khởi động lại máy và đợi khoảng 30–60 giây. Ứng dụng phải truy cập được mà không cần mở PowerShell hoặc đăng nhập Windows.

Sau khi đăng nhập lại, kiểm tra trạng thái:

```powershell
Get-ScheduledTask -TaskName "GiaPha Family Tree Server" |
    Select-Object TaskName, State

Get-ScheduledTaskInfo -TaskName "GiaPha Family Tree Server" |
    Select-Object LastRunTime, LastTaskResult
```

`State` thường là `Running` vì tiến trình Waitress chạy liên tục.

### 5. Các lệnh quản lý thường dùng

Khởi động ứng dụng:

```powershell
Start-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Dừng ứng dụng:

```powershell
Stop-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Khởi động lại ứng dụng:

```powershell
Stop-ScheduledTask -TaskName "GiaPha Family Tree Server"
Start-Sleep -Seconds 3
Start-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Xóa cấu hình tự khởi động:

```powershell
Unregister-ScheduledTask `
    -TaskName "GiaPha Family Tree Server" `
    -Confirm:$false
```

Lệnh này chỉ xóa Scheduled Task, không xóa mã nguồn, ảnh hoặc cơ sở dữ liệu.

### 6. Quy tắc khi bảo trì và sao lưu

Trước khi chép hoặc thay thế `db.sqlite3` và thư mục `media`:

```powershell
Stop-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Sau khi hoàn thành:

```powershell
Start-ScheduledTask -TaskName "GiaPha Family Tree Server"
```

Không ghi đè cơ sở dữ liệu khi ứng dụng đang chạy.

### 7. Thiết lập vận hành khuyến nghị

- Giữ mạng Windows ở loại Private.
- Giữ Firewall rule cho TCP port `8000`.
- Tắt chế độ Sleep tự động nếu máy được dùng như máy chủ chuyên dụng.
- Cấu hình router cấp IP cố định cho máy chủ.
- Không mở Port Forwarding port `8000` ra Internet.
- Tải ZIP backup định kỳ và chép sang USB hoặc một ổ đĩa khác.

## Bảng chọn phương án sao lưu

| Phương án | Giữ dữ liệu và ảnh | Giữ PIN tài khoản phụ | Trường hợp sử dụng |
|---|---:|---:|---|
| Cold copy `db.sqlite3` + `media` | Có | Có | Chuyển nguyên trạng sang máy khác |
| Khôi phục ZIP trong ứng dụng | Có | Không hoàn toàn | Cứu hộ hoặc nhập vào cơ sở dữ liệu mới |

