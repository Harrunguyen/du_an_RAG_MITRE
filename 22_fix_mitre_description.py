# -*- coding: utf-8 -*-
"""
22_fix_mitre_description.py  (v2 - khop voi chu ky thuc te 2 tham so)
--------------------------------------------------------------------
BIEN PHAP 2: Sua ham truncate_description(text, max_len) trong
01_prepare_mitre_kb.py

XAC NHAN qua lenh kiem tra: ham THUC TE trong file cua ban la

    def truncate_description(text: str, max_len: int) -> str:
        first_line = (text or "").split("\n")[0]
        if len(first_line) <= max_len:
            return first_line
        cut = first_line[:max_len]
        last_period = cut.rfind(". ")
        if last_period > max_len * 0.5:
            return cut[: last_period + 1]
        return cut.rsplit(" ", 1)[0] + "..."

LOI: ham LUON lay `first_line = text.split("\n")[0]` TRUOC, roi moi
cat theo max_len. Nghia la du max_len lon bao nhieu, neu mo ta MITRE
xuong dong som (rat pho bien trong du lieu STIX), ham chi bao gio
tra ve DUNG dong/cau dau tien - cac tu khoa phan biet quan trong
(HTTP, HTTPS, port 80/443, "blend in with existing traffic") nam o
cac dong/doan sau KHONG BAO GIO duoc dua vao Knowledge Base.

SUA (giu nguyen chu ky 2 tham so de KHONG lam hong cac noi goi ham
khac trong file): GOP TOAN BO cac dong thanh 1 chuoi lien tuc TRUOC,
roi moi cat theo max_len - giu nguyen logic cat-tai-dau-cau cua ban goc.

QUAN TRONG: patch nay SUA FILE 01_prepare_mitre_kb.py, nen phai
CHAY LAI ca 2 buoc sau de anh huong co hieu luc (re-index, ~10-15 phut):

    python 01_prepare_mitre_kb.py
    python 09_chunk_and_index_mitre.py

Cach chay:
    python 22_fix_mitre_description.py
    python 22_fix_mitre_description.py --revert
--------------------------------------------------------------------
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

TARGET = Path("01_prepare_mitre_kb.py")
BACKUP = Path("01_prepare_mitre_kb.py.bak")
MARKER = "# PATCH_IMPROVEMENT_2_APPLIED"

NEW_FUNC_BODY = '''def truncate_description(text: str, max_len: int) -> str:
    """GD4 - Bien phap 2: ban goc lay 'first_line = text.split(chr(10))[0]'
    TRUOC roi moi cat theo max_len, nen cac tu khoa phan biet quan trong
    (HTTP, HTTPS, port 80/443, "blend in with existing traffic") nam o
    cac dong/doan sau bi mat vinh vien du max_len lon bao nhieu.
    Fix: GOP TOAN BO cac dong thanh 1 chuoi lien tuc TRUOC, roi moi cat
    theo max_len - giu nguyen logic cat tai dau cau gan nhat cua ban goc."""
    normalized = " ".join((text or "").split())
    if len(normalized) <= max_len:
        return normalized
    cut = normalized[:max_len]
    last_period = cut.rfind(". ")
    if last_period > max_len * 0.5:
        return cut[: last_period + 1]
    return cut.rsplit(" ", 1)[0] + "..."
'''


def fail(msg: str) -> None:
    print(f"[!] {msg}")
    sys.exit(1)


def revert() -> None:
    if not BACKUP.exists():
        fail("Khong tim thay ban sao luu 01_prepare_mitre_kb.py.bak")
    shutil.copy(BACKUP, TARGET)
    print("[+] Da khoi phuc 01_prepare_mitre_kb.py tu ban sao luu.")
    print("[!] LUU Y: neu ban da chay 01 + 09 sau khi va, ban CAN chay lai")
    print("    ca 2 lenh do MOT LAN NUA sau khi revert de dong bo lai KB/index.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--revert", action="store_true")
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
        print("    Neu muon va lai: 'python 22_fix_mitre_description.py --revert' truoc.")
        return

    # Tim toan bo ham truncate_description(...) - tu 'def truncate_description'
    # den truoc dong 'def ' ke tiep KHONG THUT LE (top-level), hoac het file.
    pat_func = re.compile(
        r"def truncate_description\([^)]*\)[^:]*:\n(?:[ \t]+.*\n?|\n)*"
    )
    m = pat_func.search(src)

    if not m:
        fail(
            "KHONG tim thay ham 'def truncate_description(...)' trong file.\n"
            "    Hay chay lenh kiem tra da dung truoc do va gui lai ket qua."
        )

    old_func = m.group(0)
    print("[*] Ham truncate_description() HIEN TAI trong file cua ban:")
    print("-" * 62)
    print(old_func)
    print("-" * 62)

    if "def truncate_description(text: str, max_len: int)" not in old_func:
        print("[!] CANH BAO: chu ky ham khac voi ban da xac nhan qua lenh kiem tra.")
        print("    Van tien hanh thay the toan bo ham, nhung hay kiem tra ky ket qua.")

    shutil.copy(TARGET, BACKUP)
    print(f"\n[+] Da sao luu ban goc -> {BACKUP}")

    new_src = src[:m.start()] + NEW_FUNC_BODY + src[m.end():]
    new_src = f"{MARKER}\n" + new_src
    TARGET.write_text(new_src, encoding="utf-8")

    print("[+] Da thay the ham truncate_description(): gop toan bo mo ta")
    print("    thanh 1 chuoi lien tuc truoc khi cat theo max_len (giu nguyen")
    print("    chu ky va logic cat-tai-dau-cau cua ban goc)")

    print("\n" + "=" * 62)
    print("BAT BUOC: chay lai 2 lenh sau de re-index (khoang 10-15 phut):")
    print("=" * 62)
    print("    python 01_prepare_mitre_kb.py")
    print("    python 09_chunk_and_index_mitre.py")
    print("\nSau do chay lai de kiem tra:")
    print("    python 13_grounded_prompting.py")
    print("    python 17_measure_topk_retrieval_accuracy.py")
    print("Xem T1071.001 co nhay len hang cao hon (ly tuong: vao Top-3) khong.")


if __name__ == "__main__":
    main()
