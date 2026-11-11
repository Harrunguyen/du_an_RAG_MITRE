# -*- coding: utf-8 -*-
"""
33_apply_measure4b_self_critique.py
--------------------------------------------------------------------
GD4 - Bien phap 4b: them 1 luot LLM TU PHAN BIEN (self-critique) SAU
khi da co ket qua tu Grounded Prompting, thay vi nhoi them quy tac
tinh vao 1 prompt duy nhat (cach nay da thu o Bien phap 4a va gay
regression F1 0.923 -> 0.88 ma khong cai thien Technique Accuracy).

Co che: sau khi co technique_id ban dau (da qua enforce_grounding),
goi THEM 1 lan LLM rieng, dua lai CHINH danh sach mo ta Technique da
truy xuat (KHONG doi danh sach, KHONG them kien thuc tinh moi) va yeu
cau LLM tu kiem tra: bang chung co THUC SU khop dac diem RIENG cua
Technique da chon khong, hay 1 ung vien khac trong CHINH danh sach do
khop hon?

AN TOAN / CHONG BIA: chi cap nhat technique_id NEU va CHI NEU
final_technique_id ma buoc tu phan bien tra ve nam trong danh sach
candidate hop le ban dau (giong co che enforce_grounding). Neu buoc
tu phan bien loi/parse that bai, GIU NGUYEN ket qua ban dau - khong
lam hong pipeline.

Cach dung:
    python 33_apply_measure4b_self_critique.py            # ap dung
    python 33_apply_measure4b_self_critique.py --revert    # hoan tac

Idempotent.
--------------------------------------------------------------------
"""

import sys
from pathlib import Path

TARGET_FILE = "13_grounded_prompting.py"
MARKER = "# PATCH_MEASURE_4B_SELF_CRITIQUE_APPLIED"

# ---------------------------------------------------------------------------
# Patch 1: chen 2 ham moi (build_self_critique_prompt, run_self_critique)
# ngay sau ham run_triage_check, truoc ham analyze_log
# ---------------------------------------------------------------------------
FUNC_ANCHOR = '''    result = parse_llm_json(response["message"]["content"])
    return bool(result.get("is_suspicious", True))


def analyze_log(log_text: str, tactics_index, techniques_index, iocs_index, nist_index=None) -> dict:'''

FUNC_REPLACEMENT = '''    result = parse_llm_json(response["message"]["content"])
    return bool(result.get("is_suspicious", True))


def build_self_critique_prompt(
    log_text: str, technique_results: list[dict], chosen_technique_id: str,
    chosen_evidence: str, chosen_comparison_analysis: str,
) -> str:
    return f"""Ban vua phan tich doan log duoi day va chon technique_id = "{chosen_technique_id}",
voi ly do da dua ra: "{chosen_comparison_analysis}"

DOAN LOG GOC:
{log_text}

BANG CHUNG DA TRICH TRUOC DO: {chosen_evidence}

DAY LA TOAN BO MO TA CHI TIET CUA CAC TECHNIQUE UNG VIEN DA DUOC TRUY XUAT (bao gom ca
"{chosen_technique_id}" ban da chon va cac ung vien khac, KHONG co ung vien nao khac ngoai danh sach nay):
{format_technique_candidates(technique_results)}

NHIEM VU TU KIEM TRA LAI: Doc that ky mo ta CU THE, RIENG BIET cua "{chosen_technique_id}" o tren (khong
phai mo ta chung chung ve Tactic). Tu hoi: bang chung trong log co THUC SU khop voi DAC DIEM RIENG cua
CHINH ky thuat nay khong, hay chi "nghe co ve lien quan" vi cung Tactic? Neu co 1 ung vien KHAC trong
CHINH danh sach o tren co mo ta khop TRUC TIEP HON voi bang chung cu the trong log, hay doi sang ung vien
do. Neu khong co ung vien nao ro rang hon, GIU NGUYEN lua chon ban dau.

Chi tra ve DUY NHAT 1 JSON: {{"confirmed": true/false, "final_technique_id": "...", "critique_reasoning": "giai thich ngan gon bang tieng Viet vi sao giu nguyen hoac doi lua chon"}}
"""


def run_self_critique(
    log_text: str, technique_results: list[dict], chosen_technique_id: str,
    chosen_evidence: str, chosen_comparison_analysis: str,
) -> dict:
    client = ollama.Client(host=OLLAMA_URL, timeout=90)
    prompt = build_self_critique_prompt(
        log_text, technique_results, chosen_technique_id, chosen_evidence, chosen_comparison_analysis
    )
    response = client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format="json",
        options={"temperature": 0, "num_ctx": LLM_NUM_CTX},
    )
    return parse_llm_json(response["message"]["content"])


def analyze_log(log_text: str, tactics_index, techniques_index, iocs_index, nist_index=None) -> dict:'''

# ---------------------------------------------------------------------------
# Patch 2: goi buoc tu phan bien ngay sau enforce_grounding, TRUOC khi
# gan _retrieved_tactics/_retrieved_techniques va return
# ---------------------------------------------------------------------------
CALL_ANCHOR = '''    result = parse_llm_json(raw_content)
    if "error" not in result:
        result = enforce_grounding(result, retrieval["techniques"])

    result["_retrieved_tactics"] = [r["metadata"]["tactic_id"] for r in retrieval["tactics"]]'''

CALL_REPLACEMENT = '''    result = parse_llm_json(raw_content)
    if "error" not in result:
        result = enforce_grounding(result, retrieval["techniques"])

    # PATCH_MEASURE_4B: buoc tu phan bien (self-critique) - chi ap dung khi da co
    # 1 technique_id cu the (khong phai None/Uncertain/loi), va chi CAP NHAT ket qua
    # neu lua chon moi cung nam trong danh sach candidate hop le (chong bia).
    chosen_id = result.get("technique_id") if "error" not in result else None
    if chosen_id not in (None, "None", "Uncertain", ""):
        try:
            critique = run_self_critique(
                log_text, retrieval["techniques"], chosen_id,
                result.get("evidence", ""), result.get("comparison_analysis", ""),
            )
            if "error" not in critique:
                final_id = critique.get("final_technique_id")
                valid_ids = {r["metadata"]["technique_id"] for r in retrieval["techniques"]}
                reasoning = critique.get("critique_reasoning", "")
                if final_id in valid_ids and final_id != chosen_id:
                    result["technique_id"] = final_id
                    result["rationale"] = (
                        str(result.get("rationale", "")) +
                        f" [Sau tu phan bien: doi tu {chosen_id} sang {final_id} - {reasoning}]"
                    )
                elif final_id in valid_ids:
                    result["rationale"] = (
                        str(result.get("rationale", "")) +
                        f" [Da tu phan bien va xac nhan giu nguyen {chosen_id} - {reasoning}]"
                    )
        except Exception:
            pass  # loi o buoc tu phan bien -> giu nguyen ket qua ban dau, khong lam hong pipeline

    result["_retrieved_tactics"] = [r["metadata"]["tactic_id"] for r in retrieval["tactics"]]'''


def revert(src: str) -> str:
    src = src.replace(FUNC_REPLACEMENT, FUNC_ANCHOR)
    src = src.replace(CALL_REPLACEMENT, CALL_ANCHOR)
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
        print("[+] Da hoan tac Bien phap 4b (Self-critique).")
        return

    if MARKER in src:
        print("[i] Bien phap 4b da duoc ap dung roi (tim thay marker). Khong lam gi them.")
        return

    if src.count(FUNC_ANCHOR) != 1:
        print(f"[!] Khong tim thay CHINH XAC 1 lan doan anchor ham (tim thay {src.count(FUNC_ANCHOR)} lan). "
              f"DUNG lai, KHONG ghi de file. Co the file da bi thay doi so voi luc trich xuat (script 30). "
              f"Hay chay lai `python 30_extract_prompt_and_triage.py > prompt_and_triage_dump.txt` "
              f"va gui lai ket qua de toi kiem tra.")
        sys.exit(1)

    if src.count(CALL_ANCHOR) != 1:
        print(f"[!] Khong tim thay CHINH XAC 1 lan doan anchor loi goi enforce_grounding "
              f"(tim thay {src.count(CALL_ANCHOR)} lan). DUNG lai, KHONG ghi de file. "
              f"Hay chay lai script 30 va gui lai ket qua.")
        sys.exit(1)

    new_src = src.replace(FUNC_ANCHOR, FUNC_REPLACEMENT, 1)
    new_src = new_src.replace(CALL_ANCHOR, CALL_REPLACEMENT, 1)
    new_src = MARKER + "\n" + new_src
    p.write_text(new_src, encoding="utf-8")

    print("[+] Da ap dung Bien phap 4b thanh cong:")
    print("    - Them ham build_self_critique_prompt() + run_self_critique().")
    print("    - analyze_log() gio se goi THEM 1 lan LLM de tu kiem tra lai lua chon")
    print("      Technique, chi doi ket qua neu lua chon moi cung hop le.")
    print()
    print("[!] LUU Y: buoc nay THEM 1 lan goi LLM cho MOI phien co ket qua cu the,")
    print("    nen 14_run_baseline_comparison.py se CHAY LAU HON dang ke (co the ~1.5-2x).")
    print("[!] Buoc tiep theo: chay `python 13_grounded_prompting.py` de test nhanh,")
    print("    roi chay lai `python 14_run_baseline_comparison.py` de danh gia day du.")


if __name__ == "__main__":
    main()
