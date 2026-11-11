# -*- coding: utf-8 -*-
"""
39_build_portfix_datasets.py
--------------------------------------------------------------------
GD5 - Buoc 5: SUA LOI CHUYEN DOI DU LIEU o 12 phien C2 va tao CAC BIEN THE
DE DO LAI. KHONG ghi de ground_truth_final.csv, KHONG doi nhan nao.

Loi da xac nhan o Buoc 4: trong van ban tom tat, "Destination ports" lay
NHAM cot NAT source port (chi so truong 26 sau khi tach dau phay) thay vi
cong dich (chi so 25). Cong dich that cua moi ket noi la 443 (ung dung ssl).

Cach lam an toan:
  1) Dung lai ham tom tat voi chi so cot 26 va KIEM TRA no tai tao DUNG TUNG KY TU
     van ban hien co cua 12 phien (neu khong khop thi dung, khong ghi gi).
  2) Doi chi so cot sang 25 -> van ban da sua.
  3) Ghi 3 file moi vao knowledge_base/ (60 phien benign giu nguyen):
       ground_truth_portfix.csv         : da sua cong, GIU cau ket luan C2
       ground_truth_portfix_nohint.csv  : da sua cong, BO cau ket luan C2
       ground_truth_bugkept_nohint.csv  : GIU loi cong, BO cau ket luan C2
     (file goc = loi cong + cau ket luan C2 = bien the thu 4 de so sanh 2x2)

Dong thoi in ra nhung gi KHONG duoc sua (de bao cao trung thuc):
  - 60 phien benign la nhat ky Windows (WinEventLog), 12 phien tan cong la
    tom tat luu luong mang -> hai lop khac nguon log (xem ket qua kiem tra).

Cach chay (trong C:\\Du an\\project):
    python 39_build_portfix_datasets.py
--------------------------------------------------------------------
"""

import collections
import sys

import pandas as pd

CUR = "knowledge_base/ground_truth_final.csv"
BAK = "knowledge_base/ground_truth_final_BACKUP.csv"
OUTS = {
    "portfix": "knowledge_base/ground_truth_portfix.csv",
    "portfix_nohint": "knowledge_base/ground_truth_portfix_nohint.csv",
    "bugkept_nohint": "knowledge_base/ground_truth_bugkept_nohint.csv",
}
SENT = (" This pattern of repeated, regularly-spaced connections to the same external "
        "address is consistent with automated command-and-control (C2) beaconing behavior.")
BUG_IDX, FIX_IDX = 26, 25


def summarize(raw: str, port_idx: int, with_sentence: bool) -> str:
    lines = [l for l in raw.split("\n") if "TRAFFIC," in l]
    dst, ports, proto, act = (collections.Counter() for _ in range(4))
    for l in lines:
        fl = l.split(",")
        if len(fl) > 8:
            dst[fl[8]] += 1
        if len(fl) > port_idx:
            ports[fl[port_idx]] += 1
        if len(fl) > 30:
            proto[fl[29]] += 1
            act[fl[30]] += 1
    d = ", ".join(f"{k} ({v} connections)" for k, v in dst.most_common(3))
    p = ", ".join(f"{k} ({v} times)" for k, v in ports.most_common(3))
    text = (f"Network traffic summary: {len(lines)} outbound connections observed in this "
            f"time window. Destination addresses: {d}. Destination ports: {p}. "
            f"Protocol(s): {', '.join(proto)}. Action(s): {', '.join(act)}.")
    return text + (SENT if with_sentence else "")


def main():
    cur = pd.read_csv(CUR, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    bak = pd.read_csv(BAK, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if len(cur) != len(bak) or not (cur["session_id"] == bak["session_id"]).all():
        print("[!] File hien tai va BACKUP khong cung danh sach phien. Dung, chua ghi gi.")
        sys.exit(1)

    atk_idx = [i for i in cur.index if cur.at[i, "technique_id"].strip().lower() != "none"]
    print(f"[i] {len(atk_idx)} phien tan cong, {len(cur) - len(atk_idx)} phien benign")

    # (1) kiem tra tai tao dung van ban hien co
    for i in atk_idx:
        mine = summarize(bak.at[i, "log_excerpt"], BUG_IDX, True)
        if mine != cur.at[i, "log_excerpt"]:
            print(f"[!] Dong {i}: ham tai tao KHONG khop van ban hien co. Dung, chua ghi gi.")
            print("    tai tao :", mine[:300])
            print("    hien co :", cur.at[i, "log_excerpt"][:300])
            sys.exit(1)
    print(f"[+] Kiem tra: ham tai tao khop DUNG {len(atk_idx)}/{len(atk_idx)} van ban hien co "
          f"(voi chi so cot {BUG_IDX} = NAT source port).")

    # (2)+(3) tao cac bien the
    variants = {
        "portfix": (FIX_IDX, True),
        "portfix_nohint": (FIX_IDX, False),
        "bugkept_nohint": (BUG_IDX, False),
    }
    for name, (pidx, sent) in variants.items():
        df = cur.copy()
        for i in atk_idx:
            df.at[i, "log_excerpt"] = summarize(bak.at[i, "log_excerpt"], pidx, sent)
        df.to_csv(OUTS[name], index=False, encoding="utf-8-sig")
        print(f"[+] Da ghi {OUTS[name]}")

    print("\nVi du phien tan cong dau tien (dong %d):" % atk_idx[0])
    for name in variants:
        df = pd.read_csv(OUTS[name], encoding="utf-8-sig", keep_default_na=False, na_values=[])
        print(f"\n  [{name}]\n  {df.at[atk_idx[0], 'log_excerpt']}")

    # (4) ghi chu trung thuc
    benign = cur[cur["technique_id"].str.strip().str.lower() == "none"]
    kinds = collections.Counter(
        "WinEventLog" if "LogName=" in t else ("traffic_summary" if t.startswith("Network traffic summary") else "khac")
        for t in benign["log_excerpt"])
    print("\n" + "=" * 70)
    print("DIEU CHUA DUOC SUA (can ghi vao bao cao)")
    print("=" * 70)
    print(f"Nguon log cua 60 phien benign: {dict(kinds)}")
    print("12 phien tan cong deu la tom tat luu luong mang (network traffic summary).")
    print("=> Hai lop khac NGUON LOG: phan biet 'tan cong' voi 'benign' tren tap nay co the")
    print("   dat duoc chi nho dang log, khong can hieu hanh vi. Chi sua cong chua giai quyet")
    print("   van de nay; can them phien benign CUNG LOAI (luu luong mang that) de danh gia.")
    print("\n[+] Buoc tiep theo: chay lai C tren 3 bien the (xem huong dan trong chat).")


if __name__ == "__main__":
    main()
