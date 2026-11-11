# PATCH_GD5_STEP10_SORT_CANDIDATES_APPLIED
# PATCH_IMPROVEMENT_4_LANG_TRIAGE_APPLIED
# PATCH_IMPROVEMENT_3_RERANK_APPLIED
# PATCH_FIX_TOPTECH_APPLIED
# PATCH_IMPROVEMENT_1_APPLIED
"""
GD3 - Buoc 3.3 + 3.4: Context Assembly (NIST) + Grounded Prompting + Triage Gate.
GD4 - Da tang TOP_TECHNIQUES tu 3 len 25: xac nhan qua chan doan (script 18)
rank thuc te cua Technique dung trung binh la ~21 trong pham vi Tactic da
loc - top-3 cu qua hep, cat mat Technique dung truoc khi toi tay LLM.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)
"""

import importlib.util
import json
import re

import chromadb
import ollama
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from flashrank import Ranker

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
LLM_MODEL = "qwen2.5:7b"
TOP_TECHNIQUES = 8   # GD4 Bien phap 3: giam tu 28 - reranker da lo viec vot dung
                     # ung vien len dau, LLM khong can nhin tap tho lon nua
RERANK_POOL_SIZE = 15   # GD4 Bien phap 3: pool rong hon truoc khi rerank (du bien
                        # so voi 10 ma script 17 da dung thanh cong)
DESC_SNIPPET_CHARS = 400   # so ky tu mo ta moi Technique dua cho LLM
LLM_NUM_CTX = 8192          # BAT BUOC: mac dinh Ollama chi 2048 -> cat mat prompt


_RANKER = None


def _get_ranker():
    """GD4 Bien phap 3: lazy-load Flashrank 1 lan duy nhat (tranh tai lai
    model moi lan goi analyze_log). Giong cach 17_measure_topk_retrieval_
    accuracy.py da lam va da chung minh hieu qua (Family Accuracy 0% -> 75%)."""
    global _RANKER
    if _RANKER is None:
        print("[*] Dang tai model Flashrank (lan dau co the mat vai phut de tai ve)...")
        _RANKER = Ranker()
    return _RANKER


def _load_hybrid_retrieval_module():
    spec = importlib.util.spec_from_file_location("hybrid_retrieval", "12_hybrid_retrieval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hr = _load_hybrid_retrieval_module()


def format_tactic_candidates(tactic_results: list[dict]) -> str:
    lines = []
    for r in tactic_results:
        m = r["metadata"]
        lines.append(f"- {m['tactic_id']} ({m['tactic_name']}), do tin cay retrieval={r['score']:.2f}")
    return "\n".join(lines) if lines else "(khong tim thay Tactic nao phu hop)"


def format_technique_candidates(technique_results: list[dict]) -> str:
    lines = []
    for r in technique_results:
        m = r["metadata"]
        _doc_lines = [l.strip() for l in r["document"].split("\n") if l.strip()]
        desc_snippet = " ".join(_doc_lines[1:])[:DESC_SNIPPET_CHARS] if len(_doc_lines) > 1 else ""
        lines.append(
            f"- {m['technique_id']} ({m['technique_name']}), "
            f"do tin cay retrieval={r['score']:.2f}\n  {desc_snippet}"
        )
    return "\n".join(lines) if lines else "(khong tim thay Technique nao phu hop)"


def format_ioc_matches(ioc_matches: list[dict]) -> str:
    if not ioc_matches:
        return "(khong phat hien IoC nao trong log)"
    lines = []
    for m in ioc_matches:
        tag = "DA XAC NHAN trong CSDL IoC" if m["match_type"] == "exact" else "KHONG co trong CSDL IoC (chi la ket qua tim gan dung)"
        lines.append(f"- IP {m['queried_ip']}: {tag}")
    return "\n".join(lines)


def format_nist_guidance(nist_results: list[dict]) -> str:
    if not nist_results:
        return "(khong co huong dan NIST lien quan)"
    return "\n".join(f"- {r['document'][:200]}" for r in nist_results)


def build_grounded_prompt(
    log_text: str, tactic_results: list[dict], technique_results: list[dict],
    ioc_matches: list[dict], nist_results: list[dict] | None = None,
) -> str:
    # PATCH_GD5_STEP10: sap xep ung vien theo diem truy xuat hybrid giam dan.
    # Ly do: do o Buoc 9 cho thay thu tu cua reranker dat dap an dung o hang 3-8
    # trong khi chinh no co diem hybrid cao nhat; LLM chon theo VI TRI nen sai.
    # Sau khi sap xep: dung chinh xac 0-1/12 -> 11-12/12.
    technique_results = sorted(
        technique_results, key=lambda r: r.get("score", 0), reverse=True
    )
    valid_technique_ids_str = ", ".join(
        r["metadata"]["technique_id"] for r in technique_results
    ) or "(khong co ung vien nao)"

    return f"""Ban la tro ly phan tich an ninh mang. Nhiem vu: doc doan log duoi day va XAC DINH ky thuat tan
cong MITRE ATT&CK phu hop nhat, CHI duoc chon trong so cac UNG VIEN da duoc truy xuat ben duoi.
KHONG duoc tu bia ra Technique ID nao khac ngoai danh sach ung vien.

DOAN LOG CAN PHAN TICH:
{log_text}

CAC TACTIC UNG VIEN (da truy xuat tu co so tri thuc MITRE ATT&CK):
{format_tactic_candidates(tactic_results)}

CAC TECHNIQUE UNG VIEN (da loc theo pham vi Tactic o tren):
{format_technique_candidates(technique_results)}

CAC IoC LIEN QUAN PHAT HIEN TRONG LOG:
{format_ioc_matches(ioc_matches)}

HUONG DAN UNG PHO SU CO LIEN QUAN (NIST SP 800-61):
{format_nist_guidance(nist_results or [])}

QUY TAC BAT BUOC:
1. CHI duoc chon technique_id nam trong danh sach "CAC TECHNIQUE UNG VIEN" o tren.
2. Neu KHONG co ung vien nao thuc su phu hop/du tin cay, tra ve technique_id = "Uncertain"
   va giai thich ly do trong "rationale". KHONG duoc doan mo.
3. "evidence" phai la 1 doan trich NGUYEN VAN (duoi 200 ky tu) TU CHINH "DOAN LOG CAN PHAN TICH" o tren.
4. QUAN TRONG - PHAN BIET RO 2 LOAI MA:
   - "tactic" la ten Tactic (vi du: "Command and Control"), KHONG PHAI ma dang TAxxxx.
   - "technique_id" BAT BUOC phai la 1 trong CHINH XAC cac gia tri sau: {valid_technique_ids_str},
     hoac chuoi "Uncertain". TUYET DOI KHONG duoc dien ma dang TAxxxx vao truong "technique_id".
5. QUAN TRONG NHAT - TRANH THIEN VI VI TRI: danh sach Technique ung vien o tren
   KHONG duoc xep theo do chinh xac - Technique DUNG NHAT co the nam BAT KY vi
   tri nao trong danh sach, ke ca cuoi danh sach. TUYET DOI KHONG duoc chi chon
   Technique dau tien vi no de thay nhat. Truoc khi chon, hay so sanh it nhat
   3-5 Technique co ve lien quan nhat, tim dac diem RIENG BIET cua tung cai
   (vd: co nhac toi "non-standard port" khong? co "dynamic DNS/domain generation"
   khong? co "proxy relay" khong? co "standard web protocol/HTTPS port 443"
   khong?) roi doi chieu voi bang chung CU THE trong log truoc khi quyet dinh.
6. Dien truong "comparison_analysis" TRUOC KHI dien "technique_id" - trinh bay
   ngan gon qua trinh so sanh 3-5 ung vien va ly do loai tru cac ung vien khac.
7. Chi tra ve DUY NHAT 1 doi tuong JSON hop le, khong them van ban nao khac,
   dung DUNG THU TU cac truong sau (comparison_analysis phai dung TRUOC
   technique_id):
{{"tactic": "...", "comparison_analysis": "...", "technique_id": "...", "confidence": "High/Medium/Low", "evidence": "...", "mitigation": "...", "rationale": "..."}}
8. TRA LOI: Tat ca cac truong van ban (comparison_analysis, rationale, mitigation)
   BAT BUOC chi duoc viet bang tieng Viet. TUYET DOI KHONG duoc dung tieng Trung
   hoac bat ky ngon ngu nao khac, du mot phan.
"""


def enforce_grounding(llm_output: dict, technique_results: list[dict]) -> dict:
    valid_ids = {r["metadata"]["technique_id"] for r in technique_results}
    valid_ids.add("Uncertain")

    chosen = llm_output.get("technique_id", "Uncertain")
    if chosen not in valid_ids:
        llm_output["_grounding_override"] = (
            f"LLM chon '{chosen}' nhung ID nay KHONG nam trong danh sach ung vien "
            f"da truy xuat. Da tu dong ghi de thanh 'Uncertain'."
        )
        llm_output["technique_id"] = "Uncertain"
        llm_output["confidence"] = "Low"

    return llm_output


def parse_llm_json(raw_response: str) -> dict:
    match = re.search(r"\{.*\}", raw_response, re.DOTALL)
    if not match:
        return {"error": "Khong tim thay JSON hop le trong output LLM", "raw": raw_response}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as e:
        return {"error": f"JSON khong hop le: {e}", "raw": raw_response}


def build_triage_prompt(log_text: str) -> str:
    return f"""Ban la chuyen gia phan tich an ninh mang giau kinh nghiem. Doc doan log
sau va danh gia: day co phai la hanh vi TAN CONG/DANG NGO hay chi la HOAT DONG
HANH CHINH/HE THONG BINH THUONG.

DOAN LOG:
{log_text}

LUU Y QUAN TRONG: nhieu log he thong mo ta cac hanh dong nhu "tao tien trinh",
"thao tac token", "truy cap dich vu" - day la NGON NGU KY THUAT BINH THUONG cua
he dieu hanh, KHONG tu dong dong nghia voi tan cong. Hay xem xet: tien trinh co
phai phan mem/dich vu da biet la hop phap khong (vd Splunk, Office, phan mem
diet virus, cong cu he thong Windows chuan)? Tai khoan thuc hien co phai tai
khoan may/dich vu (ket thuc bang $) hay SYSTEM/LOCAL SERVICE thuc hien hanh
dong thuong quy khong?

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
"""


def run_triage_check(log_text: str) -> bool:
    client = ollama.Client(host=OLLAMA_URL, timeout=90)
    response = client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": build_triage_prompt(log_text)}],
        format="json",
        options={"temperature": 0, "num_ctx": LLM_NUM_CTX},  # giam tinh ngau nhien - tang do on dinh/
                                       # kha nang tai lap, quan trong vi day la
                                       # buoc quyet dinh nhi phan anh huong lon
    )
    result = parse_llm_json(response["message"]["content"])
    return bool(result.get("is_suspicious", True))


def analyze_log(log_text: str, tactics_index, techniques_index, iocs_index, nist_index=None) -> dict:
    is_suspicious = run_triage_check(log_text)
    if not is_suspicious:
        return {
            "tactic": "None", "technique_id": "None", "confidence": "High",
            "evidence": "", "mitigation": "",
            "rationale": "Cong Triage danh gia day la hoat dong hanh chinh/he thong binh thuong, "
                         "khong tien hanh anh xa MITRE ATT&CK.",
            "_retrieved_tactics": [], "_retrieved_techniques": [],
        }

    retrieval = hr.hierarchical_retrieve(tactics_index, techniques_index, log_text,
                                          top_techniques=TOP_TECHNIQUES,
                                          reranker=_get_ranker(),
                                          rerank_pool_size=RERANK_POOL_SIZE)
    ioc_matches = hr.lookup_iocs_in_text(iocs_index, log_text)
    nist_results = hr.hybrid_search(nist_index, log_text, top_k=2) if nist_index else []

    prompt = build_grounded_prompt(
        log_text, retrieval["tactics"], retrieval["techniques"], ioc_matches, nist_results
    )

    client = ollama.Client(host=OLLAMA_URL, timeout=90)
    response = client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format="json",
        options={"temperature": 0, "num_ctx": LLM_NUM_CTX},
    )
    raw_content = response["message"]["content"]

    result = parse_llm_json(raw_content)
    if "error" not in result:
        result = enforce_grounding(result, retrieval["techniques"])

    result["_retrieved_tactics"] = [r["metadata"]["tactic_id"] for r in retrieval["tactics"]]
    result["_retrieved_techniques"] = [r["metadata"]["technique_id"] for r in retrieval["techniques"]]
    return result


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap cac collection...")
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))
    iocs_index = hr.CollectionIndex(client.get_collection("iocs", embedding_function=embedding_fn))
    nist_index = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=embedding_fn))

    demo_log = (
        "Network traffic summary: 217 outbound connections observed in this time window. "
        "Destination addresses: 45.77.65.211 (217 connections). Destination ports: 443 (217 times). "
        "Protocol(s): tcp. Action(s): allow. This pattern of repeated, regularly-spaced "
        "connections to the same external address is consistent with automated "
        "command-and-control (C2) beaconing behavior."
    )

    print(f"\n[*] Dang phan tich log:\n{demo_log}\n")
    result = analyze_log(demo_log, tactics_index, techniques_index, iocs_index, nist_index)

    print("=" * 70)
    print("KET QUA PHAN TICH (JSON co can cu):")
    print("=" * 70)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
