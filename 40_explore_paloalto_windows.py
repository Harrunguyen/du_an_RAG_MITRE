# -*- coding: utf-8 -*-
"""
40_explore_paloalto_windows.py   (CHI DOC - khong ghi/sua file nao)
--------------------------------------------------------------------
Muc dich: truoc khi tao tap danh gia moi (phien benign CUNG LOAI log mang), can biet
du lieu that co gi. Script nay chi IN RA thong ke ve cac file normalized_logs_*.parquet:

  1) Cot, so dong, phan bo theo (source_type, scenario).
  2) Rieng pan:traffic: theo scenario / src_ip, top IP dich, khoang thoi gian.
  3) 3 dong mau cua moi scenario pan:traffic, in TUNG TRUONG kem chi so
     (de kiem tra vi tri cac truong: app, cong, giao thuc, byte...).
  4) Cua so truot 10 phut / buoc 5 phut (giong script 11) cho pan:traffic:
     so cua so, phan bo so su kien, bao nhieu cua so co >=80% ket noi toi CUNG 1 IP dich.
  5) IP dich cua 12 phien C2 (45.77.65.211 va cac IP trong Ground Truth) con xuat hien
     o scenario / may nao khac khong.

Cach chay (trong C:\\Du an\\project, noi co cac file normalized_logs_*.parquet):
    python 40_explore_paloalto_windows.py > step6_explore.txt
--------------------------------------------------------------------
"""

import collections
import glob

import pandas as pd

GT_FILE = "knowledge_base/ground_truth_final.csv"
LABELS = {3: "type", 4: "subtype", 7: "src_ip", 8: "dst_ip", 14: "application", 20: "log_action",
          22: "session_id", 23: "repeat_count", 24: "src_port", 25: "dst_port",
          26: "nat_src_port", 27: "nat_dst_port", 28: "flags", 29: "protocol", 30: "action",
          31: "bytes?", 32: "bytes_sent?", 33: "bytes_recv?", 34: "packets?", 36: "elapsed?"}


def main():
    files = glob.glob("normalized_logs_*.parquet")
    print(f"[*] Tim thay {len(files)} file: {files}")
    if not files:
        return
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    print(f"[+] Tong so dong: {len(df)}")
    print("Cot:", list(df.columns))
    print(df.dtypes.to_string())

    print("\n=== (1) Phan bo (source_type, scenario) ===")
    print(df.groupby(["source_type", "scenario"]).size().to_string())

    pan = df[df["source_type"] == "pan:traffic"].copy()
    print(f"\n=== (2) pan:traffic: {len(pan)} dong ===")
    if pan.empty:
        return
    print(pan.groupby("scenario").agg(dong=("raw_text", "size"), src_ip=("src_ip", "nunique"),
                                       tu=("timestamp", "min"), den=("timestamp", "max")).to_string())
    print("\nTheo (scenario, src_ip), 15 nhom lon nhat:")
    print(pan.groupby(["scenario", "src_ip"]).size().sort_values(ascending=False).head(15).to_string())

    def fields(t):
        return str(t).split(",")

    pan["_f"] = pan["raw_text"].map(fields)
    pan["dst"] = pan["_f"].map(lambda f: f[8] if len(f) > 8 else None)
    print("\nTop 10 IP dich toan pan:traffic:")
    print(pan["dst"].value_counts().head(10).to_string())

    print("\n=== (3) Dong mau (moi scenario 3 dong), in tung truong ===")
    for sc, g in pan.groupby("scenario"):
        print(f"\n--- scenario={sc} ---")
        for _, row in g.head(3).iterrows():
            f = row["_f"]
            print(f"  [{len(f)} truong]  " + " | ".join(
                f"{i}:{LABELS[i]}={f[i]}" for i in sorted(LABELS) if i < len(f)))

    print("\n=== (4) Cua so truot 10 phut / buoc 5 phut, chi pan:traffic ===")
    wd, sd = pd.Timedelta(minutes=10), pd.Timedelta(minutes=5)
    stats = []
    for (src, sc), g in pan.groupby(["src_ip", "scenario"]):
        g = g.sort_values("timestamp")
        t0, t1 = g["timestamp"].min(), g["timestamp"].max()
        if pd.isna(t0):
            continue
        ws = t0
        while ws <= t1:
            w = g[(g["timestamp"] >= ws) & (g["timestamp"] < ws + wd)]
            if len(w):
                c = w["dst"].value_counts()
                stats.append({"scenario": sc, "src_ip": src, "n": len(w),
                              "top_dst": c.index[0], "top_share": c.iloc[0] / len(w),
                              "n_dst": len(c)})
            ws += sd
    st = pd.DataFrame(stats)
    print(f"Tong so cua so: {len(st)}")
    if len(st):
        st["mot_dich"] = st["top_share"] >= 0.8
        print(st.groupby("scenario").agg(cua_so=("n", "size"), n_median=("n", "median"),
                                          n_max=("n", "max"), mot_dich_ge80=("mot_dich", "sum")).to_string())

    print("\n=== (5) IP dich cua cac phien C2 trong Ground Truth ===")
    try:
        gt = pd.read_csv(GT_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
        atk = gt[gt["technique_id"].str.strip().str.lower() != "none"]
        print(atk[["session_id", "scenario", "src_ip", "dst_ip", "start_time", "end_time",
                   "num_events"]].to_string())
        for ip in sorted(set(atk["dst_ip"])):
            m = pan[pan["dst"] == ip]
            print(f"\nIP dich {ip}: {len(m)} dong pan:traffic")
            if len(m):
                print(m.groupby(["scenario", "src_ip"]).size().to_string())
    except Exception as e:
        print("[!] Khong doc duoc Ground Truth:", e)

    print("\n[+] Xong (chi doc). Gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
