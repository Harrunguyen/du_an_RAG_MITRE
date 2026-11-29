# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Gọi mô hình ngôn ngữ qua Ollama trên máy cục bộ
    2. Ép câu trả lời theo lược đồ JSON có cấu trúc
    3. Báo trạng thái GPU và lỗi HTTP để chẩn đoán

Ghi chú:
    Goi mo hinh ngon ngu qua Ollama. Dung thu vien chuan, khong them phu thuoc.
"""
import json
import urllib.error
import urllib.request

URL = "http://localhost:11434"
HET_GIO = 300


# Gioi han so token sinh ra. Do ngay 11/11/2026: mot cua so de mo hinh noi tu do
# mat 245 giay vi no viet dai dong. Cau tra loi JSON can khoang 60-120 token, nen
# chan o 300 la rong rai ma van cat duoc truong hop chay loan.
NUM_PREDICT = 300

# Lich do, de khong lap lai sai lam:
#   lan 1 (chua chan gi)      : trung vi 98,7s, 2/5 khong tach duoc JSON
#   lan 2 (format=json + 300) : trung vi 111,9s, VAN 2/5 khong tach duoc JSON
# Bai hoc: num_predict=300 KHONG chua duoc cau tra loi, nen JSON bi cat giua
# chung va thanh khong hop le — chinh "cach sua" da tao ra kieu hong moi. Va vi
# mo hinh van sinh du 300 token nen do tre khong giam. Cach dung la ep LUOC DO
# (schema) de cau tra loi ngan gon tu dau, chu khong phai cat ngang no.
LUOC_DO = {
    "type": "object",
    "properties": {
        "techniques": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        # Chan do dai tung dong bang chung. Khong chan thi mo hinh chep ca doan
        # mo ta Technique vao day, an het ngan sach token roi bi cat giua chung
        # va JSON thanh khong hop le — dung loi con lai o cua so evtx-0014.
        "evidence": {"type": "array", "maxItems": 1,
                     "items": {"type": "string", "maxLength": 120}},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["techniques", "confidence"],
}


def goi(tin_nhan, mo_hinh="qwen2.5:7b", temperature=0, num_ctx=8192,
        het_gio=HET_GIO, json_bat_buoc=True, num_predict=NUM_PREDICT,
        luoc_do=True):
    """Tra ve chuoi tra loi cua mo hinh.

    temperature=0 la bat buoc theo muc 2.3: de tai do tinh on dinh bang 3 lan
    chay doc lap, khong bang nhiet do.

    json_bat_buoc=True dung che do dau ra co cau truc cua Ollama. Do ngay
    11/11/2026 khi chua bat: 2 trong 5 luot khong tach duoc JSON. Day la loi cong
    cu, khong phai thuoc tinh cua mo hinh, nen khong duoc de no lan vao so lieu.
    """
    du_lieu = {
        "model": mo_hinh,
        "messages": tin_nhan,
        "stream": False,
        # Giu mo hinh trong bo nho 30 phut. Mac dinh Ollama do sau 5 phut roi,
        # va nap lai 5,5 GB mat hang chuc giay — rat te khi demo truc tiep.
        "keep_alive": "30m",
        "options": {"temperature": temperature, "num_ctx": num_ctx,
                    "num_predict": num_predict},
    }
    if luoc_do:
        du_lieu["format"] = LUOC_DO      # dau ra co cau truc, rang buoc chat
    elif json_bat_buoc:
        du_lieu["format"] = "json"
    yc = urllib.request.Request(
        URL + "/api/chat", data=json.dumps(du_lieu).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(yc, timeout=het_gio) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # Ollama CO tra loi, nhung bao loi. Phai in NGUYEN VAN than loi, vi day
        # moi la thu noi duoc nguyen nhan. Goi chung la "khong noi duoc toi
        # Ollama" nhu ban truoc la nuot mat thong tin duy nhat co ich.
        than = ""
        try:
            than = e.read().decode("utf-8", "replace")[:600]
        except Exception:
            pass
        raise SystemExit(
            "Ollama tra ve loi HTTP %s khi goi %s/api/chat\n"
            "Than loi: %s\n"
            "Tham so da gui: model=%s num_ctx=%s num_predict=%s format=%s"
            % (e.code, URL, than or "(rong)", mo_hinh, num_ctx, num_predict,
               "json" if json_bat_buoc else "(khong)"))
    except urllib.error.URLError as e:
        raise SystemExit(
            "Khong noi duoc toi Ollama o %s (%s).\n"
            "    ollama serve\n    ollama pull %s" % (URL, e.reason, mo_hinh))
    return (d.get("message") or {}).get("content", "")


def _bao_gpu():
    """Doc /api/ps de biet mo hinh dang nam tren GPU hay CPU.

    PHAI goi SAU khi da co mot luot chat, vi Ollama do mo hinh khoi bo nho sau
    vai phut roi va luc do /api/ps tra ve rong. Ban dau dat o dau ham nen luon
    bao "chua co mo hinh nao" — loi thu tu, khong phai loi may.
    """
    import json as _j
    import urllib.request as _u
    try:
        with _u.urlopen(URL + "/api/ps", timeout=20) as r:
            dang = _j.loads(r.read().decode()).get("models", [])
    except Exception as e:
        print("%-22s khong doc duoc /api/ps: %s" % ("GPU hay CPU", e))
        return
    if not dang:
        print("%-22s /api/ps rong du vua goi xong — la" % "GPU hay CPU")
        return
    for m in dang:
        tong = m.get("size", 0) or 0
        vram = m.get("size_vram", 0) or 0
        ti = (100.0 * vram / tong) if tong else 0.0
        print("%-22s %s: %.0f%% GPU (%.1f GB tren GPU / %.1f GB tong)%s"
              % ("GPU hay CPU", m.get("name", "?"), ti, vram / 1e9, tong / 1e9,
                 "   <-- CHAY TREN CPU" if ti < 1 else ""))


def kiem(mo_hinh="qwen2.5:7b"):
    """Tu kiem ket noi va khoanh vung loi.

        python -m src.generate.llm

    Thu bon buoc tu don gian den day du, in ra buoc nao hong. Muc dich la tra
    loi duoc cau "loi o Ollama, o mo hinh, hay o tham so toi gui".
    """
    import json as _j
    import urllib.request as _u

    tin = [{"role": "user", "content": 'Answer with JSON only: {"ok": 1}'}]
    buoc = [
        ("1. may chu song",      None),
        ("2. chat toi gian",     {}),
        ("3. them num_predict",  {"num_predict": NUM_PREDICT}),
        ("4. them format=json",  {"num_predict": NUM_PREDICT, "format": True}),
        ("4b. format=luoc do",    {"num_predict": NUM_PREDICT, "luoc_do": True}),
    ]
    for ten, tuy in buoc:
        try:
            if tuy is None:
                with _u.urlopen(URL + "/api/tags", timeout=20) as r:
                    n = len(_j.loads(r.read().decode()).get("models", []))
                print("%-22s OK (%d mo hinh da tai)" % (ten, n))
                continue
            d = {"model": mo_hinh, "messages": tin, "stream": False,
                 "options": {"temperature": 0, "num_ctx": 8192}}
            if "num_predict" in tuy:
                d["options"]["num_predict"] = tuy["num_predict"]
            if tuy.get("luoc_do"):
                d["format"] = LUOC_DO
            elif tuy.get("format"):
                d["format"] = "json"
            yc = _u.Request(URL + "/api/chat", data=_j.dumps(d).encode(),
                            headers={"Content-Type": "application/json"})
            with _u.urlopen(yc, timeout=HET_GIO) as r:
                kq = _j.loads(r.read().decode())
            print("%-22s OK -> %s" % (ten, (kq.get("message") or {}).get("content", "")[:70]))
            if ten.startswith("2."):
                _bao_gpu()
        except urllib.error.HTTPError as e:
            than = ""
            try:
                than = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            print("%-22s HONG: HTTP %s %s" % (ten, e.code, than))
            print("   -> buoc nay la thu pham. Cac buoc truoc da chay duoc.")
            return 1
        except Exception as e:
            print("%-22s HONG: %s: %s" % (ten, type(e).__name__, str(e)[:200]))
            return 1
    # Buoc 5: tai hien DUNG loi goi that — prompt day du voi 8 ung vien, co he
    # thong, dai khoang 2.000 token. Bon buoc tren dung prompt ti hon nen khong
    # bat duoc loi phu thuoc kich thuoc.
    try:
        import csv as _c
        import io as _io

        from .. import config, paths
        from ..kb import build as kb
        from ..normalize import evtx
        from ..retrieve.hybrid import TruyXuat
        from . import prompt as _p

        cfg, _h = config.doc(paths.CONFIGS / "B.yaml")
        cfg["retrieval"]["rerank"] = False
        with _io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as fh:
            r0 = next(r for r in _c.DictReader(fh) if r["split"] == "dev")
        vb = evtx.chuan_hoa(paths.tep_cua_so(r0))
        tx = TruyXuat(dung_vector=False, in_ra=False)
        uv, _x = tx.truy_xuat(vb, cfg)
        tin_that = _p.dung(vb, uv, {d["ma"]: d for d in kb.nap()})
        co = sum(len(m["content"]) for m in tin_that)
        print("%-22s dang gui prompt that: %d ky tu, ~%d token"
              % ("5. prompt that", co, co // 4))
    except Exception as e:
        print("%-22s khong dung duoc prompt that: %s" % ("5. prompt that", e))
        return 1

    for ten, fmt in (("5a. prompt that, khong format", False),
                     ("5b. prompt that, luoc do", True)):
        try:
            d = {"model": mo_hinh, "messages": tin_that, "stream": False,
                 "options": {"temperature": 0, "num_ctx": 8192,
                             "num_predict": NUM_PREDICT}}
            if fmt:
                d["format"] = LUOC_DO
            yc = _u.Request(URL + "/api/chat", data=_j.dumps(d).encode(),
                            headers={"Content-Type": "application/json"})
            with _u.urlopen(yc, timeout=HET_GIO) as r:
                kq = _j.loads(r.read().decode())
            print("%-32s OK -> %s"
                  % (ten, (kq.get("message") or {}).get("content", "")[:70]))
        except urllib.error.HTTPError as e:
            than = ""
            try:
                than = e.read().decode("utf-8", "replace")[:400]
            except Exception:
                pass
            print("%-32s HONG: HTTP %s %s" % (ten, e.code, than))
            print("   -> day la thu pham.")
            return 1
        except Exception as e:
            print("%-32s HONG: %s: %s" % (ten, type(e).__name__, str(e)[:200]))
            return 1

    print("\nMoi buoc deu chay, ke ca prompt that. Loi truoc do co the la nhat thoi")
    print("(het bo nho luc Ollama nap mo hinh 7B trong khi tien trinh Python dang")
    print("giu san mot mo hinh PyTorch cho khau xep hang lai).")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(kiem(sys.argv[1] if len(sys.argv) > 1 else "qwen2.5:7b"))
