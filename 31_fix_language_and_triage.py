# -*- coding: utf-8 -*-
"""
31_fix_language_and_triage.py
--------------------------------------------------------------------
GD4 - Bien phap 4 (thu nghiem nhanh, rieng cho cac vi du demo Mordor):

  (a) Chan loi LLM tra loi bang tieng Trung: them chi thi "chi duoc
      dung tieng Viet" vao ca build_triage_prompt() va
      build_grounded_prompt().

  (b) Giam False Negative cua Triage Gate voi cac mau log kieu
      LOLBins/mang bat thuong (vd Log4Shell SSRF toi dia chi
      metadata 169.254.169.254, hoac netsh mo firewall inbound cho
      1 chuong trinh nguoi dung voi remoteip=any): them 1 doan luu y
      rang TEN tien trinh hop phap khong dong nghia voi HANH DONG
      hop phap - can danh gia hanh dong cu the, khong chi dua vao
      "day co phai cong cu he thong Windows chuan khong".

QUAN TRONG: day la thay doi PROMPT cua Triage Gate, buoc quyet dinh
nhi phan quan trong nhat da duoc tinh chinh rieng de dua False
Positive tu 25/60 xuong 2/60 tren 72 phien Ground Truth (BOTS v2).
Vi vay SAU KHI ap dung patch nay, BAT BUOC phai chay lai it nhat 1
phan nho (hoac toan bo neu co thoi gian) cua 14_run_baseline_comparison.py
de xac nhan KHONG lam tang False Positive tro lai, truoc khi coi day
la ket qua cuoi cung dua vao bao cao.

Cach dung:
    python 31_fix_language_and_triage.py            # ap dung patch
    python 31_fix_language_and_triage.py --revert    # hoan tac

Idempotent: chay lai nhieu lan khong bi loi (tu kiem tra qua marker).
--------------------------------------------------------------------
"""

import sys
from pathlib import Path

TARGET_FILE = "13_grounded_prompting.py"
MARKER = "# PATCH_IMPROVEMENT_4_LANG_TRIAGE_APPLIED"

# ---------------------------------------------------------------------------
# Patch 1: build_triage_prompt - them luu y LOLBins/hanh dong bat thuong
#          + chi thi ngon ngu
# ---------------------------------------------------------------------------
TRIAGE_ANCHOR = '''dong thuong quy khong?

Chi tra ve JSON: {{"is_suspicious": true/false, "reasoning": "giai thich ngan gon"}}
"""'''

TRIAGE_REPLACEMENT = '''dong thuong quy khong?

LUU Y THEM (quan trong): TEN tien trinh hop phap KHONG dong nghia voi HANH DONG
hop phap. Cac cong cu he thong Windows chuan (vd netsh, powershell, certutil,
rundll32, mshta, wmic...) van thuong xuyen bi LOI DUNG (LOLBins) de thuc hien
hanh dong doc hai. Vi vay, DU TEN TIEN TRINH QUEN THUOC, van phai xem xet KY
HANH DONG CU THE dang dien ra, vi du: mo/them rule firewall INBOUND cho 1
chuong trinh nam trong thu muc nguoi dung (vd AppData) voi pham vi remoteip=any;
hoac 1 tien trinh (ke ca powershell.exe) ket noi toi dia chi 169.254.169.254
(dia chi metadata cua may ao tren cloud, thuong bi lam dung trong tan cong
SSRF/khai thac ung dung web). Nhung hanh dong nhu vay la BAT THUONG va can duoc
coi la dang ngo, BAT KE tien trinh thuc hien co phai cong cu he thong chuan
hay khong.

Chi duoc dung tieng Viet trong truong "reasoning" cua JSON tra ve, tuyet doi
khong duoc dung tieng Trung hoac bat ky ngon ngu nao khac.

Chi tra ve JSON: {{"is_suspicious": true/false, "reasoning": "giai thich ngan gon"}}
"""'''

# ---------------------------------------------------------------------------
# Patch 2: build_grounded_prompt - them chi thi ngon ngu (quy tac so 8)
# ---------------------------------------------------------------------------
GROUNDED_ANCHOR = '''{{"tactic": "...", "comparison_analysis": "...", "technique_id": "...", "confidence": "High/Medium/Low", "evidence": "...", "mitigation": "...", "rationale": "..."}}
"""'''

GROUNDED_REPLACEMENT = '''{{"tactic": "...", "comparison_analysis": "...", "technique_id": "...", "confidence": "High/Medium/Low", "evidence": "...", "mitigation": "...", "rationale": "..."}}
8. TRA LOI: Tat ca cac truong van ban (comparison_analysis, rationale, mitigation)
   BAT BUOC chi duoc viet bang tieng Viet. TUYET DOI KHONG duoc dung tieng Trung
   hoac bat ky ngon ngu nao khac, du mot phan.
"""'''


def revert(src: str) -> str:
    src = src.replace(TRIAGE_REPLACEMENT, TRIAGE_ANCHOR)
    src = src.replace(GROUNDED_REPLACEMENT, GROUNDED_ANCHOR)
    src = src.replace(MARKER + "\n", "")
    return src


def main() -> None:
    p = Path(TARGET_FILE)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {TARGET_FILE} - hay chay script nay trong thu muc C:\\Du an\\project")
        sys.exit(1)

    src = p.read_text(encoding="utf-8")

    if "--revert" in sys.argv:
        if MARKER not in src:
            print("[i] Chua ap dung patch nay, khong co gi de hoan tac.")
            return
        new_src = revert(src)
        p.write_text(new_src, encoding="utf-8")
        print("[+] Da hoan tac patch 4 (ngon ngu + Triage LOLBins).")
        return

    if MARKER in src:
        print("[i] Patch 4 da duoc ap dung roi (tim thay marker). Khong lam gi them.")
        return

    if src.count(TRIAGE_ANCHOR) != 1:
        print(f"[!] Khong tim thay CHINH XAC 1 lan doan anchor cua Triage prompt "
              f"(tim thay {src.count(TRIAGE_ANCHOR)} lan). DUNG lai, KHONG ghi de file, "
              f"de tranh sua sai vi tri. Hay bao loi nay lai.")
        sys.exit(1)

    if src.count(GROUNDED_ANCHOR) != 1:
        print(f"[!] Khong tim thay CHINH XAC 1 lan doan anchor cua Grounded prompt "
              f"(tim thay {src.count(GROUNDED_ANCHOR)} lan). DUNG lai, KHONG ghi de file, "
              f"de tranh sua sai vi tri. Hay bao loi nay lai.")
        sys.exit(1)

    new_src = src.replace(TRIAGE_ANCHOR, TRIAGE_REPLACEMENT, 1)
    new_src = new_src.replace(GROUNDED_ANCHOR, GROUNDED_REPLACEMENT, 1)
    new_src = MARKER + "\n" + new_src

    p.write_text(new_src, encoding="utf-8")
    print("[+] Da ap dung patch 4 thanh cong:")
    print("    - Them chi thi 'chi tra loi tieng Viet' vao Triage prompt + Grounded prompt.")
    print("    - Them luu y LOLBins/hanh dong bat thuong vao Triage prompt.")
    print()
    print("[!] QUAN TRONG: day la thay doi prompt cua Triage Gate (buoc quyet dinh")
    print("    nhi phan chinh). Hay chay lai it nhat mot phan cua")
    print("    14_run_baseline_comparison.py de xac nhan KHONG lam tang False Positive")
    print("    tren tap 72 phien Ground Truth truoc khi coi day la ket qua cuoi cung.")


if __name__ == "__main__":
    main()
