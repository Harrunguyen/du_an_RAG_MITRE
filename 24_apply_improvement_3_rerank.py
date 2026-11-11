# -*- coding: utf-8 -*-
"""
24_apply_improvement_3_rerank.py
--------------------------------------------------------------------
BIEN PHAP 3 (+4): Bat Flashrank reranker trong PIPELINE CHINH
(13_grounded_prompting.py), dua tren cach 17_measure_topk_retrieval_accuracy.py
da lam va CHUNG MINH hieu qua qua thuc nghiem (Family Accuracy: 0% -> 75%).

hierarchical_retrieve() trong 12_hybrid_retrieval.py DA SAN CO tham so
reranker/rerank_pool_size - 13_grounded_prompting.py trươc gio chi chua
truyen vao. Patch nay:

  1) Them 'from flashrank import Ranker' + ham _get_ranker() (lazy-load
     1 lan duy nhat, giong cach 17 lam - tranh tai lai model moi lan
     goi analyze_log()).
  2) Them RERANK_POOL_SIZE = 15 (du bien so voi 10 ma script 17 da
     dung thanh cong).
  3) Giam TOP_TECHNIQUES tu 28 xuong 8: vi gio reranker da lo viec
     "vot" dung ung vien len dau, LLM khong can nhin 28 ung vien tho
     nua (giam nhieu + giam position bias), nhung van du rong (8) de
     LLM thay ca cap T1071/T1071.001 ma chon dung ban cu the hon.
  4) Truyen reranker=..., rerank_pool_size=... vao loi goi
     hr.hierarchical_retrieve(...).

Cach chay (trong C:\\Du an\\project, SAU KHI da chay 20 + 21 + 22):
    python 24_apply_improvement_3_rerank.py
    python 24_apply_improvement_3_rerank.py --revert
--------------------------------------------------------------------
"""

import shutil
import sys
from pathlib import Path

TARGET = Path("13_grounded_prompting.py")
BACKUP = Path("13_grounded_prompting.py.bak3")
MARKER = "# PATCH_IMPROVEMENT_3_RERANK_APPLIED"

OLD_IMPORT_ANCHOR = "from chromadb.utils.embedding_functions import OllamaEmbeddingFunction"
NEW_IMPORT_BLOCK = (
    "from chromadb.utils.embedding_functions import OllamaEmbeddingFunction\n"
    "from flashrank import Ranker"
)

OLD_TOP_TECHNIQUES_LINE = "TOP_TECHNIQUES = 28"
NEW_CONSTANTS_BLOCK = (
    "TOP_TECHNIQUES = 8   # GD4 Bien phap 3: giam tu 28 - reranker da lo viec vot dung\n"
    "                     # ung vien len dau, LLM khong can nhin tap tho lon nua\n"
    "RERANK_POOL_SIZE = 15   # GD4 Bien phap 3: pool rong hon truoc khi rerank (du bien\n"
    "                        # so voi 10 ma script 17 da dung thanh cong)"
)

RANKER_HELPER_ANCHOR = "def _load_hybrid_retrieval_module():"
RANKER_HELPER_BLOCK = (
    "_RANKER = None\n\n\n"
    "def _get_ranker():\n"
    "    \"\"\"GD4 Bien phap 3: lazy-load Flashrank 1 lan duy nhat (tranh tai lai\n"
    "    model moi lan goi analyze_log). Giong cach 17_measure_topk_retrieval_\n"
    "    accuracy.py da lam va da chung minh hieu qua (Family Accuracy 0% -> 75%).\"\"\"\n"
    "    global _RANKER\n"
    "    if _RANKER is None:\n"
    "        print(\"[*] Dang tai model Flashrank (lan dau co the mat vai phut de tai ve)...\")\n"
    "        _RANKER = Ranker()\n"
    "    return _RANKER\n\n\n"
    + RANKER_HELPER_ANCHOR
)

OLD_CALL_BLOCK = (
    "    retrieval = hr.hierarchical_retrieve(tactics_index, techniques_index, log_text,\n"
    "                                          top_techniques=TOP_TECHNIQUES)"
)
NEW_CALL_BLOCK = (
    "    retrieval = hr.hierarchical_retrieve(tactics_index, techniques_index, log_text,\n"
    "                                          top_techniques=TOP_TECHNIQUES,\n"
    "                                          reranker=_get_ranker(),\n"
    "                                          rerank_pool_size=RERANK_POOL_SIZE)"
)


def fail(msg: str) -> None:
    print(f"[!] {msg}")
    sys.exit(1)


def revert() -> None:
    if not BACKUP.exists():
        fail("Khong tim thay 13_grounded_prompting.py.bak3 (chua tung chay patch nay).")
    shutil.copy(BACKUP, TARGET)
    print("[+] Da khoi phuc 13_grounded_prompting.py ve truoc Bien phap 3.")


def main() -> None:
    if "--revert" in sys.argv:
        revert()
        return

    if not TARGET.exists():
        fail(f"Khong tim thay {TARGET} trong thu muc hien tai.")

    src = TARGET.read_text(encoding="utf-8")

    if MARKER in src:
        print("[!] Da chay patch nay truoc do roi (tim thay marker).")
        print("    Neu muon chay lai: 'python 24_apply_improvement_3_rerank.py --revert' truoc.")
        return

    problems = []
    if src.count(OLD_IMPORT_ANCHOR) != 1:
        problems.append(f"Khong tim thay (hoac tim thay >1 lan) dong import: {OLD_IMPORT_ANCHOR!r}")
    if src.count(OLD_TOP_TECHNIQUES_LINE) != 1:
        problems.append(f"Khong tim thay (hoac tim thay >1 lan) dong: {OLD_TOP_TECHNIQUES_LINE!r}")
    if src.count(RANKER_HELPER_ANCHOR) != 1:
        problems.append(f"Khong tim thay (hoac tim thay >1 lan) dong: {RANKER_HELPER_ANCHOR!r}")
    if src.count(OLD_CALL_BLOCK) != 1:
        problems.append("Khong tim thay (hoac tim thay >1 lan) khoi goi hr.hierarchical_retrieve(...) "
                         "dung nhu du kien (co the file da bi sua tay o cho nay).")

    if problems:
        print("[!] KHONG THE VA AN TOAN - phat hien khac biet so voi noi dung da xac nhan:")
        for p in problems:
            print("    - " + p)
        print("\n    Chua co thay doi nao duoc ghi. Hay gui lai noi dung hien tai cua")
        print("    13_grounded_prompting.py de toi dieu chinh ban va.")
        sys.exit(1)

    shutil.copy(TARGET, BACKUP)
    print(f"[+] Da sao luu -> {BACKUP}")

    new_src = src
    new_src = new_src.replace(OLD_IMPORT_ANCHOR, NEW_IMPORT_BLOCK, 1)
    new_src = new_src.replace(OLD_TOP_TECHNIQUES_LINE, NEW_CONSTANTS_BLOCK, 1)
    new_src = new_src.replace(RANKER_HELPER_ANCHOR, RANKER_HELPER_BLOCK, 1)
    new_src = new_src.replace(OLD_CALL_BLOCK, NEW_CALL_BLOCK, 1)
    new_src = f"{MARKER}\n" + new_src

    TARGET.write_text(new_src, encoding="utf-8")

    print("[+] Da ap dung Bien phap 3:")
    print("    - Them import Ranker tu flashrank")
    print("    - TOP_TECHNIQUES: 28 -> 8 (final shortlist sau rerank)")
    print("    - Them RERANK_POOL_SIZE = 15 (pool tho truoc rerank)")
    print("    - Them ham _get_ranker() (lazy-load 1 lan)")
    print("    - hr.hierarchical_retrieve(...) gio duoc goi voi reranker + rerank_pool_size")

    print("\n[+] Buoc tiep theo:")
    print("      python 13_grounded_prompting.py")
    print("    (lan dau chay se in dong '[*] Dang tai model Flashrank...' - binh thuong)")
    print("    Kiem tra: technique_id cuoi cung co phai T1071 hoac T1071.001 khong.")
    print("    Neu on, chay danh gia toan bo 72 phien:")
    print("      python 14_run_baseline_comparison.py")


if __name__ == "__main__":
    main()
