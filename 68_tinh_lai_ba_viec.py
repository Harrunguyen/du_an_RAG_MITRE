# -*- coding: utf-8 -*-
"""
68_tinh_lai_ba_viec.py  --  Tinh lai ba viec con lai cua bao cao giua ky.

KHONG chay lai mo hinh. Chi doc cac tep JSON ket qua da co trong
knowledge_base/ va tinh lai bang thong ke dung thiet ke.

  Viec 1 : RQ2 hien dung Fisher cho mot thiet ke GHEP CAP (cung 150 cua so).
           Tinh lai bang McNemar chinh xac tren cac cap lech.
             - phang      B'  : knowledge_base/step27_bphay.json   (script 58)
             - phan cap   C'  : knowledge_base/step26_thu.json      (script 58)

  Viec 2 : Con so "67,2 diem" lay 37/50 tru 3/44 - hai mau so khac nhau.
           Tinh lai tren dung cac cua so ma CA HAI cau hinh deu co ket qua.
             - knowledge_base/step35_three.json, nhanh_b: B'' va C'

  Viec 3 : Cau hinh phang B' cho 28,0% o step27 nhung 38,0% o step35.
           Doi chieu tung cua so de biet lech do khac mau hay khac lan chay.

Ket qua ghi ra knowledge_base/step36_tinh_lai.json. Khong ghi de tep nao.
"""
import json
import math
import os
import sys
from fractions import Fraction

KB = "knowledge_base"


# ---------------------------------------------------------------- thong ke
def wilson(k, n, z=1.959963984540054):
    """Khoang tin cay Wilson 95% cho ty le k/n. Tra ve (thap, cao) theo %."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    tam = (p + z * z / (2 * n)) / d
    nua = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, tam - nua) * 100, min(1.0, tam + nua) * 100)


def mcnemar_chinh_xac(b, c):
    """McNemar CHINH XAC hai phia tren cac cap lech.

    b = so cap chi cau hinh 1 dung, c = so cap chi cau hinh 2 dung.
    Duoi gia thuyet khong, moi cap lech nga ve mot phia voi xac suat 1/2,
    nen so cap nga ve mot phia ~ Binom(b + c, 1/2).
    """
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tong = sum(Fraction(math.comb(n, i), 1) for i in range(k + 1))
    p = Fraction(2, 1) * tong / Fraction(2 ** n, 1)
    return float(min(Fraction(1, 1), p))


def fisher_chinh_xac(a, b, c, d):
    """Fisher chinh xac hai phia cho bang 2x2 [[a,b],[c,d]] (hai nhom DOC LAP).
    Chi tinh de doi chieu - thiet ke ghep cap khong dung kiem dinh nay."""
    n = a + b + c + d
    r1, r2 = a + b, c + d
    c1 = a + c

    def pr(x):
        y = r1 - x
        if y < 0 or (c1 - x) < 0 or (r2 - (c1 - x)) < 0:
            return Fraction(0, 1)
        return Fraction(
            math.comb(r1, x) * math.comb(r2, c1 - x), math.comb(n, c1))

    p_obs = pr(a)
    tong = sum(pr(x) for x in range(0, min(r1, c1) + 1) if pr(x) <= p_obs)
    return float(min(Fraction(1, 1), tong))


# ---------------------------------------------------------------- tien ich
def la_loi(pred):
    v = str(pred).strip().lower()
    return v.startswith("error") or v in ("", "nan")


def la_phat_hien(pred):
    v = str(pred).strip().lower()
    return v not in ("none", "uncertain", "benign", "nan", "") \
        and not v.startswith("error")


def family(tid):
    return str(tid).split(".")[0]


def dung_family(r):
    return la_phat_hien(r["pred"]) and family(r["gt"]) == family(r["pred"])


def dung_exact(r):
    return la_phat_hien(r["pred"]) \
        and str(r["gt"]).strip() == str(r["pred"]).strip()


def la_duong(r):
    """Cua so thuoc lop duong cua bo danh gia."""
    return str(r.get("gt", "")).strip().lower() not in ("none", "", "nan")


def doc(ten):
    with open(os.path.join(KB, ten), encoding="utf-8") as f:
        return json.load(f)


def bang_ghep(rows1, rows2, dung):
    """Ghep hai danh sach theo idx, chi giu cua so DUONG va KHONG LOI o ca hai.
    Tra ve (a, b, c, d, idx_giu) voi
      a = ca hai dung, b = chi 1 dung, c = chi 2 dung, d = ca hai sai."""
    m1 = {r["idx"]: r for r in rows1}
    m2 = {r["idx"]: r for r in rows2}
    chung = sorted(set(m1) & set(m2))
    a = b = c = d = 0
    giu = []
    for i in chung:
        r1, r2 = m1[i], m2[i]
        if not la_duong(r1):
            continue
        if la_loi(r1["pred"]) or la_loi(r2["pred"]):
            continue
        giu.append(i)
        u, v = dung(r1), dung(r2)
        if u and v:
            a += 1
        elif u and not v:
            b += 1
        elif v and not u:
            c += 1
        else:
            d += 1
    return a, b, c, d, giu


def dong(ten, k, n):
    lo, hi = wilson(k, n)
    return "%-28s %2d/%-3d = %5.1f%%   Wilson 95%% [%.1f%%; %.1f%%]" % (
        ten, k, n, 100 * k / n if n else 0, lo, hi)


# =========================================================== VIEC 1: RQ2
def viec_1():
    print("=" * 78)
    print("VIEC 1 - RQ2: thay Fisher bang McNemar chinh xac (thiet ke ghep cap)")
    print("=" * 78)
    d_phang = doc("step27_bphay.json")
    d_phancap = doc("step26_thu.json")
    r_phang = [r for r in d_phang["runs"] if r["cau_hinh"] == "B'"][0]
    r_phancap = [r for r in d_phancap["runs"] if r["cau_hinh"] == "C'"][0]

    print("  Nguon  phang   : step27_bphay.json  cau hinh B'  (script 58)")
    print("  Nguon  phan cap: step26_thu.json    cau hinh C'  (script 58)")
    print("  Ground truth   : %s | %s" % (d_phang["gt_file"], d_phancap["gt_file"]))

    i1 = {r["idx"] for r in r_phang["rows"]}
    i2 = {r["idx"] for r in r_phancap["rows"]}
    cung_mau = i1 == i2
    print("  Tap cua so     : %d vs %d  |  TRUNG KHOP: %s"
          % (len(i1), len(i2), "CO" if cung_mau else "KHONG"))
    if not cung_mau:
        print("  [!] Khong cung tap cua so -> McNemar KHONG ap dung.")
        print("      Chi lech: %s" % sorted(i1 ^ i2)[:20])

    kq = {"cung_mau": cung_mau, "n_phang": len(i1), "n_phancap": len(i2)}
    for nhan, dung in (("Family", dung_family), ("Exact", dung_exact)):
        a, b, c, d, giu = bang_ghep(r_phang["rows"], r_phancap["rows"], dung)
        n = a + b + c + d
        k1, k2 = a + b, a + c
        p_mc = mcnemar_chinh_xac(b, c)
        p_fi = fisher_chinh_xac(k2, n - k2, k1, n - k1)
        print()
        print("  --- Muc %s, tren %d cua so duong hop le o CA HAI cau hinh ---"
              % (nhan, n))
        print("   " + dong("phang B'", k1, n))
        print("   " + dong("phan cap C'", k2, n))
        print("    Chenh lech          : %+.1f diem" % (100 * (k2 - k1) / n if n else 0))
        print("    Bang ghep cap       : ca hai dung=%d | chi phang=%d | "
              "chi phan cap=%d | ca hai sai=%d" % (a, b, c, d))
        print("    McNemar chinh xac   : p = %.6g   (cap lech: %d vs %d)   <-- DUNG"
              % (p_mc, b, c))
        print("    Fisher chinh xac    : p = %.6g   (chi doi chieu, KHONG dung)" % p_fi)
        kq[nhan] = {"n": n, "phang": k1, "phancap": k2,
                    "wilson_phang": wilson(k1, n), "wilson_phancap": wilson(k2, n),
                    "ca_hai_dung": a, "chi_phang": b, "chi_phancap": c,
                    "ca_hai_sai": d, "mcnemar_p": p_mc, "fisher_p": p_fi,
                    "chenh_diem": 100 * (k2 - k1) / n if n else 0}
    return kq


# ================================================ VIEC 2: 67,2 diem cung mau
def viec_2():
    print()
    print("=" * 78)
    print("VIEC 2 - tinh lai chenh lech B'' vs C' tren CUNG mot tap cua so")
    print("=" * 78)
    d = doc("step35_three.json")
    nb, cu = d["nhanh_b"], d["tong_hop_b"]
    print("  Nguon          : step35_three.json, nhanh_b  (script 67)")
    print("  So cu: C' %d/%d = %.1f%%  tru  B'' %d/%d = %.1f%%  = %.1f diem"
          % (cu["C'"]["family"], cu["C'"]["n"],
             100 * cu["C'"]["family"] / cu["C'"]["n"],
             cu["B''"]["family"], cu["B''"]["n"],
             100 * cu["B''"]["family"] / cu["B''"]["n"],
             100 * cu["C'"]["family"] / cu["C'"]["n"]
             - 100 * cu["B''"]["family"] / cu["B''"]["n"]))
    print("         -> hai mau so khac nhau (%d va %d), khong tru duoc."
          % (cu["C'"]["n"], cu["B''"]["n"]))

    n_loi_bpp = sum(1 for r in nb["B''"] if la_loi(r["pred"]))
    n_loi_cp = sum(1 for r in nb["C'"] if la_loi(r["pred"]))
    print("  So cua so loi  : B'' = %d  |  C' = %d" % (n_loi_bpp, n_loi_cp))

    kq = {"n_loi_bpp": n_loi_bpp, "n_loi_cp": n_loi_cp}
    for nhan, dung in (("Family", dung_family), ("Exact", dung_exact)):
        a, b, c, d2, giu = bang_ghep(nb["B''"], nb["C'"], dung)
        n = a + b + c + d2
        k1, k2 = a + b, a + c
        p_mc = mcnemar_chinh_xac(b, c)
        print()
        print("  --- Muc %s, tren %d cua so CA HAI deu co ket qua hop le ---"
              % (nhan, n))
        print("   " + dong("B'' (phang, thu 697)", k1, n))
        print("   " + dong("C'  (phan cap)", k2, n))
        print("    Chenh lech          : %+.1f diem  (cung mau so n=%d)"
              % (100 * (k2 - k1) / n if n else 0, n))
        print("    Bang ghep cap       : ca hai dung=%d | chi B''=%d | chi C'=%d | "
              "ca hai sai=%d" % (a, b, c, d2))
        print("    McNemar chinh xac   : p = %.6g" % p_mc)
        kq[nhan] = {"n": n, "bpp": k1, "cp": k2,
                    "wilson_bpp": wilson(k1, n), "wilson_cp": wilson(k2, n),
                    "ca_hai_dung": a, "chi_bpp": b, "chi_cp": c, "ca_hai_sai": d2,
                    "mcnemar_p": p_mc,
                    "chenh_diem": 100 * (k2 - k1) / n if n else 0}
    return kq


# ================================================ VIEC 3: 28,0% vs 38,0%
def viec_3():
    print()
    print("=" * 78)
    print("VIEC 3 - doi chieu B': 28,0% (step27) voi 38,0% (step35)")
    print("=" * 78)
    d27 = doc("step27_bphay.json")
    d35 = doc("step35_three.json")
    r27 = [r for r in d27["runs"] if r["cau_hinh"] == "B'"][0]["rows"]
    r35 = d35["nhanh_b"]["B'"]
    print("  step27_bphay.json : script 58, %s" % d27["gt_file"])
    print("  step35_three.json : script 67, %s, sample=%s"
          % (d35["gt_file"], d35.get("sample")))

    a27 = {r["idx"]: r for r in r27 if la_duong(r)}
    a35 = {r["idx"]: r for r in r35 if la_duong(r)}
    i1, i2 = set(a27), set(a35)
    chung = i1 & i2
    print()
    print("  Cua so duong      : step27 = %d  |  step35 = %d" % (len(i1), len(i2)))
    print("  Trung khop idx    : %d / %d  -> %s"
          % (len(chung), max(len(i1), len(i2)),
             "CUNG MOT TAP CUA SO" if i1 == i2 else "KHAC TAP CUA SO"))
    if i1 != i2:
        print("    chi o step27: %s" % sorted(i1 - i2)[:15])
        print("    chi o step35: %s" % sorted(i2 - i1)[:15])

    print("  So loi tren tap chung: step27 = %d  |  step35 = %d"
          % (sum(1 for i in chung if la_loi(a27[i]["pred"])),
             sum(1 for i in chung if la_loi(a35[i]["pred"]))))

    a, b, c, d2, giu = bang_ghep([a27[i] for i in sorted(chung)],
                                 [a35[i] for i in sorted(chung)], dung_family)
    n = a + b + c + d2
    k27, k35 = a + b, a + c
    p_mc = mcnemar_chinh_xac(b, c)
    print()
    print("  --- Muc Family, tren %d cua so hop le o ca hai lan chay ---" % n)
    print("   " + dong("step27 (19/10)", k27, n))
    print("   " + dong("step35 (21/10)", k35, n))
    print("    Bang ghep cap     : ca hai dung=%d | chi step27=%d | chi step35=%d | "
          "ca hai sai=%d" % (a, b, c, d2))
    print("    McNemar chinh xac : p = %.6g" % p_mc)

    khac = [i for i in sorted(chung)
            if str(a27[i]["pred"]).strip() != str(a35[i]["pred"]).strip()]
    print()
    print("  So cua so co DU DOAN khac nhau (khong chi dung/sai): %d / %d = %.1f%%"
          % (len(khac), len(chung), 100 * len(khac) / len(chung) if chung else 0))
    print("  Mau 12 cua so dau tien lech nhau:")
    print("    %-6s %-14s %-18s %-18s" % ("idx", "gt", "step27", "step35"))
    for i in khac[:12]:
        print("    %-6d %-14s %-18s %-18s"
              % (i, a27[i]["gt"], a27[i]["pred"], a35[i]["pred"]))

    ket = ("KHAC LAN CHAY (cung tap cua so, cung ma truy xuat)" if i1 == i2
           else "KHAC TAP CUA SO")
    print()
    print("  Ket luan: %s" % ket)
    return {"cung_tap_cua_so": i1 == i2, "n_chung": len(chung),
            "family_step27": k27, "family_step35": k35, "n": n,
            "wilson_step27": wilson(k27, n), "wilson_step35": wilson(k35, n),
            "ca_hai_dung": a, "chi_step27": b, "chi_step35": c, "ca_hai_sai": d2,
            "mcnemar_p": p_mc, "n_du_doan_khac": len(khac),
            "ty_le_du_doan_khac": 100 * len(khac) / len(chung) if chung else 0,
            "ket_luan": ket}


# ============================= VIEC 1b: RQ2 do trong CUNG MOT lan chay
def viec_1b():
    """step27 (phang) va step26 (phan cap) la hai LAN CHAY khac nhau, nen
    chenh lech cua chung con cong them bien thien giua cac lan chay (xem
    Viec 3). Trong step35, ca hai cau hinh chay trong CUNG mot phien tren
    cung 50 cua so - day la phep do RQ2 sach nhat dang co."""
    print()
    print("=" * 78)
    print("VIEC 1b - RQ2 do trong CUNG MOT lan chay (step35: B' va C' cung phien)")
    print("=" * 78)
    nb = doc("step35_three.json")["nhanh_b"]
    kq = {}
    for nhan, dung in (("Family", dung_family), ("Exact", dung_exact)):
        a, b, c, d, giu = bang_ghep(nb["B'"], nb["C'"], dung)
        n = a + b + c + d
        k1, k2 = a + b, a + c
        p_mc = mcnemar_chinh_xac(b, c)
        print()
        print("  --- Muc %s, tren %d cua so duong, cung mot lan chay ---" % (nhan, n))
        print("   " + dong("phang B'", k1, n))
        print("   " + dong("phan cap C'", k2, n))
        print("    Chenh lech          : %+.1f diem" % (100 * (k2 - k1) / n if n else 0))
        print("    Bang ghep cap       : ca hai dung=%d | chi phang=%d | "
              "chi phan cap=%d | ca hai sai=%d" % (a, b, c, d))
        print("    McNemar chinh xac   : p = %.6g   (cap lech: %d vs %d)" % (p_mc, b, c))
        kq[nhan] = {"n": n, "phang": k1, "phancap": k2,
                    "wilson_phang": wilson(k1, n), "wilson_phancap": wilson(k2, n),
                    "ca_hai_dung": a, "chi_phang": b, "chi_phancap": c,
                    "ca_hai_sai": d, "mcnemar_p": p_mc,
                    "chenh_diem": 100 * (k2 - k1) / n if n else 0}
    return kq


# ================= Phu: phan bo du doan cua B' o hai lan chay
def phan_bo_bphay():
    """Neu lech giua hai lan chay den tu ham grounding khac nhau thi phan bo
    du doan phai LECH HE THONG. Neu phan bo gan nhu nhau ma tung cua so lai
    doi, thi do la bien thien giua cac lan chay."""
    import collections
    print()
    print("=" * 78)
    print("PHU - phan bo du doan cua cau hinh phang o hai lan chay")
    print("=" * 78)
    d27 = doc("step27_bphay.json")
    nb = doc("step35_three.json")["nhanh_b"]
    r27 = [r for r in d27["runs"] if r["cau_hinh"] == "B'"][0]["rows"]
    c27 = collections.Counter(str(r["pred"]).strip()
                              for r in r27 if la_duong(r))
    c35 = collections.Counter(str(r["pred"]).strip()
                              for r in nb["B'"] if la_duong(r))
    keys = sorted(set(c27) | set(c35), key=lambda k: -(c27[k] + c35[k]))
    print("  %-20s %8s %8s" % ("du doan", "step27", "step35"))
    for k in keys:
        print("  %-20s %8d %8d" % (k, c27[k], c35[k]))
    return {"step27": dict(c27), "step35": dict(c35)}


def main():
    if not os.path.isdir(KB):
        sys.exit("[!] Khong thay %s - chay tu thu muc goc cua du an." % KB)
    kq = {"viec_1_rq2_mcnemar": viec_1(),
          "viec_1b_cung_lan_chay": viec_1b(),
          "viec_2_cung_mau_so": viec_2(),
          "viec_3_doi_chieu_bphay": viec_3(),
          "phu_phan_bo_bphay": phan_bo_bphay()}
    out = os.path.join(KB, "step36_tinh_lai.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=2, default=str)
    print()
    print("[+] Da ghi %s" % out)


if __name__ == "__main__":
    main()
