# -*- coding: utf-8 -*-
"""
65_tinh_kappa.py   (KHONG goi LLM - chay tuc thi)
--------------------------------------------------------------------
GD5 - Buoc 34 (phan 2/2): TINH DONG THUAN GIUA HAI NGUOI GAN NHAN, VA MUC
TRUNG KHOP VOI NHAN DO LUAT SINH RA.

Doc phieu_gan_nhan_A.csv, phieu_gan_nhan_B.csv va
knowledge_base/KHONG_MO_dap_an_phieu.csv, roi tinh:

  1. Cohen's kappa giua NGUOI A va NGUOI B.
     Cong thuc: kappa = (Po - Pe) / (1 - Pe), trong do Po la ty le trung nhau
     thuc te, Pe la ty le trung nhau KY VONG neu hai nguoi gan ngau nhien doc
     lap theo dung phan bo nhan cua rieng minh. Kappa tru di phan trung nhau
     do may rui, nen no nghiem khac hon "ty le trung nhau" thuan.
     Thang quy uoc (Landis & Koch 1977): < 0 te hon ngau nhien; 0,01-0,20 rat
     thap; 0,21-0,40 thap; 0,41-0,60 trung binh; 0,61-0,80 kha; 0,81-1,00 rat
     cao.

  2. Muc trung khop cua TUNG NGUOI voi nhan do luat sinh (Accuracy, va kappa
     rieng). Day moi la con so tra loi cau hoi "luat gan nhan co trung voi
     phan doan cua con nguoi khong".

  3. Bang nham lan, de thay LECH THEO HUONG NAO: nguoi bo sot C2, hay nguoi
     bao C2 o cua so lanh tinh.

  4. Tinh rieng tren tap BO cac cua so ma it nhat mot nguoi tra 'khong_chac',
     de biet con so thay doi the nao khi chi xet cac truong hop hai nguoi dam
     ket luan.

CACH DOC KET QUA - HAI KET CUC, CA HAI DEU CO GIA TRI:
  - Neu nguoi trung khop CAO voi nhan do luat: thong tin phan biet C2 CO trong
    ban tom tat, va LLM dang kem hon nguoi tren cung van ban (C' dat Family
    76% nhung Precision chi 0,35). Day la phat hien manh.
  - Neu nguoi trung khop THAP: xac nhan doc lap cho ket luan am o Buoc 25 -
    ba dac trung thong ke khong du de tach hai lop - va lan nay bang NGUOI
    that chu khong bang mo hinh. Cung la phat hien manh, va no bao ve ca
    pipeline: no that bai o cho nguoi cung that bai.

Cach chay (trong C:\\Du an\\project, sau khi ca hai nguoi da gan xong):
    python 65_tinh_kappa.py
--------------------------------------------------------------------
"""

import argparse
import collections
import itertools
import sys

import pandas as pd

HOP_LE = {"co_c2", "khong_c2", "khong_chac"}


def kappa(a, b):
    """Cohen's kappa cho hai danh sach nhan cung do dai."""
    n = len(a)
    if n == 0:
        return None, None, None
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    if pe >= 1.0:
        return None, po, pe
    return (po - pe) / (1 - pe), po, pe


def muc(k):
    if k is None:
        return "khong tinh duoc"
    if k < 0:
        return "te hon ngau nhien"
    for nguong, ten in ((0.20, "rat thap"), (0.40, "thap"), (0.60, "trung binh"),
                        (0.80, "kha"), (1.01, "rat cao")):
        if k <= nguong:
            return ten
    return "?"


VIET_TAT = {"c": "co_c2", "k": "khong_c2", "?": "khong_chac",
            "co_c2": "co_c2", "khong_c2": "khong_c2", "khong_chac": "khong_chac"}


def doc_tra_loi_ngan(s):
    """Doc dong tra loi go tu dien thoai: 'W01=K W02=C W03=? ...'"""
    out = {}
    for phan in str(s).replace(",", " ").split():
        if "=" not in phan:
            continue
        ma, gt = phan.split("=", 1)
        gt = gt.strip().lower()
        if gt in VIET_TAT:
            out[ma.strip().upper()] = VIET_TAT[gt]
    return out


def doc_phieu(path, ten, tra_loi_ngan=None):
    df = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if tra_loi_ngan:
        m = doc_tra_loi_ngan(tra_loi_ngan)
        thieu = [x for x in df["ma_cua_so"].astype(str) if x.upper() not in m]
        if thieu:
            print(f"[!] Nguoi {ten}: dong tra loi thieu {len(thieu)} ma "
                  f"({', '.join(thieu[:8])}...). Can du {len(df)} ma.")
            return None
        df["nhan_cua_ban"] = [m[str(x).upper()] for x in df["ma_cua_so"]]
        if "ly_do" not in df.columns:
            df["ly_do"] = ""
        print(f"[+] Nguoi {ten}: da doc {len(m)} nhan tu dong tra loi go tay")
    if "nhan_cua_ban" not in df.columns:
        print(f"[!] {path} khong co cot 'nhan_cua_ban'.")
        return None
    df["nhan"] = df["nhan_cua_ban"].astype(str).str.strip().str.lower()
    df["nhan"] = df["nhan"].map(lambda x: VIET_TAT.get(x, x))
    trong = df[df["nhan"] == ""]
    sai = df[(df["nhan"] != "") & (~df["nhan"].isin(HOP_LE))]
    if len(trong):
        print(f"[!] Nguoi {ten}: con {len(trong)} dong CHUA dien "
              f"({', '.join(trong['ma_cua_so'].head(8))}...). Hay dien het roi chay lai.")
        return None
    if len(sai):
        print(f"[!] Nguoi {ten}: {len(sai)} dong co gia tri khong hop le: "
              f"{sorted(set(sai['nhan']))}. Chi dung: {', '.join(sorted(HOP_LE))}")
        return None
    if "ly_do" not in df.columns:
        df["ly_do"] = ""
    return df[["ma_cua_so", "nhan", "ly_do"]].rename(columns={"nhan": f"nhan_{ten}"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="phieu_gan_nhan_A.csv")
    ap.add_argument("--b", default="phieu_gan_nhan_B.csv")
    ap.add_argument("--dap-an", default="knowledge_base/KHONG_MO_dap_an_phieu.csv")
    ap.add_argument("--dap-an-b", default=None,
                    help="Dap an RIENG cho phieu B. Dung khi B la LAN GAN THU HAI "
                         "cua cung mot nguoi (--lan 2 o script 64): luc do ma_cua_so "
                         "khac nhau giua hai lan, nen phai ghep theo session_id.")
    ap.add_argument("--tra-loi-a", default=None,
                    help="Dong tra loi go tay cho phieu A, dang 'W01=K W02=C W03=?'. "
                         "Dung khi nguoi gan nhan khong co may tinh.")
    ap.add_argument("--tra-loi-b", default=None, help="Nhu tren, cho phieu B.")
    ap.add_argument("--ten-a", default="A", help="Nhan hien thi cho phieu A")
    ap.add_argument("--ten-b", default="B", help="Nhan hien thi cho phieu B")
    ap.add_argument("--mot-nguoi", action="store_true",
                    help="Ghi ro day la MOT nguoi gan hai lan (do tin cay noi tai), "
                         "khong phai hai nguoi doc lap. Chi doi cach dien giai in ra.")
    ap.add_argument("--out", default="knowledge_base/step34_kappa.csv")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    A = doc_phieu(args.a, "A", args.tra_loi_a)
    B = doc_phieu(args.b, "B", args.tra_loi_b)
    if A is None or B is None:
        return
    D = pd.read_csv(args.dap_an, encoding="utf-8-sig",
                    keep_default_na=False, na_values=[])
    if args.dap_an_b:
        # B la lan gan thu hai: ma_cua_so khac nhau giua hai lan, phai ghep
        # qua session_id that trong hai file dap an.
        Db = pd.read_csv(args.dap_an_b, encoding="utf-8-sig",
                         keep_default_na=False, na_values=[])
        a = A.merge(D[["ma_cua_so", "session_id_that", "nhan_do_luat"]], on="ma_cua_so")
        b = B.merge(Db[["ma_cua_so", "session_id_that"]], on="ma_cua_so")
        m = a.merge(b[["session_id_that", "nhan_B", "ly_do"]], on="session_id_that",
                    suffixes=("", "_b2"))
        print(f"[+] Ghep hai lan gan theo session_id (ma cua so khac nhau giua "
              f"hai lan)")
    else:
        m = A.merge(B, on="ma_cua_so", suffixes=("_A", "_B")).merge(
            D[["ma_cua_so", "nhan_do_luat"]], on="ma_cua_so")
    if len(m) != len(A):
        print(f"[!] Chi ghep duoc {len(m)}/{len(A)} dong - khong khop. Kiem tra lai "
              f"xem hai phieu co cung --seed va --n khong.")
        return
    quan_he = ("MOT nguoi gan HAI lan (do tin cay noi tai)" if args.mot_nguoi
               else "HAI nguoi gan doc lap")
    print(f"[+] Da doc {len(m)} cua so, dien day du. Quan he: {quan_he}\n")

    print("=" * 78)
    print("1. DONG THUAN GIUA HAI NGUOI GAN NHAN")
    print("=" * 78)
    k, po, pe = kappa(list(m["nhan_A"]), list(m["nhan_B"]))
    print(f"  Ty le trung nhau thuc te (Po)   : {po:.3f}")
    print(f"  Ty le trung nhau ky vong  (Pe)  : {pe:.3f}")
    print(f"  Cohen's kappa                   : "
          f"{'%.3f' % k if k is not None else '-'}  ({muc(k)})")

    print("\n  Bang cheo A x B:")
    nhan = sorted(HOP_LE)
    print("     " + "".join(f"{x:>12}" for x in ["B ->"] + nhan))
    for x in nhan:
        hang = [sum(1 for _, r in m.iterrows()
                    if r["nhan_A"] == x and r["nhan_B"] == y) for y in nhan]
        print(f"{x:>12}" + "".join(f"{v:>12}" for v in hang))

    print("\n" + "=" * 78)
    print("2. TUNG NGUOI SO VOI NHAN DO LUAT SINH")
    print("=" * 78)
    for ten in ("A", "B"):
        sub = m[m[f"nhan_{ten}"] != "khong_chac"]
        dung = sum(1 for _, r in sub.iterrows()
                   if r[f"nhan_{ten}"] == r["nhan_do_luat"])
        kk, _, _ = kappa(list(sub[f"nhan_{ten}"]), list(sub["nhan_do_luat"]))
        n_kc = sum(1 for _, r in m.iterrows() if r[f"nhan_{ten}"] == "khong_chac")
        print(f"  Nguoi {ten}: trung khop {dung}/{len(sub)} = "
              f"{dung / max(len(sub), 1):.1%}  | kappa voi luat = "
              f"{'%.3f' % kk if kk is not None else '-'} ({muc(kk)})  | "
              f"tra 'khong_chac' {n_kc}/{len(m)}")

    print("\n  Lech theo huong nao (chi xet cac dong khong phai 'khong_chac'):")
    for ten in ("A", "B"):
        sub = m[m[f"nhan_{ten}"] != "khong_chac"]
        bo_sot = sum(1 for _, r in sub.iterrows()
                     if r["nhan_do_luat"] == "co_c2" and r[f"nhan_{ten}"] == "khong_c2")
        bao_lam = sum(1 for _, r in sub.iterrows()
                      if r["nhan_do_luat"] == "khong_c2" and r[f"nhan_{ten}"] == "co_c2")
        n_pos = sum(1 for _, r in sub.iterrows() if r["nhan_do_luat"] == "co_c2")
        n_neg = len(sub) - n_pos
        print(f"    Nguoi {ten}: bo sot C2 {bo_sot}/{n_pos}  |  "
              f"bao C2 o cua so lanh tinh {bao_lam}/{n_neg}")

    print("\n" + "=" * 78)
    print("3. CHI XET CAC CUA SO MA CA HAI NGUOI DEU DAM KET LUAN")
    print("=" * 78)
    chac = m[(m["nhan_A"] != "khong_chac") & (m["nhan_B"] != "khong_chac")]
    if len(chac) < 2:
        print("  Khong du dong de tinh.")
    else:
        k2, po2, _ = kappa(list(chac["nhan_A"]), list(chac["nhan_B"]))
        print(f"  Con {len(chac)}/{len(m)} cua so. Trung nhau {po2:.1%}, "
              f"kappa = {'%.3f' % k2 if k2 is not None else '-'} ({muc(k2)})")

    m.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"\n[+] Da luu bang ghep: {args.out}")

    print("\n" + "=" * 78)
    print("CACH DOC KET QUA")
    print("=" * 78)
    print("  - Kappa GIUA HAI NGUOI do do RO RANG cua nhiem vu: thap nghia la")
    print("    chinh con nguoi cung khong thong nhat duoc tu ban tom tat.")
    print("  - Kappa cua NGUOI voi LUAT tra loi cau hoi quan trong hon:")
    print("      cao -> thong tin phan biet C2 CO trong ban tom tat, va LLM dang")
    print("             kem hon nguoi tren cung van ban (C' Precision chi 0,35).")
    print("      thap -> xac nhan doc lap cho ket luan am o Buoc 25, bang NGUOI")
    print("              that chu khong bang mo hinh.")
    print("  - Phai ghi vao bao cao: co mau, quy trinh che dia chi, va viec hai")
    print("    nguoi co gan doc lap hay khong. Neu da trao doi thi kappa khong con")
    print("    la do doc lap va phai noi ro.")
    _ = itertools


if __name__ == "__main__":
    main()
