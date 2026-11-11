# -*- coding: utf-8 -*-
"""
45_apply_sort_candidates.py
--------------------------------------------------------------------
GD5 - Buoc 10: AP DUNG thay doi da DAT tieu chi nghiem thu o Buoc 9:
sap xep danh sach Technique ung vien theo DIEM TRUY XUAT HYBRID giam dan
truoc khi dua vao prompt.

Can cu (step9_selection.txt, 2 lan lap, 12 phien, da bo qua Triage):
    che do 'current' (thu tu reranker) : dung chinh xac 0/12 va 1/12
    che do 'sort'    (theo diem hybrid): dung chinh xac 12/12 va 11/12
Tieu chi nghiem thu dat ra TRUOC khi do: Exact cao hon o da so lan lap va
khong giam Family -> che do 'sort' DAT.

Thay doi cu the: them 1 dong vao dau ham build_grounded_prompt() de sap xep
technique_results theo r["score"] giam dan. Dong nay anh huong ca danh sach
ung vien hien thi LAN danh sach ID trong quy tac 4, nen hai cho luon khop nhau.

An toan:
  - Tao ban sao lưu 13_grounded_prompting.py.bak_step10 truoc khi sua.
  - Co tham so --revert de khoi phuc nguyen trang.
  - Khong dong vao reranker: reranker VAN duoc dung de CHON 8 ung vien tu pool,
    chi thu tu HIEN THI la doi.

Cach chay:
    python 45_apply_sort_candidates.py            (ap dung)
    python 45_apply_sort_candidates.py --revert   (khoi phuc)
--------------------------------------------------------------------
"""

import argparse
import shutil
import sys

TARGET = "13_grounded_prompting.py"
BACKUP = "13_grounded_prompting.py.bak_step10"
MARKER = "# PATCH_GD5_STEP10_SORT_CANDIDATES_APPLIED"

OLD = '''    valid_technique_ids_str = ", ".join(
        r["metadata"]["technique_id"] for r in technique_results
    ) or "(khong co ung vien nao)"'''

NEW = '''    # PATCH_GD5_STEP10: sap xep ung vien theo diem truy xuat hybrid giam dan.
    # Ly do: do o Buoc 9 cho thay thu tu cua reranker dat dap an dung o hang 3-8
    # trong khi chinh no co diem hybrid cao nhat; LLM chon theo VI TRI nen sai.
    # Sau khi sap xep: dung chinh xac 0-1/12 -> 11-12/12.
    technique_results = sorted(
        technique_results, key=lambda r: r.get("score", 0), reverse=True
    )
    valid_technique_ids_str = ", ".join(
        r["metadata"]["technique_id"] for r in technique_results
    ) or "(khong co ung vien nao)"'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()

    if args.revert:
        try:
            shutil.copy(BACKUP, TARGET)
        except FileNotFoundError:
            print(f"[!] Khong tim thay {BACKUP}. Chua tung ap dung thay doi nay?")
            sys.exit(1)
        print(f"[+] Da khoi phuc {TARGET} ve truoc Buoc 10 (thu tu reranker).")
        return

    src = open(TARGET, encoding="utf-8").read()
    if MARKER in src:
        print("[i] Thay doi da duoc ap dung tu truoc, khong lam gi them.")
        return
    if OLD not in src:
        print("[!] Khong tim thay doan ma can sua trong build_grounded_prompt().")
        print("    File co the da bi sua tay. Dung, chua ghi gi.")
        sys.exit(1)

    shutil.copy(TARGET, BACKUP)
    open(TARGET, "w", encoding="utf-8").write(MARKER + "\n" + src.replace(OLD, NEW, 1))
    print(f"[+] Da sao luu: {BACKUP}")
    print(f"[+] Da sua {TARGET}: ung vien se duoc sap xep theo diem hybrid giam dan.")
    print("[i] Kiem tra lai bang: python 43_dump_prompt_and_scores.py | more")
    print("    (danh sach ung vien phai co diem giam dan tu tren xuong)")


if __name__ == "__main__":
    main()
