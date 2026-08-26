"""Khởi động ứng dụng bằng Waitress cho mạng gia đình."""

import os
import socket

from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.wsgi import get_wsgi_application
from waitress import serve


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 80))
            return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "familytree.settings")
application = StaticFilesHandler(get_wsgi_application())

if __name__ == "__main__":
    host = os.getenv("FAMILYTREE_HOST", "0.0.0.0")
    port = int(os.getenv("FAMILYTREE_PORT", "8000"))
    print("Ứng dụng cây gia phả đang chạy:")
    print(f"- Trên máy này: http://127.0.0.1:{port}")
    print(f"- Trong mạng Wi-Fi: http://{local_ip()}:{port}")
    print("Nhấn Ctrl+C để dừng.")
    serve(application, host=host, port=port, threads=4)
