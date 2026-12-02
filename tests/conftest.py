# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Thêm thư mục gốc của dự án vào đường dẫn tìm mô-đun của Python trước khi pytest chạy
    2. Nhờ đó các tệp kiểm thử nhập được gói src mà không cần cài đặt dự án
"""

import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))
