# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Tải bản ATT&CK STIX đã ghim
    2. Đối chiếu sha256 để bảo đảm đúng phiên bản

Ghi chú:
    Tai ban ATT&CK STIX da ghim va doi chieu sha256.

        python -m src.kb.fetch_attack

    File 55 MB nam trong data/ nen khong vao git; script nay la cach tai lai.
"""
import sys
import urllib.request

from .. import attack, paths


def doc_nguon():
    for dong in paths.ATTACK_VERSION.read_text(encoding="utf-8").splitlines():
        if dong.startswith("nguon:"):
            return dong.split(":", 1)[1].strip()
    raise SystemExit("Khong tim thay dong nguon: trong %s" % paths.ATTACK_VERSION)


def main():
    paths.ATTACK_JSON.parent.mkdir(parents=True, exist_ok=True)
    url = doc_nguon()
    print("Tai %s" % url)
    urllib.request.urlretrieve(url, str(paths.ATTACK_JSON))
    thuc = attack.sha256_file(paths.ATTACK_JSON)
    ghim = attack.sha256_da_ghim()
    print("sha256 tren dia: %s" % thuc)
    print("sha256 da ghim : %s" % ghim)
    if thuc != ghim:
        print("LECH. Ban tren mang da doi so voi ban de tai ghim. Dung lai va ghi "
              "lai chuyen nay truoc khi dung tiep.")
        return 1
    print("KHOP.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
