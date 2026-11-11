# -*- coding: utf-8 -*-
"""
38_inspect_attack_text.py
--------------------------------------------------------------------
GD5 - Buoc 4: CHI DOC, khong sua gi, khong goi LLM.

Ly do: ly giai (rationale) cua LLM o 12 phien tan cong noi den "cong khong
chuan" voi cac so cong ngau nhien (vd 26689, 52275, 20777), trong khi vi du
dung de chan doan truoc day la "Destination ports: 443". Can xem NGUYEN VAN
van ban cua 12 phien va doi chieu voi dong log PAN goc de biet:
  (1) "Destination ports" trong van ban thuc su la cong dich hay co the la cong NGUON
      (cong nguon cua ket noi ra ngoai thuong la so ngau nhien, moi ket noi mot so)?
  (2) 12 phien khac nhau the nao (co phai cung 1 khuon)?

Cach chay (trong C:\\Du an\\project):
    python 38_inspect_attack_text.py > step4_inspect.txt
Roi gui file step4_inspect.txt (hoac dan noi dung) vao chat.
--------------------------------------------------------------------
"""

import csv
import io
import os
import sys

import pandas as pd

GT_FILE = "knowledge_base/ground_truth_final.csv"
SCAN_DIRS = ["knowledge_base", "."]
EXTS = (".csv", ".log", ".txt", ".jsonl", ".json")
MAX_BYTES = 400 * 1024 * 1024
NEEDLE = "45.77.65.211"


def main():
    df = pd.read_csv(GT_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    print(f"[i] Cot cua {GT_FILE}: {list(df.columns)}\n")
    atk = df[df["technique_id"].str.strip().str.lower() != "none"].reset_index()

    print("=" * 70)
    print("(A) NGUYEN VAN log_excerpt CUA 12 PHIEN TAN CONG")
    print("=" * 70)
    for _, row in atk.iterrows():
        extra = {c: str(row[c])[:80] for c in df.columns if c not in ("log_excerpt",)}
        print(f"\n--- dong {row['index']} {extra}")
        print(row["log_excerpt"])

    print("\n" + "=" * 70)
    print("(B) DONG LOG PAN GOC CHUA 45.77.65.211 (tim trong cac file du lieu)")
    print("=" * 70)
    seen_files, shown = set(), 0
    for base in SCAN_DIRS:
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in (".git", "chroma_db", "__pycache__", "node_modules")]
            for fn in files:
                path = os.path.join(root, fn)
                if (not fn.lower().endswith(EXTS)) or path in seen_files:
                    continue
                seen_files.add(path)
                try:
                    if os.path.getsize(path) > MAX_BYTES:
                        continue
                    hits = 0
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            if NEEDLE in line and "TRAFFIC" in line:
                                if hits == 0:
                                    print(f"\n[file] {path}")
                                hits += 1
                                if hits > 3:
                                    break
                                print(f"\n  dong goc #{hits}: {line.strip()[:700]}")
                                try:
                                    fields = next(csv.reader(io.StringIO(line)))
                                except Exception:
                                    fields = line.strip().split(",")
                                print("  cac truong (chi so: gia tri) 0-34:")
                                for i, v in enumerate(fields[:35]):
                                    print(f"    {i:>2}: {v}")
                    if hits:
                        shown += 1
                        if shown >= 2:
                            raise StopIteration
                except StopIteration:
                    print("\n[i] Da du 2 file, dung quet.")
                    return
                except Exception:
                    continue
    if shown == 0:
        print("[!] Khong tim thay dong PAN goc trong cac thu muc quet (bo qua phan B).")


if __name__ == "__main__":
    sys.exit(main())
