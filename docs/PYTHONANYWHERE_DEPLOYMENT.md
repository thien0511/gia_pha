# Triển khai ứng dụng gia phả trên PythonAnywhere

Tài liệu này hướng dẫn triển khai ứng dụng hiện tại lên tài khoản PythonAnywhere có username `thiennd`, giữ nguyên cơ sở dữ liệu SQLite và cấu trúc ứng dụng.

Địa chỉ ứng dụng sau khi triển khai:

```text
https://thiennd.pythonanywhere.com
```

## 1. Lưu ý bảo mật trước khi triển khai

Repository GitHub hiện tại là repository công khai, trong khi `db.sqlite3` và thư mục `media` đang được Git theo dõi. Không đưa dữ liệu gia đình thật, ảnh thật hoặc tài khoản thật lên repository công khai.

Trước khi triển khai:

- Không chạy `python manage.py seed_demo` trên PythonAnywhere.
- Đổi toàn bộ PIN mẫu trước khi cho người khác truy cập.
- Tải một bản ZIP backup từ trang quản trị của ứng dụng và lưu bên ngoài thư mục dự án.
- Không dùng `git pull` trực tiếp trong thư mục đang chạy thật khi Git vẫn theo dõi `db.sqlite3` và `media`.

## 2. Tạo gói triển khai trên Windows

Mở ứng dụng local, đăng nhập bằng tài khoản quản trị và tải backup tại:

```text
http://127.0.0.1:8000/backup/
```

Sau đó dừng ứng dụng bằng `Ctrl+C`. Mở PowerShell tại thư mục dự án:

```text
D:\Thien Nguyen\Python\python_env\gia_pha_2026
```

Tạo gói triển khai:

```powershell
Compress-Archive `
  -Path familytree,genealogy,static,templates,media,manage.py,requirements.txt,db.sqlite3 `
  -DestinationPath gia-pha-deploy.zip `
  -Force
```

Không đưa thư mục `.venv` lên PythonAnywhere vì môi trường Python của Windows không chạy được trên Linux.

## 3. Tải và giải nén ứng dụng

Trong PythonAnywhere:

1. Mở tab **Files**.
2. Đi tới `/home/thiennd`.
3. Nhấn **Upload a file**.
4. Tải lên `gia-pha-deploy.zip`.
5. Mở tab **Consoles** và tạo một **Bash Console**.

Trong Bash Console, chạy:

```bash
mkdir -p /home/thiennd/gia_pha_2026
unzip /home/thiennd/gia-pha-deploy.zip -d /home/thiennd/gia_pha_2026
cd /home/thiennd/gia_pha_2026
ls
```

Kết quả phải có ít nhất:

```text
db.sqlite3
familytree/
genealogy/
manage.py
media/
requirements.txt
static/
templates/
```

## 4. Tạo môi trường Python

Dự án local hiện dùng Python 3.12. Chọn Python 3.12 trên PythonAnywhere nếu phiên bản này có sẵn.

```bash
python3.12 -m venv /home/thiennd/.virtualenvs/gia-pha
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
python -m pip install --upgrade pip
pip install -r /home/thiennd/gia_pha_2026/requirements.txt
```

Kiểm tra:

```bash
python --version
python -c "import django; print(django.get_version())"
```

Phiên bản Django mong đợi là `5.2.17`.

Nếu không có lệnh `python3.12`, kiểm tra các phiên bản được cung cấp:

```bash
ls /usr/bin/python3*
```

Chọn cùng một phiên bản Python khi tạo virtualenv và Web App. Django 5.2 yêu cầu Python 3.10 trở lên.

## 5. Tạo khóa bí mật

Trong Bash Console, chạy:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Sao chép kết quả và lưu ở nơi an toàn. Trong tài liệu này, khóa đó được biểu diễn bằng:

```text
<DJANGO_SECRET_KEY_CUA_BAN>
```

Không dùng chuỗi mặc định `local-development-only-change-before-internet` và không đưa khóa thật lên GitHub.

## 6. Kiểm tra cơ sở dữ liệu

```bash
cd /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
python manage.py check
python manage.py showmigrations
python manage.py migrate --noinput
```

`migrate` không xóa dữ liệu hiện có; lệnh chỉ áp dụng migration còn thiếu.

Kiểm tra số người và số tài khoản:

```bash
python manage.py shell -c "from genealogy.models import Person, Account; print('People:', Person.objects.count()); print('Accounts:', Account.objects.count())"
```

Không chạy lệnh sau trên dữ liệu thật:

```bash
python manage.py seed_demo
```

## 7. Thu thập static files

```bash
cd /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
python manage.py collectstatic --noinput
ls /home/thiennd/gia_pha_2026/staticfiles
```

Thư mục `staticfiles` phải chứa tài nguyên của Django Admin và ứng dụng.

## 8. Tạo Web App

Trong tab **Web**:

1. Chọn **Add a new web app**.
2. Chọn domain `thiennd.pythonanywhere.com`.
3. Chọn **Manual configuration**.
4. Chọn Python 3.12, hoặc đúng phiên bản đã dùng để tạo virtualenv.

Không chọn trình tạo dự án Django mới vì đây là dự án có sẵn.

Trong mục **Virtualenv**, nhập:

```text
/home/thiennd/.virtualenvs/gia-pha
```

Trong mục **Code**, đặt:

```text
Source code:       /home/thiennd/gia_pha_2026
Working directory: /home/thiennd/gia_pha_2026
```

## 9. Cấu hình WSGI và bắt buộc tắt DEBUG

Trong tab **Web**, mở liên kết **WSGI configuration file**. Xóa nội dung mẫu và thay bằng:

```python
import os
import sys

project_path = "/home/thiennd/gia_pha_2026"

if project_path not in sys.path:
    sys.path.insert(0, project_path)

# Phải đặt các biến trước khi gọi get_wsgi_application().
os.environ["DJANGO_SETTINGS_MODULE"] = "familytree.settings"
os.environ["DJANGO_DEBUG"] = "0"
os.environ["DJANGO_ALLOWED_HOSTS"] = "thiennd.pythonanywhere.com"
os.environ["DJANGO_SECRET_KEY"] = "<DJANGO_SECRET_KEY_CUA_BAN>"

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

Thay `<DJANGO_SECRET_KEY_CUA_BAN>` bằng khóa đã tạo ở bước 5, sau đó nhấn **Save**.

### Vì sao `settings.py` vẫn có giá trị mặc định?

Hai dòng hiện tại trong `familytree/settings.py` là:

```python
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "local-development-only-change-before-internet")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
```

Cấu hình này đọc biến môi trường tại thời điểm Django khởi động:

- `DJANGO_DEBUG="1"` tạo ra giá trị Boolean `DEBUG=True`.
- `DJANGO_DEBUG="0"` tạo ra giá trị Boolean `DEBUG=False`.
- Nếu không khai báo `DJANGO_DEBUG`, giá trị mặc định `"1"` làm `DEBUG=True`.
- Nếu khai báo `DJANGO_SECRET_KEY`, Django không sử dụng khóa local mặc định.

Vì WSGI đặt `DJANGO_DEBUG="0"` và `DJANGO_SECRET_KEY` trước `get_wsgi_application()`, ứng dụng web trên PythonAnywhere sẽ chạy với `DEBUG=False` và khóa bí mật riêng. Sau mỗi lần sửa WSGI, phải nhấn **Reload** trong tab Web.

## 10. Kiểm chứng `DEBUG=False`

Biến đặt trong WSGI chỉ áp dụng cho tiến trình web. Khi kiểm tra trong Bash Console, cần truyền lại các biến tương ứng:

```bash
cd /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate

DJANGO_DEBUG=0 \
DJANGO_ALLOWED_HOSTS='thiennd.pythonanywhere.com' \
DJANGO_SECRET_KEY='<DJANGO_SECRET_KEY_CUA_BAN>' \
python manage.py shell -c "from django.conf import settings; print('DEBUG:', settings.DEBUG); print('ALLOWED_HOSTS:', settings.ALLOWED_HOSTS); print('SECRET_KEY an toàn:', settings.SECRET_KEY != 'local-development-only-change-before-internet')"
```

Kết quả bắt buộc:

```text
DEBUG: False
ALLOWED_HOSTS: ['thiennd.pythonanywhere.com']
SECRET_KEY an toàn: True
```

Chạy thêm kiểm tra triển khai:

```bash
DJANGO_DEBUG=0 \
DJANGO_ALLOWED_HOSTS='thiennd.pythonanywhere.com' \
DJANGO_SECRET_KEY='<DJANGO_SECRET_KEY_CUA_BAN>' \
python manage.py check --deploy
```

Không được còn cảnh báo rằng `DEBUG=True` hoặc đang dùng secret key yếu. Một số cảnh báo về HSTS hoặc chuyển hướng HTTPS có thể vẫn xuất hiện cho đến khi hoàn tất cấu hình HTTPS.

## 11. Bật cookie bảo mật

Thêm hai dòng sau vào cuối `familytree/settings.py`:

```python
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
```

Kết quả:

- Khi chạy local với `DEBUG=True`, ứng dụng tiếp tục hoạt động qua HTTP.
- Khi chạy PythonAnywhere với `DEBUG=False`, cookie đăng nhập và CSRF chỉ được gửi qua HTTPS.

Đây chỉ là thay đổi cấu hình bảo mật; không thay đổi cơ sở dữ liệu hoặc mô hình dữ liệu.

## 12. Cấu hình static và media

Trong tab **Web**, tìm mục **Static files** và thêm hai ánh xạ:

```text
URL:       /static/
Directory: /home/thiennd/gia_pha_2026/staticfiles
```

```text
URL:       /media/
Directory: /home/thiennd/gia_pha_2026/media
```

Ánh xạ `/media/` là bắt buộc vì Django không tự phục vụ ảnh tải lên khi `DEBUG=False`.

## 13. Bật HTTPS

Trong tab **Web**:

1. Tìm mục **Security**.
2. Bật **Force HTTPS** nếu tùy chọn này xuất hiện.
3. Chỉ sử dụng và chia sẻ địa chỉ `https://thiennd.pythonanywhere.com`.

Không chia sẻ địa chỉ HTTP.

## 14. Reload và nghiệm thu

Ở đầu tab **Web**, nhấn:

```text
Reload thiennd.pythonanywhere.com
```

Mở:

```text
https://thiennd.pythonanywhere.com
```

Kiểm tra lần lượt:

1. Trang đăng nhập hiển thị đúng CSS.
2. Đăng nhập thành công bằng tài khoản đã đổi PIN.
3. Cây gia phả hiển thị đúng.
4. Ảnh đại diện hiển thị được.
5. Tìm kiếm thành viên hoạt động.
6. Lịch giỗ hoạt động.
7. Quản trị viên thêm và sửa được một bản ghi thử.
8. Tải được ZIP backup mới.
9. Đăng xuất rồi đăng nhập lại qua HTTPS.

## 15. Xử lý lỗi thường gặp

### `Something went wrong`

Trong tab **Web**, mở **Error log** và **Server log** để xem lỗi mới nhất.

### `ModuleNotFoundError`

```bash
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
pip install -r /home/thiennd/gia_pha_2026/requirements.txt
```

Kiểm tra lại đường dẫn virtualenv trong tab Web.

### `DisallowedHost`

Kiểm tra WSGI có đúng dòng:

```python
os.environ["DJANGO_ALLOWED_HOSTS"] = "thiennd.pythonanywhere.com"
```

Không đặt `https://` trong `DJANGO_ALLOWED_HOSTS`.

### Trang không có CSS

```bash
cd /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
python manage.py collectstatic --noinput
```

Kiểm tra mapping `/static/`, sau đó nhấn **Reload**.

### Không hiển thị ảnh

Kiểm tra mapping:

```text
/media/ -> /home/thiennd/gia_pha_2026/media
```

Kiểm tra tệp ảnh:

```bash
find /home/thiennd/gia_pha_2026/media -type f | head
```

### `no such table`

```bash
cd /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
python manage.py migrate --noinput
ls -lh /home/thiennd/gia_pha_2026/db.sqlite3
```

### Lỗi CSRF khi gửi biểu mẫu

Kiểm tra:

- Đang truy cập đúng `https://thiennd.pythonanywhere.com`.
- `DJANGO_ALLOWED_HOSTS` trong WSGI đúng.
- Các biến môi trường nằm trước `get_wsgi_application()`.
- Đã nhấn **Reload** sau khi sửa WSGI.
- Tải lại trang biểu mẫu trước khi gửi lại.

## 16. Cập nhật mã nguồn sau này

Không đóng gói `db.sqlite3` và `media` trong bản cập nhật mã vì có thể ghi đè dữ liệu đang hoạt động.

Trên Windows, tạo gói chỉ chứa mã:

```powershell
Compress-Archive `
  -Path familytree,genealogy,static,templates,manage.py,requirements.txt `
  -DestinationPath gia-pha-code-update.zip `
  -Force
```

Trước khi cập nhật:

1. Tải ZIP backup mới từ trang quản trị ứng dụng.
2. Upload `gia-pha-code-update.zip` lên `/home/thiennd`.
3. Chạy trong Bash Console:

```bash
cd /home/thiennd/gia_pha_2026
unzip -o /home/thiennd/gia-pha-code-update.zip -d /home/thiennd/gia_pha_2026
source /home/thiennd/.virtualenvs/gia-pha/bin/activate
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check
```

4. Nhấn **Reload** trong tab Web.
5. Kiểm tra đăng nhập, cây, ảnh và thao tác quản trị.

## 17. Bảo trì định kỳ

- Hằng tuần: tải ZIP backup từ ứng dụng về máy cá nhân hoặc ổ lưu trữ khác.
- Hằng tháng: đăng nhập PythonAnywhere và gia hạn web app miễn phí.
- Sau mỗi cập nhật: chạy `migrate`, `collectstatic`, `check`, rồi Reload.
- Không lưu duy nhất một bản backup trên PythonAnywhere.
- Không commit database, backup hoặc ảnh thật vào repository công khai.

Theo dõi dung lượng:

```bash
du -sh /home/thiennd
du -sh /home/thiennd/gia_pha_2026/media
```

## 18. Tài liệu tham khảo

- [Deploying an existing Django project on PythonAnywhere](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/)
- [Django static and media files on PythonAnywhere](https://help.pythonanywhere.com/pages/DjangoStaticFiles)
- [PythonAnywhere free-account limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures)
- [Django deployment checklist](https://docs.djangoproject.com/en/dev/howto/deployment/checklist/)
