# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Mở giao diện web cục bộ phục vụ buổi demo
    2. Chạy hai cấu hình và hiện kết quả cạnh nhau để so sánh
    3. Chẩn đoán dạng thất bại của từng lượt chạy

Ghi chú:
    Giao dien web cho demo. Chi dung thu vien chuan, khong cai them gi.

        python -m src.giao_dien

    Roi mo trinh duyet vao dia chi ma lenh in ra.

    Vi sao khong dung Streamlit: ngay bao ve thi thu khong can cai la thu khong
    hong duoc. Toan bo giao dien nay nam trong mot tep, chay bang Python co san.

    Giao dien hien thi tieng Viet CO DAU. Khong duoc bo dau de cho tien: day la
    thu chieu len man hinh truoc hoi dong.
"""
import html
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from . import config, paths
from .generate import ground, llm, prompt
from .kb import build as kb
from .normalize import evtx
from .retrieve.hybrid import TruyXuat

CONG = 8000
DEM_VET = paths.RESULTS / "demo_vet.json"
# Windows hay giu san nhieu dai cong cho Hyper-V/WSL, bind vao do bao
# WinError 10013. Thu lan luot cho den khi duoc.
CAC_CONG = [8000, 8080, 8765, 9123, 51789, 0]
_tai_nguyen = {}
_khoa = threading.Lock()


def tai_nguyen():
    with _khoa:
        if not _tai_nguyen:
            _tai_nguyen["kho"] = {d["ma"]: d for d in kb.nap()}
            _tai_nguyen["tx"] = TruyXuat(dung_vector=False, in_ra=False)
    return _tai_nguyen["kho"], _tai_nguyen["tx"]


def danh_sach_cua_so():
    import csv
    import io as _io
    with _io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _nap_vet():
    if DEM_VET.exists():
        try:
            return json.loads(DEM_VET.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _ghi_vet(vet):
    DEM_VET.parent.mkdir(parents=True, exist_ok=True)
    DEM_VET.write_text(json.dumps(vet, ensure_ascii=False), encoding="utf-8")


def phan_tich(van_ban, ten_cau_hinh, nhan_cha=None, khoa_dem=None, dung_dem=True):
    """khoa_dem: co khoa thi tra ket qua da luu, khong phai goi lai mo hinh.

    Day la che do "phat lai vet": ket qua la THAT, do chinh pipeline sinh ra,
    chi la sinh tu truoc. Trang ket qua ghi ro da phat lai hay chay moi, de
    khong ai hieu nham la mo phong.
    """
    if dung_dem and khoa_dem:
        vet = _nap_vet()
        if khoa_dem in vet:
            k = dict(vet[khoa_dem])
            k["phat_lai"] = True
            return k
    kho, tx = tai_nguyen()
    cfg, _h = config.doc(paths.CONFIGS / ("%s.yaml" % ten_cau_hinh))
    ung_vien = []
    if cfg["retrieval"]["mode"] != "none":
        ung_vien, _phu = tx.truy_xuat(van_ban, cfg)
    tin = prompt.dung(van_ban[:6000], ung_vien, kho, gon=True)
    t0 = time.time()
    try:
        dau_ra = llm.goi(tin, cfg["model"]["name"], cfg["model"]["temperature"],
                         cfg["model"]["num_ctx"])
        loi_goi = None
    except SystemExit as e:
        dau_ra, loi_goi = "", str(e)
    pred, bang_chung, loi = (None, [], loi_goi) if loi_goi else \
        ground.rang_buoc(dau_ra, ung_vien)
    k = {
        "cau_hinh": cfg["nhan_bao_cao"],
        "ung_vien": [(m, kho.get(m, {}).get("ten", ""),
                      bool(nhan_cha) and m.split(".")[0] == nhan_cha)
                     for m in ung_vien],
        "pred": pred, "bang_chung": bang_chung, "loi": loi,
        "tho": dau_ra.strip()[:400],
        "giay": round(time.time() - t0, 1),
        "prompt_ky_tu": sum(len(m["content"]) for m in tin),
        "phat_lai": False,
    }
    if khoa_dem and not loi:
        vet = _nap_vet()
        vet[khoa_dem] = k
        _ghi_vet(vet)
    return k


CSS = """:root{
  --giay:#eceff3; --o:#ffffff; --muc:#14181d; --muc2:#5a636e;
  --ke:#ccd5de; --ke-dam:#9aa7b4; --dung:#0d6356; --sai:#8d2f2a;
  --but:#ffe49c; --but-ke:#d9a814;
  --sans:"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,sans-serif;
  --mono:"Cascadia Mono",Consolas,"SF Mono",ui-monospace,monospace;
}
@media(prefers-color-scheme:dark){:root{
  --giay:#10141a; --o:#171c23; --muc:#e7ebf0; --muc2:#98a2ae;
  --ke:#29313a; --ke-dam:#48525d; --dung:#5cc7b2; --sai:#ea9289;
  --but:#4d4020; --but-ke:#9c7c22;
}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--giay);color:var(--muc);
  font:17px/1.65 var(--sans);font-synthesis:none}
a{color:inherit;text-decoration-color:var(--ke-dam);text-underline-offset:3px}

/* ---- dai tieu de ---- */
.dau{border-bottom:1px solid var(--ke);background:var(--o)}
.dau .trong{max-width:1180px;margin:0 auto;padding:18px 24px}
.dau h1{margin:0;font-size:21px;font-weight:600;letter-spacing:-.01em}
.dau p{margin:3px 0 0;color:var(--muc2);font-size:14px}
.trang{max-width:1180px;margin:0 auto;padding:32px 24px 72px}
.hep{max-width:68ch}

/* ---- khoi nhap ---- */
h2{font-size:15px;font-weight:600;color:var(--muc2);margin:0 0 10px}
.o{background:var(--o);border:1px solid var(--ke);padding:22px 24px}
.o+.o{margin-top:18px}
select,textarea,button{font:inherit;color:var(--muc);background:var(--o);
  border:1px solid var(--ke-dam);padding:10px 12px}
select{width:100%}
textarea{width:100%;min-height:150px;font:14px/1.55 var(--mono);resize:vertical}
button{background:var(--muc);color:var(--o);border:1px solid var(--muc);
  padding:12px 28px;font-weight:600;cursor:pointer}
button:hover{background:#000}
@media(prefers-color-scheme:dark){button:hover{background:#fff}}
button:focus-visible,select:focus-visible,textarea:focus-visible,
input:focus-visible{outline:2px solid var(--but-ke);outline-offset:2px}
.nhap{max-width:760px}
.chon label{display:block;color:var(--muc2);font-size:15px;margin-top:10px}
input[type=checkbox]{accent-color:var(--muc);width:16px;height:16px;
  vertical-align:-2px;margin-right:6px}
.cach{display:flex;align-items:center;gap:14px;color:var(--muc2);
  font-size:14px;margin:22px 0}
.cach:before,.cach:after{content:"";flex:1;height:1px;background:var(--ke)}
.ghi{color:var(--muc2);font-size:14px;margin:14px 0 0}

/* ---- the cua so dang xet ---- */
.cuaso{background:var(--o);border:1px solid var(--ke);
  border-left:3px solid var(--ke-dam);padding:20px 24px;margin-bottom:22px}
.cuaso .ma{font:14px/1.5 var(--mono);color:var(--muc2)}
.cuaso .vang{margin:8px 0 0;font-size:19px}
.cuaso .vang code{font:600 21px/1 var(--mono)}
.cuaso pre{margin:16px 0 0;max-height:190px}

/* ---- hai cot ket qua ---- */
.doi{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}
@media(max-width:900px){.doi{grid-template-columns:1fr}}
.cot{background:var(--o);border:1px solid var(--ke);padding:22px 24px}
.cot>h3{margin:0;font-size:15px;font-weight:600}
.cot>h3 code{font:inherit;font-family:var(--mono);color:var(--muc2);
  font-weight:400;margin-left:6px}

.phan_quyet{margin:18px 0 0;padding-top:16px;border-top:2px solid var(--ke-dam)}
.phan_quyet.d{border-top-color:var(--dung)}
.phan_quyet.s{border-top-color:var(--sai)}
.phan_quyet .ma_tl{font:600 34px/1.1 var(--mono);letter-spacing:-.02em;
  display:block;word-break:break-all}
.phan_quyet .loi_tl{font-size:19px;font-weight:600;margin-top:4px;display:block}
.phan_quyet.d .loi_tl{color:var(--dung)}
.phan_quyet.s .loi_tl{color:var(--sai)}
.phan_quyet .trong_rong{font:400 19px/1.3 var(--sans);color:var(--muc2)}

blockquote{margin:16px 0 0;padding:10px 0 10px 14px;
  border-left:3px solid var(--but-ke);font:14px/1.6 var(--mono);color:var(--muc)}
.so{margin:18px 0 0;border-top:1px solid var(--ke);padding-top:12px}
.so div{display:flex;justify-content:space-between;gap:16px;
  font-size:14px;padding:3px 0}
.so dt,.so .nhan{color:var(--muc2)}
.so .gt{font-family:var(--mono)}

/* ---- danh sach ung vien ---- */
details.uv{margin:18px 0 0;border-top:1px solid var(--ke);padding-top:12px}
details.uv>summary{cursor:pointer;color:var(--muc2);font-size:14px}
table{width:100%;border-collapse:collapse;margin-top:10px}
td{padding:4px 8px 4px 0;font-size:14px;vertical-align:baseline;
  border-bottom:1px solid var(--ke)}
td.h{color:var(--muc2);font-family:var(--mono);text-align:right;width:2.6em}
td.m{font-family:var(--mono);white-space:nowrap}
tr.vang td{background:var(--but);font-weight:600;
  box-shadow:inset 0 0 0 1px var(--but-ke)}
tr.vang td.h{color:var(--muc)}

/* ---- chan doan ---- */
.chandoan{margin-top:22px;background:var(--o);border:1px solid var(--ke);
  border-left:3px solid var(--ke-dam);padding:18px 24px}
.chandoan.d{border-left-color:var(--dung)}
.chandoan.s{border-left-color:var(--sai)}
.chandoan h3{margin:0 0 4px;font-size:15px;color:var(--muc2);font-weight:600}
.chandoan p{margin:0;font-size:17px}
.cuoi{margin-top:28px;color:var(--muc2);font-size:15px;max-width:68ch}
pre{background:var(--giay);border:1px solid var(--ke);padding:12px 14px;
  overflow:auto;font:13px/1.55 var(--mono);margin:0}
.ve{margin-left:6px;font-size:13px;color:var(--muc2)}
.khong_uv{margin:18px 0 0;border-top:1px solid var(--ke);padding-top:14px;
  color:var(--muc2);font-size:15px;max-width:42ch}
details.uv[open]>summary{margin-bottom:2px}
.cuaso pre{max-height:240px}

/* ---- man cho ---- */
#cho{position:fixed;inset:0;background:var(--giay);z-index:9;
  display:none;place-content:center;text-align:center;padding:24px}
#cho.hien{display:grid}
#cho .tieu{font-size:21px;font-weight:600}
#cho .dem{font:600 52px/1.1 var(--mono);margin:14px 0 6px}
#cho .giaithich{color:var(--muc2);font-size:15px;max-width:44ch;margin:0 auto}
#cho .thanh{width:min(360px,80vw);height:2px;background:var(--ke);
  margin:26px auto 0;overflow:hidden}
#cho .thanh i{display:block;width:40%;height:100%;background:var(--muc);
  animation:truot 1.5s ease-in-out infinite}
@keyframes truot{0%{transform:translateX(-100%)}100%{transform:translateX(250%)}}
@media(prefers-reduced-motion:reduce){#cho .thanh i{animation:none;width:100%;
  opacity:.4}}
"""

JS = """
var f=document.getElementById('f');
var cho=document.getElementById('cho');
if(f&&cho){f.addEventListener('submit',function(){
  cho.classList.add('hien');
  var t=0,d=document.getElementById('dem');
  setInterval(function(){t++;d.textContent=t+'s';},1000);
});}
var s=document.getElementById('cuaso');
if(s)s.addEventListener('change',function(){if(s.value)f.requestSubmit();});
"""


TIEU_DE = "Trợ lý phân tích log và ánh xạ MITRE ATT&CK"


def trang(than):
    return ("<!doctype html><html lang='vi'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>%s</title><style>%s</style>"
            "<header class='dau'><div class='trong'><h1>%s</h1>"
            "<p>Chạy cục bộ trên máy này. Nhật ký không được gửi đi đâu.</p>"
            "</div></header><main class='trang'>%s</main>"
            "<div id='cho'><div><p class='tieu'>Đang phân tích</p>"
            "<p class='dem' id='dem'>0s</p>"
            "<p class='giaithich'>Mô hình chạy trên CPU nên mỗi cấu hình mất "
            "khoảng 60 đến 120 giây. Trang sẽ tự hiện kết quả.</p>"
            "<div class='thanh'><i></i></div></div></div>"
            "<script>%s</script></html>"
            % (TIEU_DE, CSS, TIEU_DE, than, JS))


def _ma_tra_loi(pred):
    if pred is None:
        return "<span class='trong_rong'>không đọc được câu trả lời</span>"
    if not pred:
        return "<span class='trong_rong'>không ứng viên nào phù hợp</span>"
    return html.escape(", ".join(pred))


def hang_vang(uv, nhan_cha):
    """Tra ve (hang som nhat, so ung vien thuoc nhan dung). (None, 0) neu khong co.

    Cham o muc Technique cha nen MOI sub-technique cung ho deu tinh la dung.
    Vi vay phai dem, khong duoc chi lay hang dau tien roi goi no la "nhan dung
    o hang N" — nhu vay la noi sai so lieu ngay tren man hinh demo.
    """
    if not nhan_cha:
        return None, 0
    hang = None
    dem = 0
    for i, (ma, _ten, _g) in enumerate(uv, 1):
        if ma.split(".")[0] == nhan_cha:
            dem += 1
            if hang is None:
                hang = i
    return hang, dem


def _cum_vang(hang, dem):
    """Cum tu mo ta vi tri nhan dung trong danh sach ung vien."""
    if not hang:
        return ""
    if dem == 1:
        return "nhãn đúng ở hạng %d" % hang
    return "%d mã thuộc nhãn đúng, sớm nhất ở hạng %d" % (dem, hang)


def chan_doan(k, nhan_cha):
    """Tra ve (lop_css, cau_chan_doan). Day la phan noi dung, khong phai trang tri:
    no goi dung ten dang that bai, va dang that bai la thu dang trinh bay."""
    if not nhan_cha:
        return "", None
    dung = k["pred"] and nhan_cha in {m.split(".")[0] for m in k["pred"]}
    if dung:
        return "d", "Hệ thống trả lời đúng."
    if not k["ung_vien"]:
        return "s", ("Cấu hình này không truy xuất bằng chứng, nên câu trả lời "
                     "đến từ trí nhớ sẵn có của mô hình.")
    hang, dem = hang_vang(k["ung_vien"], nhan_cha)
    if hang:
        return "s", ("Lỗi khâu sinh. Trong %d ứng viên được truy xuất có %s, "
                     "nhưng mô hình chọn %s."
                     % (len(k["ung_vien"]), _cum_vang(hang, dem),
                        ", ".join(k["pred"]) if k["pred"] else "không mã nào"))
    return "s", ("Lỗi khâu truy xuất. Nhãn đúng không nằm trong %d ứng viên, "
                 "nên ràng buộc bằng chứng không cho phép trả lời đúng."
                 % len(k["ung_vien"]))


def bang_ung_vien(uv, nhan_cha):
    if not uv:
        return ""
    hang, dem = hang_vang(uv, nhan_cha)
    mo_ta = ("%d ứng viên được truy xuất" % len(uv)) + (
        ", " + _cum_vang(hang, dem) if hang else
        (", không có nhãn đúng" if nhan_cha else ""))
    h = ["<details class='uv' open><summary>%s</summary><table>" % mo_ta]
    for i, (ma, ten, la_nhan) in enumerate(uv, 1):
        h.append("<tr%s><td class='h'>%d</td><td class='m'>%s</td><td>%s</td></tr>"
                 % (" class='vang'" if la_nhan else "", i,
                    html.escape(ma), html.escape(ten)))
    return "".join(h) + "</table></details>"


def cot_ket_qua(k, nhan_cha):
    lop, _cau = chan_doan(k, nhan_cha)
    dung = lop == "d"
    ten = ("Có truy xuất bằng chứng" if k["ung_vien"]
           else "Không truy xuất bằng chứng")
    loi_tl = ""
    if nhan_cha:
        loi_tl = ("<span class='loi_tl'>%s</span>"
                  % ("Đúng" if dung else "Sai"))
    bc = "".join("<blockquote>%s</blockquote>" % html.escape(b[:260])
                 for b in k["bang_chung"][:1])
    so = ["<div><span class='nhan'>Ràng buộc bằng chứng</span>"
          "<span class='gt'>%s</span></div>"
          % ("%d ứng viên" % len(k["ung_vien"]) if k["ung_vien"] else "không có"),
          "<div><span class='nhan'>Thời gian</span>"
          "<span class='gt'>%s giây</span></div>" % str(k["giay"]).replace(".", ","),
          "<div><span class='nhan'>Độ dài prompt</span>"
          "<span class='gt'>%s ký tự</span></div>" % format(k["prompt_ky_tu"], ",d").replace(",", "."),
          ]
    if k.get("phat_lai"):
        so.append("<div><span class='nhan'>Nguồn</span>"
                  "<span class='gt'>phát lại vết đã lưu</span></div>")
    if k["loi"]:
        so.append("<div><span class='nhan'>Lỗi</span><span class='gt'>%s</span></div>"
                  % html.escape(k["loi"][:120]))
    return ("<section class='cot'><h3>%s<code>%s</code></h3>"
            "<div class='phan_quyet %s'><span class='ma_tl'>%s</span>%s</div>"
            "%s<div class='so'>%s</div>%s%s"
            "<details class='uv'><summary>Câu trả lời thô của mô hình</summary>"
            "<pre>%s</pre></details></section>"
            % (ten, html.escape(k["cau_hinh"]), lop,
               _ma_tra_loi(k["pred"]), loi_tl, bc, "".join(so),
               bang_ung_vien(k["ung_vien"], nhan_cha),
               "" if k["ung_vien"] else
               "<p class='khong_uv'>Cấu hình này không nhận danh sách ứng viên. "
               "Mô hình tự nêu mã Technique từ trí nhớ sẵn có, nên câu trả lời "
               "không bị ràng buộc phải có mặt trong ATT&amp;CK.</p>",
               html.escape(k["tho"]) or "—"))


class Xu(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gui(self, noi_dung, ma=200):
        b = noi_dung.encode("utf-8")
        self.send_response(ma)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        ds = danh_sach_cua_so()
        vet = _nap_vet()
        def san(wid):
            return ("%s|A" % wid) in vet and ("%s|B20" % wid) in vet
        nhom = {"san": [], "test": [], "dev": []}
        for r in ds:
            nhom["san" if san(r["window_id"]) else r["split"]].append(r)
        def muc(r):
            return ("<option value='%s'>%s — %s (%s), %s sự kiện</option>"
                    % (r["window_id"], r["window_id"],
                       html.escape(r["technique_name"][:44]),
                       r["technique"], r["n_events"]))
        tuy = ["<option value=''>Chọn một cửa sổ để chạy ngay</option>"]
        if nhom["san"]:
            tuy.append("<optgroup label='Đã nạp sẵn, trả kết quả tức thì'>%s</optgroup>"
                       % "".join(muc(r) for r in nhom["san"]))
        for ten, nhan in (("test", "Tập kiểm tra"), ("dev", "Tập phát triển")):
            if nhom[ten]:
                tuy.append("<optgroup label='%s'>%s</optgroup>"
                           % (nhan, "".join(muc(r) for r in nhom[ten])))
        than = (
            "<form method='post' id='f' class='nhap'>"
            "<div class='o'><h2>Chọn một cửa sổ nhật ký có nhãn</h2>"
            "<select name='cuaso' id='cuaso'>%s</select>"
            "<div class='chon'>"
            "<label><input type='checkbox' name='sosanh' value='1' checked> "
            "So sánh cả hai cấu hình, có và không truy xuất</label>"
            "<label><input type='checkbox' name='chaymoi' value='1'> "
            "Chạy mới, bỏ qua vết đã lưu</label></div></div>"
            "<p class='cach'>hoặc</p>"
            "<div class='o'><h2>Dán một đoạn nhật ký bất kỳ</h2>"
            "<textarea name='log' placeholder='EventID=4720&#10;"
            "TargetUserName=...&#10;SubjectUserName=...'></textarea>"
            "<p class='ghi'>Không có nhãn đúng để đối chiếu, nên trang kết quả "
            "chỉ hiển thị câu trả lời và bằng chứng.</p>"
            "<p style='margin:18px 0 0'><button id='nut'>Phân tích</button></p>"
            "</div></form>" % "".join(tuy))
        self._gui(trang(than))

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        d = parse_qs(self.rfile.read(n).decode("utf-8"))
        wid = (d.get("cuaso") or [""])[0].strip()
        log = (d.get("log") or [""])[0].strip()
        so_sanh = bool(d.get("sosanh"))
        chay_moi = bool(d.get("chaymoi"))

        nhan_cha = None
        tieu = ""
        if wid:
            r = next((x for x in danh_sach_cua_so() if x["window_id"] == wid), None)
            if not r:
                self._gui(trang("<div class='o'><h2>Không tìm thấy cửa sổ</h2>"
                                "<p>Mã cửa sổ không có trong manifest. "
                                "<a href='/'>Chọn lại</a></p></div>"), 404)
                return
            su_kien = evtx.doc_su_kien(paths.tep_cua_so(r))
            van_ban = evtx.tom_tat(su_kien)
            nhan_cha = r["technique_parent"]
            tieu = ("<div class='cuaso'>"
                    "<p class='ma'>%s · %s · %s sự kiện</p>"
                    "<p class='vang'>Nhãn đúng <code>%s</code> %s</p>"
                    "<pre>%s</pre></div>"
                    % (html.escape(wid),
                       "tập kiểm tra" if r["split"] == "test" else "tập phát triển",
                       r["n_events"], html.escape(r["technique"]),
                       html.escape(r["technique_name"]),
                       html.escape(van_ban[:1500])))
        elif log:
            van_ban = log
            tieu = ("<div class='cuaso'><p class='ma'>Nhật ký bạn dán vào</p>"
                    "<pre>%s</pre></div>" % html.escape(log[:1500]))
        else:
            self._gui(trang("<div class='o'><h2>Chưa có gì để phân tích</h2>"
                            "<p>Chọn một cửa sổ hoặc dán một đoạn nhật ký. "
                            "<a href='/'>Quay lại</a></p></div>"))
            return

        cac = ["A", "B20"] if so_sanh else ["B20"]
        kq = [phan_tich(van_ban, c, nhan_cha,
                        khoa_dem=("%s|%s" % (wid, c)) if wid else None,
                        dung_dem=not chay_moi) for c in cac]
        cot = "".join(cot_ket_qua(k, nhan_cha) for k in kq)
        khoi = "<div class='doi'>%s</div>" % cot if len(kq) > 1 else \
               "<div class='doi' style='grid-template-columns:1fr'>%s</div>" % cot

        cd = ""
        lop, cau = chan_doan(kq[-1], nhan_cha)
        if cau:
            cd = ("<div class='chandoan %s'><h3>Chẩn đoán</h3><p>%s</p></div>"
                  % (lop, html.escape(cau)))

        cuoi = ("<p class='cuoi'>Hệ thống trả lời câu <strong>nhật ký này thể "
                "hiện Technique nào</strong>, không phải <strong>nhật ký này có "
                "độc hại không</strong>. Với một đoạn nhật ký bình thường nó vẫn "
                "sẽ chỉ ra một Technique nào đó. Đó là giới hạn của bài toán đã "
                "đặt ra, không phải lỗi của mô hình.</p>"
                "<p class='cuoi'><a href='/'>Phân tích một cửa sổ khác</a></p>")
        self._gui(trang(tieu + khoi + cd + cuoi))


def mo_may_chu(cac_cong):
    """Thu tung cong cho den khi bind duoc. Cong 0 = de he dieu hanh tu chon."""
    cuoi = None
    for c in cac_cong:
        try:
            return ThreadingHTTPServer(("127.0.0.1", c), Xu)
        except OSError as e:
            cuoi = e
            print("  cổng %s không dùng được (lỗi %s)" % (c or "hệ điều hành tự chọn", e.errno))
    raise SystemExit("Không mở được cổng nào. Lỗi cuối: %s" % cuoi)


def chuan_bi(cac_wid):
    """Chay truoc va luu vet cho cac cua so se demo.

    Chay truoc o nha, thi lúc bao ve bam cai la ra ngay. Ket qua la THAT, chi
    la sinh tu truoc — trang ket qua ghi ro "phat lai tu vet da luu".
    """
    ds = {r["window_id"]: r for r in danh_sach_cua_so()}
    for wid in cac_wid:
        r = ds.get(wid)
        if not r:
            print("  bỏ qua %s: không có trong manifest" % wid)
            continue
        van_ban = evtx.tom_tat(evtx.doc_su_kien(paths.tep_cua_so(r)))
        for c in ("A", "B20"):
            t0 = time.time()
            k = phan_tich(van_ban, c, r["technique_parent"],
                          khoa_dem="%s|%s" % (wid, c), dung_dem=False)
            print("  %-12s %-6s -> %-24s %.0fs%s"
                  % (wid, k["cau_hinh"], str(k["pred"]), time.time() - t0,
                     "  (LOI: %s)" % k["loi"] if k["loi"] else ""))
    print()
    print("Đã lưu vết vào %s" % DEM_VET)
    return 0


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="python -m src.giao_dien")
    p.add_argument("--cong", type=int, help="chỉ định cổng, ví dụ 8765")
    p.add_argument("--chuan-bi", nargs="+", metavar="WID",
                   help="chạy trước và lưu vết cho các cửa sổ sẽ demo")
    a = p.parse_args(argv)

    if a.chuan_bi:
        print("Đang nạp kho tri thức...")
        tai_nguyen()
        return chuan_bi(a.chuan_bi)

    print("Đang nạp kho tri thức...")
    tai_nguyen()
    may = mo_may_chu([a.cong] if a.cong else CAC_CONG)
    cong_that = may.server_address[1]
    print()
    print("  Sẵn sàng. Mở trình duyệt vào:")
    print()
    print("      http://127.0.0.1:%d" % cong_that)
    print()
    print("  Dừng lại bằng Ctrl+C")
    may.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
