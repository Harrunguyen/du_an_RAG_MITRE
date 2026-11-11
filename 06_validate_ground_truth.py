"""
GD1 - Buoc cuoi (tiep theo): Kiem tra Ground Truth sau khi gan nhan xong.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Chay SAU KHI da dien xong file ground_truth_to_label.csv (tu script 05),
va sau khi gop 2 ban gan nhan doc lap cho phan double_label_check=True
thanh 1 file duy nhat co them cot "technique_id_annotator2" (nhan cua
nguoi thu 2, chi co gia tri o cac dong double_label_check=True).

Cach chay:
    pip install pandas
    python 06_validate_ground_truth.py --labeled-file knowledge_base/ground_truth_labeled.csv
"""

import argparse
import json

import pandas as pd


def load_valid_technique_ids(kb_path: str) -> set:
    """Doc danh sach Technique ID hop le tu mitre_knowledge_base.json (Buoc 3, GD1)."""
    with open(kb_path, "r", encoding="utf-8") as f:
        kb = json.load(f)
    ids = {t["technique_id"] for t in kb["techniques"]}
    print(f"[*] Da nap {len(ids)} Technique ID hop le tu {kb_path}")
    return ids


def validate_technique_ids(df: pd.DataFrame, valid_ids: set, column: str = "technique_id") -> list[str]:
    """Kiem tra tung technique_id da dien co ton tai that trong MITRE ATT&CK khong."""
    errors = []
    for idx, row in df.iterrows():
        value = str(row[column]).strip()
        if not value or value.lower() == "nan":
            errors.append(f"Dong {idx} (session {row['session_id']}): CHUA DIEN {column}")
            continue
        if value.lower() == "none":
            continue  # "None" la gia tri HOP LE, nghia la benign - khong phai loi
        if value not in valid_ids:
            errors.append(
                f"Dong {idx} (session {row['session_id']}): '{value}' KHONG PHAI "
                f"Technique ID hop le (co the go nham, vd thieu so 0 hoac sai dinh dang)"
            )
    return errors


def compute_agreement(df: pd.DataFrame) -> None:
    """
    Tinh % dong thuan giua 2 nguoi gan nhan doc lap tren tap double_label_check.
    Dung Cohen's Kappa neu co scikit-learn, neu khong chi tinh % dong thuan don gian.
    """
    double_df = df[df["double_label_check"] == True].copy()
    if double_df.empty:
        print("[!] Khong co phien nao duoc danh dau double_label_check=True, bo qua buoc nay.")
        return
    if "technique_id_annotator2" not in double_df.columns:
        print("[!] Chua co cot 'technique_id_annotator2' - hay gop ban gan nhan cua "
              "nguoi thu 2 vao truoc khi chay buoc nay.")
        return

    total = len(double_df)
    exact_match = (double_df["technique_id"].str.strip() ==
                   double_df["technique_id_annotator2"].str.strip()).sum()
    agreement_pct = exact_match / total * 100

    print(f"\n[*] Do dong thuan tren {total} phien double-label:")
    print(f"    - Khop chinh xac Technique ID: {exact_match}/{total} ({agreement_pct:.1f}%)")

    try:
        from sklearn.metrics import cohen_kappa_score
        kappa = cohen_kappa_score(
            double_df["technique_id"].str.strip(),
            double_df["technique_id_annotator2"].str.strip(),
        )
        print(f"    - Cohen's Kappa: {kappa:.3f}")
        if kappa < 0.4:
            print("      [!] Kappa < 0.4: do dong thuan THAP - nen xem lai cac truong hop "
                  "khong khop, co the do huong dan gan nhan chua ro rang.")
        elif kappa < 0.6:
            print("      [i] Kappa 0.4-0.6: dong thuan trung binh - chap nhan duoc nhung "
                  "nen ghi chu trong bao cao.")
        else:
            print("      [+] Kappa >= 0.6: do dong thuan tot.")
    except ImportError:
        print("    (Cai them 'pip install scikit-learn' de tinh Cohen's Kappa chi tiet hon)")

    if agreement_pct < 70:
        print("\n[!] CANH BAO: do dong thuan duoi 70% - nen xem lai tung truong hop khong "
              "khop, thao luan lai giua 2 nguoi de thong nhat, truoc khi dung lam Ground Truth chinh thuc.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labeled-file", required=True,
                         help="File CSV da gan nhan xong (tu ground_truth_to_label.csv)")
    parser.add_argument("--kb-file", default="knowledge_base/mitre_knowledge_base.json",
                         help="File tri thuc MITRE de doi chieu Technique ID hop le")
    args = parser.parse_args()

    # keep_default_na=False: QUAN TRONG - neu khong co dong nay, pandas se
    # tu dong bien chuoi "None"/"NA"/"NULL" thanh gia tri thieu (NaN), lam
    # mat het nhan "None" (benign) da gan cho cac phien khong co tan cong.
    df = pd.read_csv(args.labeled_file, keep_default_na=False, na_values=[])
    print(f"[*] Da doc {len(df)} phien tu {args.labeled_file}")

    valid_ids = load_valid_technique_ids(args.kb_file)
    errors = validate_technique_ids(df, valid_ids)

    if errors:
        print(f"\n[!] Phat hien {len(errors)} van de can sua truoc khi hoan tat:")
        for e in errors[:30]:  # chi in toi da 30 dong dau, tranh tran man hinh
            print("   -", e)
        if len(errors) > 30:
            print(f"   ... va {len(errors) - 30} van de khac.")
    else:
        print("\n[+] Tat ca Technique ID da dien deu hop le.")

    compute_agreement(df)

    print(f"\n[+] Tong ket: {len(df)} phien, {len(errors)} loi Technique ID, "
          f"{'CO' if not errors else 'CHUA'} san sang dung lam Ground Truth chinh thuc.")


if __name__ == "__main__":
    main()
