# -*- coding: utf-8 -*-
"""
20_apply_improvement_1.py
--------------------------------------------------------------------
BIEN PHAP 1 (chi phi thap, KHONG can index lai ChromaDB)

Script nay va (patch) truc tiep file 13_grounded_prompting.py de sua
3 nguyen nhan lam Technique Accuracy = 0/12:

  (1) num_ctx mac dinh cua Ollama = 2048 token.
      Prompt hien tai (25 ung vien + log + huong dan) VUOT QUA gioi han
      nay => Ollama AM THAM cat bo phan DAU prompt. T1071.001 dung hang
      ~21/25 nen rat de bi cat mat hoan toan.
      => Dat num_ctx = 8192 tuong minh.

  (2) Moi Technique chi duoc mo ta 150 ky tu => khong du de phan biet
      T1071.001 voi T1205 / T1090 / T1568.
      => Nang len 400 ky tu va gop nhieu dong mo ta.

  (3) 25 ung vien la qua nhieu, gay position bias va loang ngu canh.
      => Giam con 12 (T1071.001 van nam trong top-12 theo ket qua
         script 18: hang #21/64 trong Tactic loc, nen ta KHONG giam
         duoi muc do van giu duoc no -> xem canh bao ben duoi).

Cach chay:
    python 20_apply_improvement_1.py
    python 20_apply_improvement_1.py --revert     (khoi phuc ban goc)

Script tu dong tao ban sao luu: 13_grounded_prompting.py.bak
--------------------------------------------------------------------
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

TARGET = Path("13_grounded_prompting.py")
BACKUP = Path("13_grounded_prompting.py.bak")
MARKER = "# PATCH_IMPROVEMENT_1_APPLIED"

# Gia tri moi
NEW_TOP_TECHNIQUES = 12
NEW_DESC_CHARS = 400
NEW_NUM_CTX = 8192


def fail(msg: str) -> None:
    print(f"[!] {msg}")
    sys.exit(1)


def revert() -> None:
    if not BACKUP.exists():
        fail("Khong tim thay ban sao luu 13_grounded_prompting.py.bak")
    shutil.copy(BACKUP, TARGET)
    print("[+] Da khoi phuc 13_grounded_prompting.py tu ban sao luu.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--revert", action="store_true", help="Khoi phuc ban goc")
    args = parser.parse_args()

    if args.revert:
        revert()
        return

    if not TARGET.exists():
        fail(f"Khong tim thay {TARGET} trong thu muc hien tai. "
             f"Hay chay script nay trong C:\\Du an\\project")

    src = TARGET.read_text(encoding="utf-8")

    if MARKER in src:
        print("[!] File da duoc va truoc do roi (tim thay marker).")
        print("    Neu muon va lai: chay 'python 20_apply_improvement_1.py --revert' truoc.")
        return

    # Sao luu truoc khi sua
    shutil.copy(TARGET, BACKUP)
    print(f"[+] Da sao luu ban goc -> {BACKUP}")

    changes = []

    # ---------------------------------------------------------------
    # PATCH A: TOP_TECHNIQUES
    # ---------------------------------------------------------------
    new_src, n = re.subn(
        r"^TOP_TECHNIQUES\s*=\s*\d+",
        f"TOP_TECHNIQUES = {NEW_TOP_TECHNIQUES}",
        src,
        count=1,
        flags=re.MULTILINE,
    )
    if n:
        src = new_src
        changes.append(f"A. TOP_TECHNIQUES -> {NEW_TOP_TECHNIQUES}")
    else:
        changes.append("A. [BO QUA] khong tim thay dong 'TOP_TECHNIQUES = ...'")

    # ---------------------------------------------------------------
    # PATCH B: them hai hang so moi ngay sau TOP_TECHNIQUES
    # ---------------------------------------------------------------
    if "DESC_SNIPPET_CHARS" not in src:
        anchor = re.search(r"^TOP_TECHNIQUES\s*=\s*\d+.*$", src, flags=re.MULTILINE)
        if anchor:
            insert = (
                f"{anchor.group(0)}\n"
                f"DESC_SNIPPET_CHARS = {NEW_DESC_CHARS}   # so ky tu mo ta moi Technique dua cho LLM\n"
                f"LLM_NUM_CTX = {NEW_NUM_CTX}          # BAT BUOC: mac dinh Ollama chi 2048 -> cat mat prompt"
            )
            src = src[:anchor.start()] + insert + src[anchor.end():]
            changes.append(f"B. Them DESC_SNIPPET_CHARS={NEW_DESC_CHARS}, LLM_NUM_CTX={NEW_NUM_CTX}")
        else:
            changes.append("B. [BO QUA] khong chen duoc hang so moi (thieu neo TOP_TECHNIQUES)")
    else:
        changes.append("B. [BO QUA] DESC_SNIPPET_CHARS da ton tai")

    # ---------------------------------------------------------------
    # PATCH C: mo rong doan mo ta Technique trong format_technique_candidates()
    # ---------------------------------------------------------------
    pat_desc = re.compile(
        r'desc_snippet\s*=\s*r\["document"\]\.split\("\\n"\)\[1\]\[:\d+\]'
        r'(\s*if\s*"\\n"\s*in\s*r\["document"\]\s*else\s*"")?'
    )
    if pat_desc.search(src):
        replacement = (
            '_doc_lines = [l.strip() for l in r["document"].split("\\n") if l.strip()]\n'
            '        desc_snippet = " ".join(_doc_lines[1:])[:DESC_SNIPPET_CHARS] '
            'if len(_doc_lines) > 1 else ""'
        )
        # Dung lambda de re.sub KHONG dien giai cac ky tu escape trong chuoi thay the
        src = pat_desc.sub(lambda _m: replacement, src, count=1)
        changes.append(f"C. Mo ta Technique: 150 -> {NEW_DESC_CHARS} ky tu (gop nhieu dong)")
    else:
        changes.append("C. [BO QUA] khong tim thay dong 'desc_snippet = ...' quen thuoc")

    # ---------------------------------------------------------------
    # PATCH D: gan num_ctx cho MOI loi goi Ollama  (quan trong nhat)
    # ---------------------------------------------------------------
    pat_opt = re.compile(r'options\s*=\s*\{\s*"temperature"\s*:\s*0\s*\}')
    n_opt = len(pat_opt.findall(src))
    if n_opt:
        src = pat_opt.sub('options={"temperature": 0, "num_ctx": LLM_NUM_CTX}', src)
        changes.append(f"D. Them num_ctx={NEW_NUM_CTX} vao {n_opt} loi goi Ollama")
    else:
        if "num_ctx" in src:
            changes.append("D. [BO QUA] num_ctx da co san")
        else:
            changes.append("D. [CANH BAO] khong tim thay options={'temperature': 0} - "
                           "hay them num_ctx thu cong!")

    # ---------------------------------------------------------------
    # Dong dau marker
    # ---------------------------------------------------------------
    src = f"{MARKER}\n" + src
    TARGET.write_text(src, encoding="utf-8")

    print("\n" + "=" * 62)
    print("KET QUA VA FILE 13_grounded_prompting.py")
    print("=" * 62)
    for c in changes:
        print("   " + c)

    # ---------------------------------------------------------------
    # Uoc luong kich thuoc prompt truoc / sau
    # ---------------------------------------------------------------
    def est_tokens(n_cand: int, chars: int) -> int:
        # moi ung vien: ~60 ky tu phan ID/ten/score + phan mo ta
        cand_chars = n_cand * (60 + chars)
        overhead_chars = 4000          # huong dan + tactic + log text + JSON schema
        return int((cand_chars + overhead_chars) / 3.5)   # ~3.5 ky tu / token

    before = est_tokens(25, 150)
    after = est_tokens(NEW_TOP_TECHNIQUES, NEW_DESC_CHARS)

    print("\n" + "=" * 62)
    print("UOC LUONG KICH THUOC PROMPT (token)")
    print("=" * 62)
    print(f"   TRUOC khi va : ~{before:,} token  | num_ctx mac dinh = 2,048  "
          f"=> {'VUOT NGUONG, BI CAT' if before > 2048 else 'OK'}")
    print(f"   SAU khi va   : ~{after:,} token  | num_ctx moi      = {NEW_NUM_CTX:,}  "
          f"=> {'VUOT NGUONG' if after > NEW_NUM_CTX else 'OK'}")

    print("\n[+] Xong. Buoc tiep theo:")
    print("    1) Kiem tra da va dung file:")
    print("         findstr \"PATCH_IMPROVEMENT_1_APPLIED\" 13_grounded_prompting.py")
    print("         findstr \"num_ctx\" 13_grounded_prompting.py")
    print("    2) Chay thu tren 1 phien C2:")
    print("         python 13_grounded_prompting.py")
    print("    3) Neu technique_id chuyen tu T1205 sang T1071/T1071.001 -> chay lai:")
    print("         python 14_run_baseline_comparison.py")


if __name__ == "__main__":
    main()
