"""
GD3 - Buoc 3.5: Chay 3 cau hinh Baseline so sanh tren toan bo Ground Truth
(72 phien) de co so lieu dinh luong that cho RQ1-RQ3.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

3 CAU HINH SO SANH:
    A. baseline_per_event : Dua log truc tiep vao LLM, KHONG RAG, KHONG
                             grounding - dai dien cach lam "ngay tho" nhat.
                             [SUA NHAN - GD5 Buoc 28] TEN GOI NAY SAI. Ham
                             run_baseline_per_event nhan cot log_excerpt, tuc
                             la BAN TOM TAT CUA SO da qua chunking - KHONG he
                             xu ly tung su kien rieng le. Vay cau hinh A chi
                             khac C o cho KHONG CO RAG, con dau vao thi giong
                             nhau. Phep so A voi C tra loi "co RAG hon khong
                             RAG bao nhieu", KHONG tra loi RQ1 (chunking so
                             voi per-event). RQ1 chua tung duoc do.
                             Giu nguyen ten ham va khoa JSON de khong lam hong
                             cac file ket qua da luu; chi sua phan nhan doc.
    B. baseline_flat_rag  : Co RAG nhung KHONG phan cap (vector/hybrid
                             search THANG vao toan bo 697 Technique, khong
                             loc theo Tactic truoc).
    C. full_pipeline      : Hierarchical Retrieval (loc Tactic truoc) +
                             Hybrid Search + IoC + NIST + Grounded Prompting
                             (day du nhu Buoc 3.1-3.4 da xay dung).

CANH BAO VE THOI GIAN: 72 phien x 3 cau hinh = 216 lan goi LLM. Neu may
chay cham, nen thu voi --limit 10 truoc de uoc luong thoi gian, roi moi
chay full 72 phien.

Cach chay:
    pip install chromadb ollama rank_bm25 pandas
    python 14_run_baseline_comparison.py --limit 10        (thu truoc)
    python 14_run_baseline_comparison.py                    (chay full 72 phien)
"""

import argparse
import importlib.util
import json
import time

import pandas as pd
import chromadb
import ollama
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
LLM_MODEL = "llama3.1"
GROUND_TRUTH_FILE = "knowledge_base/ground_truth_final.csv"


def _load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hr = _load_module("12_hybrid_retrieval.py", "hybrid_retrieval")
gp = _load_module("13_grounded_prompting.py", "grounded_prompting")


def run_baseline_per_event(log_text: str) -> dict:
    """Cau hinh A: khong RAG, khong grounding - LLM tu doan hoan toan.

    CANH BAO VE TEN HAM (GD5 Buoc 28): 'per_event' la ten SAI. log_text truyen
    vao day la cot log_excerpt cua Ground Truth, tuc ban tom tat cua so. Khong
    co vong lap nao tren tung su kien. Ten ham duoc giu nguyen vi khoa
    'baseline_per_event' da nam trong cac file ket qua JSON da luu."""
    prompt = f"""Ban la tro ly phan tich an ninh mang. Doc doan log sau va xac dinh
Tactic va Technique MITRE ATT&CK phu hop nhat (neu co).

LOG:
{log_text}

Neu khong chac chan, tra ve technique_id = "Uncertain".
Chi tra ve JSON: {{"tactic": "...", "technique_id": "...", "confidence": "High/Medium/Low", "rationale": "..."}}
"""
    client = ollama.Client(host=OLLAMA_URL, timeout=90)
    response = client.chat(model=LLM_MODEL, messages=[{"role": "user", "content": prompt}], format="json")
    return gp.parse_llm_json(response["message"]["content"])


def run_baseline_flat_rag(log_text: str, techniques_index) -> dict:
    """Cau hinh B: co RAG nhung KHONG phan cap - tim thang tren toan bo Technique."""
    technique_results = hr.hybrid_search(techniques_index, log_text, top_k=5)  # KHONG filter theo Tactic
    prompt = gp.build_grounded_prompt(log_text, [], technique_results, [], [])
    client = ollama.Client(host=OLLAMA_URL, timeout=90)
    response = client.chat(model=LLM_MODEL, messages=[{"role": "user", "content": prompt}], format="json")
    result = gp.parse_llm_json(response["message"]["content"])
    if "error" not in result:
        result = gp.enforce_grounding(result, technique_results)
    return result


def run_full_pipeline(log_text: str, tactics_index, techniques_index, iocs_index, nist_index) -> dict:
    """Cau hinh C: Hierarchical Retrieval + Hybrid + IoC + NIST + Grounded Prompting."""
    return gp.analyze_log(log_text, tactics_index, techniques_index, iocs_index, nist_index)


def normalize_prediction(technique_id) -> str:
    """Chuan hoa gia tri du doan de so sanh: None/Uncertain/rong deu coi la 'khong tan cong'."""
    if technique_id is None:
        return "None"
    val = str(technique_id).strip()
    if val.lower() in ("none", "uncertain", "nan", ""):
        return "None"
    return val


def technique_family(technique_id: str) -> str:
    """Lay ma Technique CHA (bo hau to Sub-technique), vd 'T1071.001' -> 'T1071'."""
    return technique_id.split(".")[0]


def evaluate_predictions(rows: list[dict]) -> dict:
    """
    Tinh 3 muc do danh gia:
    1) Binary detection: co phai tan cong hay khong (bat ke dung Technique cu the)
    2) Technique-level EXACT accuracy: dung tuyet doi ca Sub-technique
    3) Technique FAMILY accuracy: chi can dung Technique CHA (khoan dung hon,
       vi da xac nhan qua thuc nghiem: du doan "T1071" khi Ground Truth la
       "T1071.001" ve ban chat gan dung, khong nen tinh la sai hoan toan)
    """
    tp = fp = tn = fn = 0
    technique_correct = 0
    family_correct = 0
    technique_total = 0

    for row in rows:
        gt = normalize_prediction(row["ground_truth"])
        pred = normalize_prediction(row["predicted"])

        gt_is_attack = gt != "None"
        pred_is_attack = pred != "None"

        if gt_is_attack and pred_is_attack:
            tp += 1
        elif not gt_is_attack and pred_is_attack:
            fp += 1
        elif not gt_is_attack and not pred_is_attack:
            tn += 1
        elif gt_is_attack and not pred_is_attack:
            fn += 1

        if gt_is_attack:
            technique_total += 1
            if gt == pred:
                technique_correct += 1
            if pred_is_attack and technique_family(gt) == technique_family(pred):
                family_correct += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    technique_accuracy = technique_correct / technique_total if technique_total > 0 else 0.0
    family_accuracy = family_correct / technique_total if technique_total > 0 else 0.0

    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "detection_precision": round(precision, 3),
        "detection_recall": round(recall, 3),
        "detection_f1": round(f1, 3),
        "technique_accuracy_exact": round(technique_accuracy, 3),
        "technique_accuracy_family": round(family_accuracy, 3),
        "technique_correct": technique_correct,
        "family_correct": family_correct,
        "technique_total": technique_total,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None,
                         help="Chi chay thu N phien dau tien (de uoc luong thoi gian truoc khi chay full)")
    args = parser.parse_args()

    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap cac collection...")
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))
    iocs_index = hr.CollectionIndex(client.get_collection("iocs", embedding_function=embedding_fn))
    nist_index = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=embedding_fn))

    df = pd.read_csv(GROUND_TRUTH_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if args.limit:
        df = df.head(args.limit)
    print(f"[+] Se chay tren {len(df)} phien Ground Truth")

    results_a, results_b, results_c = [], [], []
    start_time = time.time()

    for idx, row in df.iterrows():
        log_text = row["log_excerpt"]
        ground_truth = row["technique_id"]
        print(f"\r[*] Dang xu ly phien {idx + 1}/{len(df)}...", end="", flush=True)

        try:
            pred_a = run_baseline_per_event(log_text)
            results_a.append({"ground_truth": ground_truth, "predicted": pred_a.get("technique_id", "error")})
        except Exception as e:
            results_a.append({"ground_truth": ground_truth, "predicted": f"error: {e}"})

        try:
            pred_b = run_baseline_flat_rag(log_text, techniques_index)
            results_b.append({"ground_truth": ground_truth, "predicted": pred_b.get("technique_id", "error")})
        except Exception as e:
            results_b.append({"ground_truth": ground_truth, "predicted": f"error: {e}"})

        try:
            pred_c = run_full_pipeline(log_text, tactics_index, techniques_index, iocs_index, nist_index)
            results_c.append({"ground_truth": ground_truth, "predicted": pred_c.get("technique_id", "error")})
        except Exception as e:
            results_c.append({"ground_truth": ground_truth, "predicted": f"error: {e}"})

    elapsed = time.time() - start_time
    print(f"\n\n[+] Hoan tat trong {elapsed/60:.1f} phut ({elapsed/len(df):.1f} giay/phien)")

    print("\n" + "=" * 70)
    print("KET QUA SO SANH 3 CAU HINH")
    print("=" * 70)
    for name, results in [
        ("A. Khong RAG (dau vao van la ban tom tat cua so, KHONG per-event)", results_a),
        ("B. Baseline flat-RAG (khong phan cap)", results_b),
        ("C. Full pipeline (Hierarchical + Hybrid + Grounded)", results_c),
    ]:
        metrics = evaluate_predictions(results)
        print(f"\n--- {name} ---")
        print(f"  Detection Precision: {metrics['detection_precision']}")
        print(f"  Detection Recall:    {metrics['detection_recall']}")
        print(f"  Detection F1:        {metrics['detection_f1']}")
        print(f"  Technique Accuracy - khop TUYET DOI: "
              f"{metrics['technique_accuracy_exact']} ({metrics['technique_correct']}/{metrics['technique_total']})")
        print(f"  Technique Accuracy - khop THEO GIA DINH (bo qua sub-technique): "
              f"{metrics['technique_accuracy_family']} ({metrics['family_correct']}/{metrics['technique_total']})")
        print(f"  Chi tiet: TP={metrics['tp']} FP={metrics['fp']} TN={metrics['tn']} FN={metrics['fn']}")

    output = {
        "baseline_per_event": results_a,
        "baseline_flat_rag": results_b,
        "full_pipeline": results_c,
    }
    with open("knowledge_base/baseline_comparison_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("\n[+] Da luu chi tiet vao: knowledge_base/baseline_comparison_results.json")


if __name__ == "__main__":
    main()
