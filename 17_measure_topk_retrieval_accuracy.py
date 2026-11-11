"""
GD3 - Buoc 3.6 (mo rong, RQ4): So sanh Top-K Retrieval Accuracy CO va
KHONG CO Reranking (Flashrank), tren cung 12 phien tan cong that.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Cach chay:
    pip install chromadb ollama rank_bm25 flashrank pandas
    python 17_measure_topk_retrieval_accuracy.py
"""

import importlib.util
import json

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from flashrank import Ranker

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
GROUND_TRUTH_FILE = "knowledge_base/ground_truth_final.csv"


def _load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hr = _load_module("12_hybrid_retrieval.py", "hybrid_retrieval")


def technique_family(technique_id: str) -> str:
    return technique_id.split(".")[0]


def evaluate_retrieval(attack_rows, tactics_index, techniques_index, reranker=None, label=""):
    tactic_top2_hits = 0
    technique_top3_exact_hits = 0
    technique_top3_family_hits = 0
    details = []

    print(f"\n{'='*70}\n{label}\n{'='*70}")
    for idx, row in attack_rows.iterrows():
        log_text = row["log_excerpt"]
        gt_technique = row["technique_id"].strip()
        gt_family = technique_family(gt_technique)

        result = hr.hierarchical_retrieve(
            tactics_index, techniques_index, log_text,
            top_tactics=2, top_techniques=3,
            reranker=reranker, rerank_pool_size=10,
        )

        retrieved_tactics = [r["metadata"]["shortname"] for r in result["tactics"]]
        retrieved_techniques = [r["metadata"]["technique_id"] for r in result["techniques"]]

        tactic_hit = "command-and-control" in retrieved_tactics
        exact_hit = gt_technique in retrieved_techniques
        family_hit = any(technique_family(t) == gt_family for t in retrieved_techniques)

        tactic_top2_hits += int(tactic_hit)
        technique_top3_exact_hits += int(exact_hit)
        technique_top3_family_hits += int(family_hit)

        details.append({
            "session_id": row["session_id"], "ground_truth": gt_technique,
            "retrieved_techniques": retrieved_techniques,
            "exact_hit": exact_hit, "family_hit": family_hit,
        })
        print(f"  [{'OK' if family_hit else 'MISS'}] GT={gt_technique} -> Retrieved={retrieved_techniques}")

    n = len(attack_rows)
    metrics = {
        "tactic_top2_accuracy": tactic_top2_hits / n,
        "technique_top3_exact_accuracy": technique_top3_exact_hits / n,
        "technique_top3_family_accuracy": technique_top3_family_hits / n,
        "details": details,
    }
    print(f"\nTactic Top-2 Accuracy: {tactic_top2_hits}/{n} = {metrics['tactic_top2_accuracy']:.1%}")
    print(f"Technique Top-3 Exact Accuracy: {technique_top3_exact_hits}/{n} = {metrics['technique_top3_exact_accuracy']:.1%}")
    print(f"Technique Top-3 Family Accuracy: {technique_top3_family_hits}/{n} = {metrics['technique_top3_family_accuracy']:.1%}")
    return metrics


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap cac collection...")
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))

    df = pd.read_csv(GROUND_TRUTH_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    attack_rows = df[df["technique_id"].str.strip().str.lower() != "none"]
    print(f"[+] Tim thay {len(attack_rows)} phien tan cong that de kiem tra Retrieval")

    metrics_no_rerank = evaluate_retrieval(
        attack_rows, tactics_index, techniques_index, reranker=None,
        label="KHONG RERANK (Hybrid Search thuan tuy, top-3 truc tiep)",
    )

    print("\n[*] Dang tai model Flashrank (lan dau co the mat vai phut de tai ve)...")
    ranker = Ranker()
    metrics_with_rerank = evaluate_retrieval(
        attack_rows, tactics_index, techniques_index, reranker=ranker,
        label="CO RERANK (lay pool top-10 tu Hybrid Search, rerank lai bang Flashrank)",
    )

    print(f"\n{'='*70}\nBANG SO SANH TONG KET (RQ4)\n{'='*70}")
    print(f"{'Chi so':<40}{'Khong Rerank':<15}{'Co Rerank':<15}")
    print(f"{'Technique Top-3 Exact Accuracy':<40}{metrics_no_rerank['technique_top3_exact_accuracy']:<15.1%}"
          f"{metrics_with_rerank['technique_top3_exact_accuracy']:<15.1%}")
    print(f"{'Technique Top-3 Family Accuracy':<40}{metrics_no_rerank['technique_top3_family_accuracy']:<15.1%}"
          f"{metrics_with_rerank['technique_top3_family_accuracy']:<15.1%}")

    improvement = (metrics_with_rerank['technique_top3_family_accuracy']
                   - metrics_no_rerank['technique_top3_family_accuracy'])
    print(f"\nMuc cai thien (Family Accuracy): {improvement:+.1%}")
    if improvement > 0:
        print("=> Reranking CO cai thien - nen tich hop vao pipeline chinh (Buoc 3.4/14).")
    else:
        print("=> Reranking KHONG cai thien voi model mac dinh - phu hop de ghi nhan")
        print("   nhu mot huong nghien cuu mo (can Tactic-aware reranker chuyen biet,")
        print("   giong H-TechniqueRAG, nam ngoai pham vi do an hien tai).")

    with open("knowledge_base/rerank_comparison_results.json", "w", encoding="utf-8") as f:
        json.dump({"no_rerank": metrics_no_rerank, "with_rerank": metrics_with_rerank}, f, ensure_ascii=False, indent=2)
    print("\n[+] Da luu chi tiet vao: knowledge_base/rerank_comparison_results.json")


if __name__ == "__main__":
    main()
