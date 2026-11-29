# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Cho phép chạy test trực tiếp bằng python khi chưa cài pytest

Ghi chú:
    Cho phep chay test bang 'python tests/test_x.py' khi chua cai pytest.
"""
import sys
import traceback
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))


def chay(khong_gian):
    ten = [k for k in sorted(khong_gian) if k.startswith("test_")]
    hong = 0
    for t in ten:
        try:
            khong_gian[t]()
            print("  xanh  %s" % t)
        except Exception as e:
            hong += 1
            print("  DO    %s" % t)
            print("        %s: %s" % (type(e).__name__, str(e).split("\n")[0][:300]))
            if "-v" in sys.argv:
                traceback.print_exc()
    print("%d/%d xanh" % (len(ten) - hong, len(ten)))
    return 1 if hong else 0
