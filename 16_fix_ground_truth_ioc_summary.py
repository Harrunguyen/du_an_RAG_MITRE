"""
GD3 - Script vay loi dong bo: ap dung lai ham summarize_paloalto_window()
(da xay o script 11_sliding_window_log_chunks.py, GD2) cho cot log_excerpt
cua CAC PHIEN C2 trong ground_truth_final.csv - vi phat hien duoc rang
script 05 (tao Ground Truth o GD1) va script 11 (tao tri thuc RAG o GD2)
la 2 pipeline DOC LAP, chi co script 11 duoc vay loi "CSV tho kho hieu",
con ground_truth_final.csv van con giu nguyen CSV Palo Alto tho.

Cach chay:
    python 16_fix_ground_truth_ioc_summary.py
"""

import importlib.util
import re

import pandas as pd

GROUND_TRUTH_FILE = "knowledge_base/ground_truth_final.csv"
OUTPUT_FILE = "knowledge_base/ground_truth_final.csv"  # ghi de truc tiep


def _load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sw = _load_module("11_sliding_window_log_chunks.py", "sliding_window")


def is_raw_paloalto_csv(text: str) -> bool:
    """Nhan dien 1 log_excerpt co phai CSV Palo Alto tho hay khong (chua duoc tom tat)."""
    return "TRAFFIC," in text and "Network traffic summary" not in text


def fix_row(log_excerpt: str) -> str:
    """Neu la CSV tho, tach thanh tung dong va chay qua ham tom tat that."""
    if not is_raw_paloalto_csv(log_excerpt):
        return log_excerpt  # da la cau van tu nhien roi hoac khong phai pan:traffic, giu nguyen

    raw_lines = [line for line in log_excerpt.split("\n") if "TRAFFIC," in line]
    if not raw_lines:
        return log_excerpt
    return sw.summarize_paloalto_window(raw_lines)


def main():
    df = pd.read_csv(GROUND_TRUTH_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    print(f"[*] Da doc {len(df)} phien tu {GROUND_TRUTH_FILE}")

    n_fixed = 0
    for idx, row in df.iterrows():
        original = row["log_excerpt"]
        if is_raw_paloalto_csv(original):
            fixed = fix_row(original)
            df.at[idx, "log_excerpt"] = fixed
            n_fixed += 1
            print(f"    Dong {idx} (session={row['session_id'][:50]}...): da vay loi")
            print(f"      TRUOC: {original[:100]}...")
            print(f"      SAU:   {fixed[:150]}...")

    print(f"\n[+] Da vay loi (chuyen sang cau van tu nhien) cho {n_fixed} phien")

    if n_fixed == 0:
        print("[!] Khong tim thay phien nao can vay - co the du lieu da dung dinh dang, "
              "hoac ten cot/dinh dang khac voi du kien. Kiem tra lai thu cong.")

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"[+] Da luu lai vao: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
