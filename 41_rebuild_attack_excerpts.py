# -*- coding: utf-8 -*-
"""
41_rebuild_attack_excerpts.py
--------------------------------------------------------------------
GD5 - Buoc 6: DUNG LAI van ban tom tat cho 12 phien tan cong TU DU LIEU THAT
(normalized_logs_c2_traffic.parquet), thay vi tom tat lai doan trich da bi cat.

LY DO (da xac nhan o Buoc 6 - doc du lieu that):
  (a) Moi phien co num_events = 121..637 su kien trong cua so 10 phut, nhung
      van ban tom tat hien tai ghi "8 outbound connections" -> cot log_excerpt
      trong Ground Truth chi giu 8 dong dau, roi script 16 tom tat 8 dong do.
      Con so 8 KHONG phan anh cua so that.
  (b) Ham tom tat cu lay nham cot 26 (NAT source port) lam cong dich.
  (c) Ham tom tat cu LUON noi them cau ket luan C2 vao moi ban tom tat
      (dong 107-108 file 11), bat ke noi dung -> ro ri nhan. Da chung minh o
      Buoc 5: bo cau do thi Recall tu 12/12 xuong 0/12.
  (d) Cau do noi "regularly-spaced" nhung ham KHONG he do khoang thoi gian.

Van ban v2 chi ghi NHUNG GI DO DUOC tu log that, KHONG co cau ket luan:
  so ket noi (session rieng biet), dia chi dich, cong dich (cot 25), ung dung
  (cot 14), giao thuc, action, so byte, va khoang thoi gian giua cac ket noi.

AN TOAN:
  - KHONG ghi de file nao dang co. Chi tao file moi.
  - KHONG doi nhan: cot technique_id/tactic/severity... giu nguyen 100%.
  - 60 phien benign giu nguyen y nguyen (van la nhat ky Windows).
  - Tu kiem tra: so su kien lay ra phai khop cot num_events cua Ground Truth;
    neu lech thi IN CANH BAO ro rang cho tung phien.

Dau ra:
  knowledge_base/ground_truth_v2_nohint.csv   (van ban giau thong tin, KHONG co cau ket luan)
  knowledge_base/ground_truth_v2_hint.csv     (giong tren + cau ket luan C2, de so sanh)

Cach chay (noi co cac file normalized_logs_*.parquet):
    python 41_rebuild_attack_excerpts.py > step6_rebuild.txt
--------------------------------------------------------------------
"""

import collections
import glob
import statistics
import sys

import pandas as pd

GT_FILE = "knowledge_base/ground_truth_final.csv"
OUT_NOHINT = "knowledge_base/ground_truth_v2_nohint.csv"
OUT_HINT = "knowledge_base/ground_truth_v2_hint.csv"
SENT = (" This pattern of repeated, regularly-spaced connections to the same external "
        "address is consistent with automated command-and-control (C2) beaconing behavior.")

F_SUBTYPE, F_DST, F_APP, F_SESS = 4, 8, 14, 22
F_DPORT, F_PROTO, F_ACTION = 25, 29, 30
F_BYTES, F_SENT, F_RECV = 31, 32, 33


def top(counter, n=3):
    return ", ".join(f"{k} ({v})" for k, v in counter.most_common(n))


def build_summary(rows: pd.DataFrame, verbose=False) -> str:
    """rows: cac dong log that trong 1 cua so, da sap xep theo thoi gian."""
    subtype, dst, app, dport, proto, action = (collections.Counter() for _ in range(6))
    sessions, byte_vals, bad_bytes = {}, [], 0

    for ts, raw in zip(rows["timestamp"], rows["raw_text"].astype(str)):
        f = raw.split(",")
        if len(f) <= F_ACTION:
            continue
        subtype[f[F_SUBTYPE]] += 1
        dst[f[F_DST]] += 1
        app[f[F_APP]] += 1
        dport[f[F_DPORT]] += 1
        proto[f[F_PROTO]] += 1
        action[f[F_ACTION]] += 1
        sid = f[F_SESS]
        # moi session lay thoi diem SOM NHAT lam thoi diem ket noi
        if sid not in sessions or ts < sessions[sid]:
            sessions[sid] = ts
        if len(f) > F_RECV:
            try:
                b, s, r = int(f[F_BYTES]), int(f[F_SENT]), int(f[F_RECV])
                if b == s + r:
                    byte_vals.append((b, s, r))
                else:
                    bad_bytes += 1
            except ValueError:
                bad_bytes += 1

    n_conn = len(sessions)
    times = sorted(sessions.values())
    gaps = [(times[i + 1] - times[i]).total_seconds() for i in range(len(times) - 1)]

    parts = [f"Network traffic summary: {n_conn} connections "
             f"({len(rows)} log events: " +
             ", ".join(f"{v} {k}" for k, v in subtype.most_common()) + ") "
             f"observed in this time window."]
    parts.append(f"Destination addresses (log events): {top(dst)}.")
    parts.append(f"Destination ports (log events): {top(dport)}.")
    parts.append(f"Applications (log events): {top(app)}.")
    parts.append(f"Protocol(s): {', '.join(proto)}. Action(s): {', '.join(action)}.")

    if byte_vals:
        b = sorted(v[0] for v in byte_vals)
        s_tot = sum(v[1] for v in byte_vals)
        r_tot = sum(v[2] for v in byte_vals)
        parts.append(f"Bytes per log event: median {int(statistics.median(b))}, "
                     f"min {b[0]}, max {b[-1]}; total sent {s_tot}, total received {r_tot}.")
    if len(gaps) >= 2:
        parts.append(f"Time between consecutive connections: median "
                     f"{statistics.median(gaps):.1f} s, mean {statistics.mean(gaps):.1f} s, "
                     f"standard deviation {statistics.pstdev(gaps):.1f} s, "
                     f"min {min(gaps):.1f} s, max {max(gaps):.1f} s.")
    text = " ".join(parts)

    if verbose:
        print(f"      subtype={dict(subtype)}  session rieng biet={n_conn}")
        print(f"      cong dich (cot {F_DPORT})={dict(dport)}  ung dung (cot {F_APP})={dict(app)}")
        print(f"      dong co bytes != sent+recv: {bad_bytes}/{len(rows)}")
    return text


def main():
    files = glob.glob("normalized_logs_*.parquet")
    if not files:
        print("[!] Khong tim thay normalized_logs_*.parquet. Chay script o dung thu muc.")
        sys.exit(1)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    pan = df[df["source_type"] == "pan:traffic"].copy()
    print(f"[+] {len(df)} dong log, trong do {len(pan)} dong pan:traffic")

    gt = pd.read_csv(GT_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    atk = [i for i in gt.index if gt.at[i, "technique_id"].strip().lower() != "none"]
    print(f"[+] {len(gt)} phien Ground Truth, {len(atk)} phien tan cong\n")

    new_text, warnings = {}, []
    for k, i in enumerate(atk):
        src = gt.at[i, "src_ip"]
        t0 = pd.to_datetime(gt.at[i, "start_time"], utc=True)
        t1 = pd.to_datetime(gt.at[i, "end_time"], utc=True)
        want = int(gt.at[i, "num_events"])
        rows = pan[(pan["src_ip"] == src) & (pan["timestamp"] >= t0) &
                   (pan["timestamp"] <= t1)].sort_values("timestamp")
        got = len(rows)
        flag = "OK" if got == want else "LECH"
        if got != want:
            warnings.append(f"dong {i}: num_events={want} nhung lay duoc {got}")
        print(f"[{k + 1:>2}/12] dong {i}  src={src}  {t0} -> {t1}  "
              f"num_events={want} lay duoc={got}  [{flag}]")
        if got == 0:
            new_text[i] = None
            continue
        new_text[i] = build_summary(rows, verbose=(k == 0))

    if any(v is None for v in new_text.values()):
        print("\n[!] Co phien khong lay duoc dong log nao. Dung, chua ghi file nao.")
        sys.exit(1)

    for path, with_sent in ((OUT_NOHINT, False), (OUT_HINT, True)):
        out = gt.copy()
        for i in atk:
            out.at[i, "log_excerpt"] = new_text[i] + (SENT if with_sent else "")
        out.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"\n[+] Da ghi {path}")

    print("\n" + "=" * 70)
    print("VAN BAN MOI CUA TUNG PHIEN TAN CONG (ban KHONG co cau ket luan)")
    print("=" * 70)
    for i in atk:
        print(f"\n--- dong {i} ({len(new_text[i])} ky tu) ---\n{new_text[i]}")

    old = gt.loc[atk, "log_excerpt"].str.len()
    new = pd.Series({i: len(new_text[i]) for i in atk})
    ben = gt.loc[[i for i in gt.index if i not in atk], "log_excerpt"].str.len()
    print("\n" + "=" * 70)
    print("DO DAI VAN BAN (ky tu)")
    print("=" * 70)
    print(f"  tan cong cu : {old.min()}-{old.max()}")
    print(f"  tan cong moi: {new.min()}-{new.max()}")
    print(f"  benign      : {ben.min()}-{ben.max()}  (giu nguyen, la nhat ky Windows)")

    print("\n" + "=" * 70)
    print("DIEU VAN CHUA DUOC SUA (phai ghi vao bao cao)")
    print("=" * 70)
    print("1. 60 phien benign van la nhat ky Windows, 12 phien tan cong la luu luong mang.")
    print("   Trong toan bo du lieu da chuan hoa KHONG co mot dong pan:traffic benign nao")
    print("   (tat ca 41816 dong deu di den 45.77.65.211). Vi vay chua the tao phien benign")
    print("   CUNG LOAI tu du lieu nay; chi so phat hien van bi nhieu boi loai log.")
    print("2. Do dai van ban hai lop van khac nhau ro ret (xem bang tren).")
    if warnings:
        print("3. Canh bao khi lay du lieu:")
        for w in warnings:
            print("   -", w)
    print("\n[+] Xong. Gui toan bo output nay vao chat truoc khi chay lai cau hinh C.")


if __name__ == "__main__":
    main()
