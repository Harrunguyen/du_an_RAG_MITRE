# -*- coding: utf-8 -*-
"""
48_rule_based_beacon.py   (KHONG goi LLM - chay trong vai giay)
--------------------------------------------------------------------
GD5 - Buoc 14: HAI LOP CO TACH DUOC BANG CHINH CAC CON SO TRONG BAN TOM TAT KHONG?

Buoc 12 va 13 cho thay ca qwen2.5:7b lan qwen2.5:14b deu khong ap dung duoc cac
tieu chi beaconing: mo hinh doc lai dung cac tieu chi trong prompt roi KHANG DINH
chung khong co mat, trong khi con so nam ngay trong doan log. Vay cau hoi tiep theo
khong con la "prompt viet the nao" ma la:

    Chinh cac con so do - so ket noi, muc tap trung ve mot dich, do deu cua nhip -
    co du de tach 12 phien C2 khoi 100 cua so luu luong thong thuong hay khong?

Neu CO: nut that nam o LLM, va buoc phat hien nen giao cho mot bo loc tinh toan
        xac dinh, con LLM chi lam viec no lam tot (anh xa sang MITRE ATT&CK).
Neu KHONG: nut that nam o CACH BIEU DIEN DU LIEU. Ban tom tat thong ke khong mang
        du thong tin, va do moi la ket luan cua de tai.

CACH LAM TRUNG THUC: khong chon mot bo nguong roi noi "nhin xem, no chay duoc".
Script QUET MOT LUOI nguong va in TOAN BO bang danh doi phat hien / bao dong gia.
Nguoi doc tu nhin duong cong, thay ro co diem nao vua dat ca hai nguong hay khong.
Ba dac trung, deu doc truc tiep tu van ban tom tat da sinh o Buoc 11:
  - so ket noi trong cua so
  - ty le ket noi di ve dich pho bien nhat (muc tap trung)
  - do lech chuan chia cho trung vi cua khoang cach thoi gian (nhip cang deu, cang nho)

Cach chay (trong C:\\Du an\\project):
    python 48_rule_based_beacon.py > step14_rule_based.txt
--------------------------------------------------------------------
"""

import argparse
import json
import re
import sys

BASE_JSON = "knowledge_base/step11_false_alarm.json"
MIN_DETECT, MAX_FALSE_ALARM = 9, 0.10

RE_CONN = re.compile(r"summary:\s*(\d+)\s+connections\s*\((\d+)\s+log events")
# Chu y: dia chi IP co chua dau cham, nen khong duoc dung [^.]+ o day.
RE_DST = re.compile(r"Destination addresses \(log events\):\s*(.+?)\.\s*Destination ports")
RE_FIRST_CNT = re.compile(r"\((\d+)\)")
RE_GAP = re.compile(r"Time between consecutive connections:\s*median\s*([\d.]+)\s*s,"
                    r"\s*mean\s*([\d.]+)\s*s,\s*standard deviation\s*([\d.]+)\s*s")


def parse(text):
    """Rut ba dac trung tu van ban tom tat. Tra ve None neu thieu thong tin."""
    m = RE_CONN.search(text)
    if not m:
        return None
    n_conn, n_events = int(m.group(1)), int(m.group(2))

    d = RE_DST.search(text)
    if not d:
        return None
    counts = [int(x) for x in RE_FIRST_CNT.findall(d.group(1))]
    if not counts:
        return None
    concentration = counts[0] / n_events if n_events else 0

    g = RE_GAP.search(text)
    if not g:
        # Cua so qua it ket noi nen khong tinh duoc khoang cach thoi gian.
        return {"n_conn": n_conn, "concentration": concentration, "cv": None}
    med, _mean, std = float(g.group(1)), float(g.group(2)), float(g.group(3))
    cv = std / med if med > 0 else (0.0 if std == 0 else float("inf"))
    return {"n_conn": n_conn, "concentration": concentration, "cv": cv}


def flags(f, n_min, conc_min, cv_max):
    if f is None or f["cv"] is None:
        return False
    return (f["n_conn"] >= n_min and f["concentration"] >= conc_min and f["cv"] <= cv_max)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE_JSON)
    ap.add_argument("--out", default="knowledge_base/step14_rule_based.json")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    with open(args.base, encoding="utf-8") as f:
        items = json.load(f)["items"]
    for it in items:
        it["feat"] = parse(it["text"])

    atk = [it for it in items if it["nhom"] == "tan_cong_da_biet"]
    unv = [it for it in items if it["nhom"] == "chua_kiem_chung"]
    bad = [it for it in items if it["feat"] is None]
    print(f"[+] {len(atk)} phien C2, {len(unv)} cua so chua kiem chung")
    if bad:
        print(f"[!] {len(bad)} cua so khong doc duoc dac trung tu van ban - bi loai khoi phep do")

    print("\n" + "=" * 74)
    print("DAC TRUNG DO DUOC (de doi chieu bang mat truoc khi quet nguong)")
    print("=" * 74)
    for nhom, group in (("12 phien C2", atk), ("100 cua so chua kiem chung", unv)):
        ok = [it["feat"] for it in group if it["feat"] and it["feat"]["cv"] is not None]
        if not ok:
            continue
        def rng(key):
            v = sorted(x[key] for x in ok)
            return f"{v[0]:.2f} - {v[-1]:.2f} (trung vi {v[len(v) // 2]:.2f})"
        print(f"\n{nhom}  ({len(ok)} cua so tinh duoc nhip)")
        print(f"  so ket noi        : {rng('n_conn')}")
        print(f"  muc tap trung     : {rng('concentration')}")
        print(f"  do lech / trung vi: {rng('cv')}")

    print("\n" + "=" * 74)
    print("QUET LUOI NGUONG - TOAN BO ket qua, khong chon loc")
    print("=" * 74)
    print(f"Tieu chi dat ra tu truoc: phat hien >= {MIN_DETECT}/12 VA bao dong gia "
          f"<= {MAX_FALSE_ALARM:.0%}\n")
    print(f"{'so ket noi':>11} {'tap trung':>10} {'lech/trung vi':>14} | "
          f"{'phat hien':>10} {'bao dong gia':>13} {'ty le':>7} | {'ket luan':>10}")

    results, passed = [], []
    for n_min in (5, 10, 30, 60, 100, 150):
        for conc in (0.80, 0.90, 0.95, 1.00):
            for cv_max in (0.2, 0.4, 0.6, 1.0, 1.5):
                det = sum(1 for it in atk if flags(it["feat"], n_min, conc, cv_max))
                fa = sum(1 for it in unv if flags(it["feat"], n_min, conc, cv_max))
                rate = fa / len(unv) if unv else 0
                ok = det >= MIN_DETECT and rate <= MAX_FALSE_ALARM
                row = {"n_min": n_min, "conc": conc, "cv_max": cv_max,
                       "detect": det, "false_alarm": fa, "rate": rate, "dat": ok}
                results.append(row)
                if ok:
                    passed.append(row)
                print(f"{n_min:>11} {conc:>10.2f} {cv_max:>14.1f} | "
                      f"{det:>7}/12 {fa:>10}/{len(unv):<3} {rate:>7.1%} | "
                      f"{'DAT' if ok else '':>10}")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"base": args.base, "grid": results,
                   "items": [{k: v for k, v in it.items() if k != "text"} for it in items]},
                  f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 74)
    print("KET LUAN")
    print("=" * 74)
    best = max(results, key=lambda r: (r["detect"], -r["rate"]))
    print(f"Diem phat hien cao nhat trong luoi: {best['detect']}/12 "
          f"voi bao dong gia {best['rate']:.1%} "
          f"(so ket noi >= {best['n_min']}, tap trung >= {best['conc']:.2f}, "
          f"lech/trung vi <= {best['cv_max']}).")
    if passed:
        print(f"\nCO {len(passed)} bo nguong dat ca hai tieu chi. Nghia la ba con so trong ban")
        print("tom tat DU de tach hai lop, va nut that nam o LLM chu khong o du lieu.")
        print("=> Buoc phat hien nen giao cho bo loc tinh toan xac dinh; LLM giu vai tro")
        print("   anh xa sang MITRE ATT&CK, viec ma no lam tot (11-12/12 o Buoc 9).")
        print("\nLUU Y BAT BUOC khi viet bao cao: cac nguong nay duoc chon bang cach quet tren")
        print("CHINH tap danh gia nay, nen chung la gia tri PHU HOP VOI TAP NAY, chua phai")
        print("nguong tong quat. Phai kiem chung lai tren du lieu khac truoc khi cong bo.")
    else:
        print("\nKHONG bo nguong nao trong luoi dat ca hai tieu chi. Nghia la ba con so trong")
        print("ban tom tat KHONG du de tach hai lop, va nut that nam o CACH BIEU DIEN DU LIEU")
        print("chu khong o mo hinh hay prompt. Day la mot ket luan am tinh nhung vung chac,")
        print("vi no khong phu thuoc vao mo hinh nao ca.")

    print("\nDoi chieu voi cac phep do truoc (cung 112 cua so):")
    print(f"  {'LLM qwen2.5:7b, prompt nguyen trang':<44} 0/12   2.0%")
    print(f"  {'LLM qwen2.5:7b, prompt A':<44} 2/12   3.0%")
    print(f"  {'LLM qwen2.5:7b, prompt B':<44} 2/12  11.0%")
    print(f"  {'LLM qwen2.5:14b, prompt A':<44} 0/11   2.0%")
    print(f"  {'Bo loc tinh toan, diem tot nhat':<44} "
          f"{best['detect']}/12  {best['rate']:>4.1%}")
    print(f"\n[+] Da luu chi tiet: {args.out}")
    print("[i] Hay gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
