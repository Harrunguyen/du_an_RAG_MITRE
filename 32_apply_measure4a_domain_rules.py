# -*- coding: utf-8 -*-
"""
32_apply_measure4a_domain_rules.py
--------------------------------------------------------------------
GD4 - Bien phap 4a: them "Kien thuc chuyen mon" tuong minh vao
Grounded Prompt de phan biet cac Technique hay bi nham lan nhat da
quan sat duoc qua thuc nghiem (T1071.001 vs T1090 vs T1205).

Nguyen nhan cu the da chan doan (qua cac lan chay demo/eval):
LLM thay log co ket noi lap lai tren cong 443 (dac trung CHINH XAC cua
T1071.001 - Web Protocols) nhung lai suy luan NGUOC, cho rang dieu do
"it kha nang" la T1071.001, roi nghieng sang T1090 (Proxy) du KHONG co
bang chung ve hanh vi relay/forward luu luong cua may khac.

Patch nay KHONG sua lai Quy tac so 5 da co (van giu nguyen), chi CHEN
THEM 1 doan "KIEN THUC CHUYEN MON" truoc phan "QUY TAC BAT BUOC", giai
thich ro rang: dac diem trung khop TRUC TIEP voi dinh nghia ky thuat
(vd cong 443 <-> T1071.001) phai duoc uu tien hon dac diem chi "nghe
co ve lien quan" (vd "traffic redirection" <-> T1090 khi khong co bang
chung relay that su).

Cach dung:
    python 32_apply_measure4a_domain_rules.py            # ap dung
    python 32_apply_measure4a_domain_rules.py --revert    # hoan tac

Idempotent.
--------------------------------------------------------------------
"""

import sys
from pathlib import Path

TARGET_FILE = "13_grounded_prompting.py"
MARKER = "# PATCH_MEASURE_4A_DOMAIN_RULES_APPLIED"

ANCHOR = '''HUONG DAN UNG PHO SU CO LIEN QUAN (NIST SP 800-61):
{format_nist_guidance(nist_results or [])}

QUY TAC BAT BUOC:'''

REPLACEMENT = '''HUONG DAN UNG PHO SU CO LIEN QUAN (NIST SP 800-61):
{format_nist_guidance(nist_results or [])}

KIEN THUC CHUYEN MON DE PHAN BIET CAC KY THUAT DE BI NHAM LAN
(dua tren cac ca nham lan thuc te da ghi nhan khi kiem thu he thong nay):

- T1071.001 (Application Layer Protocol: Web Protocols) vs T1090 (Proxy)
  vs T1205 (Traffic Signaling):
  * T1071.001 la DAC TRUNG cho viec ke tan cong dung GIAO THUC WEB CHUAN
    (HTTP/HTTPS, thuong tren cong 80/443) de nguy trang luu luong C2
    giua luu luong web thong thuong. DAU HIEU CHINH: ket noi LAP LAI,
    DEU DAN (regular/periodic) toi CUNG 1 dia chi ben ngoai, tren cong
    80/443, giao thuc HTTP/HTTPS. Day CHINH LA dinh nghia cua T1071.001,
    KHONG PHAI bang chung CHONG LAI no - TUYET DOI khong suy luan nguoc
    kieu "vi dung cong 443 nen it kha nang la T1071.001".
  * T1090 (Proxy) CHI phu hop khi co bang chung RO RANG host dang CHUYEN
    TIEP (relay/forward) luu luong CUA MAY KHAC qua no - vi du dong vai
    tro trung gian cho nhieu ket noi tu nhieu nguon khac nhau toi nhieu
    dich khac nhau. Neu log CHI cho thay 1 host tu no ket noi truc tiep
    ra 1 dia chi ben ngoai nhieu lan (khong co bang chung relay/forward),
    thi T1090 KHONG phu hop bang T1071.001.
  * T1205 (Traffic Signaling) yeu cau bang chung ve "magic packet" hoac
    chuoi tin hieu dac biet de mo cong/kich hoat dich vu an - KHONG PHAI
    chi don gian la ket noi lap lai toi 1 dia chi.

- NGUYEN TAC CHUNG khi so sanh cac Technique ung vien: neu 1 dac diem
  trong log (vd "dung cong 443", "non-standard port", "DNS tunneling")
  TRUNG KHOP TRUC TIEP voi mo ta cua 1 Technique cu the, hay UU TIEN
  Technique DO thay vi suy dien sang 1 Technique khac chi vi no "nghe co
  ve lien quan" ve mat chu de chung (vd ca 2 deu thuoc Tactic Command
  and Control). Dac diem trung khop TRUC TIEP voi dinh nghia LUON co
  trong so cao hon dac diem chi lien quan GIAN TIEP hoac suy dien.

QUY TAC BAT BUOC:'''


def revert(src: str) -> str:
    src = src.replace(REPLACEMENT, ANCHOR)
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
        p.write_text(revert(src), encoding="utf-8")
        print("[+] Da hoan tac Bien phap 4a (Kien thuc chuyen mon).")
        return

    if MARKER in src:
        print("[i] Bien phap 4a da duoc ap dung roi (tim thay marker). Khong lam gi them.")
        return

    if src.count(ANCHOR) != 1:
        print(f"[!] Khong tim thay CHINH XAC 1 lan doan anchor (tim thay {src.count(ANCHOR)} lan). "
              f"DUNG lai, KHONG ghi de file, de tranh sua sai vi tri. Hay bao loi nay lai.")
        sys.exit(1)

    new_src = src.replace(ANCHOR, REPLACEMENT, 1)
    new_src = MARKER + "\n" + new_src
    p.write_text(new_src, encoding="utf-8")

    print("[+] Da ap dung Bien phap 4a thanh cong:")
    print("    - Them doan 'KIEN THUC CHUYEN MON' phan biet T1071.001 / T1090 / T1205")
    print("      vao Grounded Prompt, dua tren loi suy luan nguoc da quan sat duoc.")
    print()
    print("[!] Buoc tiep theo: chay `python 13_grounded_prompting.py` de test nhanh")
    print("    vi du C2 Beaconing (port 443), roi chay lai")
    print("    `python 14_run_baseline_comparison.py` de danh gia day du tren 72 phien.")


if __name__ == "__main__":
    main()
