"""
GD1 - Buoc 5: Gop file Ground Truth benign va C2 thanh 1 file hoan chinh.

Cach chay:
    python 08_merge_ground_truth.py
"""

import pandas as pd

BENIGN_FILE = "knowledge_base/ground_truth_benign_labeled.csv"
C2_FILE = "knowledge_base/ground_truth_c2_candidates.csv"
OUTPUT_FILE = "knowledge_base/ground_truth_final.csv"


def main():
    # keep_default_na=False, na_values=[]: QUAN TRONG - neu khong co, pandas
    # se tu dong bien chuoi "None" (da ghi co chu dich o Buoc 07) thanh gia
    # tri thieu (NaN), va khi ghi lai ra CSV se thanh O TRONG - MAT VINH VIEN
    # nhan benign da lam. Day chinh la loi da xay ra o lan chay truoc.
    benign = pd.read_csv(BENIGN_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    c2 = pd.read_csv(C2_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])

    combined = pd.concat([benign, c2], ignore_index=True)
    combined.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print(f"[+] Da gop: {len(benign)} benign + {len(c2)} C2 = {len(combined)} tong cong")
    print(f"[+] Da luu vao: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
