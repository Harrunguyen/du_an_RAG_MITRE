"""
GD4 - Chan doan: Technique T1071.001 (Ground Truth) dang xep hang THUC SU
thu bao nhieu trong toan bo khong gian tim kiem (khong gioi han top-3/top-10)?
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

MUC DICH: quyet dinh huong sua dung dan.
    - Neu T1071/T1071.001 xep hang GAN (vd top 15-30): chi can mo rong pool
      + rerank thong minh hon la du.
    - Neu xep hang RAT XA (vd ngoai top 100) hoac KHONG XUAT HIEN: van de
      nam sau hon - can lam giau mo ta Technique (dung day du mo ta nhieu
      doan thay vi chi lay dong dau) hoac doi embedding model.

Cach chay:
    python 18_diagnose_technique_rank.py
"""

import importlib.util

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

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


def find_rank_in_full_list(index, log_text: str, target_family: str, filter_fn=None) -> dict:
    """
    Chay Hybrid Search voi top_k = TOAN BO so luong document trong pham vi
    filter (hoac toan bo collection neu khong filter), roi tim vi tri
    (rank, dem tu 1) cua Technique co cung "gia dinh" (family) voi Ground
    Truth trong danh sach da xep hang day du.
    """
    total_count = index.collection.count()
    full_ranked = hr.hybrid_search(index, log_text, top_k=total_count, filter_fn=filter_fn)

    for rank, r in enumerate(full_ranked, start=1):
        if technique_family(r["metadata"]["technique_id"]) == target_family:
            return {"rank": rank, "total_candidates": len(full_ranked),
                    "technique_id_found": r["metadata"]["technique_id"],
                    "score": r["score"]}
    return {"rank": None, "total_candidates": len(full_ranked), "technique_id_found": None, "score": None}


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap cac collection...")
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))

    df = pd.read_csv(GROUND_TRUTH_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    attack_rows = df[df["technique_id"].str.strip().str.lower() != "none"]
    print(f"[+] Kiem tra {len(attack_rows)} phien tan cong that\n")

    ranks_within_tactic = []
    ranks_full_697 = []

    for idx, row in attack_rows.iterrows():
        log_text = row["log_excerpt"]
        gt_family = technique_family(row["technique_id"].strip())

        tactic_results = hr.hybrid_search(tactics_index, log_text, top_k=2)
        tactic_shortnames = {r["metadata"]["shortname"] for r in tactic_results}

        def in_tactics(meta):
            return bool(set(meta.get("tactics", "").split(",")) & tactic_shortnames)

        rank_info_scoped = find_rank_in_full_list(techniques_index, log_text, gt_family, filter_fn=in_tactics)
        rank_info_full = find_rank_in_full_list(techniques_index, log_text, gt_family, filter_fn=None)

        ranks_within_tactic.append(rank_info_scoped["rank"])
        ranks_full_697.append(rank_info_full["rank"])

        print(f"  GT_family={gt_family} | Rank trong Tactic da loc: {rank_info_scoped['rank']}"
              f"/{rank_info_scoped['total_candidates']} | Rank trong toan bo 697: {rank_info_full['rank']}")

    print(f"\n{'='*70}\nTONG KET\n{'='*70}")
    valid_scoped = [r for r in ranks_within_tactic if r is not None]
    valid_full = [r for r in ranks_full_697 if r is not None]
    if valid_scoped:
        print(f"Rank trung binh trong PHAM VI Tactic da loc: {sum(valid_scoped)/len(valid_scoped):.1f}")
    else:
        print("Rank trong PHAM VI Tactic da loc: KHONG TIM THAY LAN NAO")
    if valid_full:
        print(f"Rank trung binh trong TOAN BO 697 Technique: {sum(valid_full)/len(valid_full):.1f}")
    else:
        print("Rank trong TOAN BO 697 Technique: KHONG TIM THAY LAN NAO")

    print(f"\n{'='*70}\nKHUYEN NGHI\n{'='*70}")
    avg_scoped = sum(valid_scoped) / len(valid_scoped) if valid_scoped else 999
    if avg_scoped <= 15:
        print("=> Rank GAN (<=15): chi can MO RONG POOL (vd top-15/20) + LLM-based")
        print("   reranking (dung chinh Llama3.1 thay Flashrank TinyBERT qua nho).")
    elif avg_scoped <= 50:
        print("=> Rank TRUNG BINH (16-50): can KET HOP mo rong pool VA lam giau mo ta")
        print("   Technique (dung toan bo mo ta nhieu doan, khong chi dong dau).")
    else:
        print("=> Rank RAT XA (>50) hoac khong tim thay: van de nam sau o CHAT LUONG")
        print("   MO TA/EMBEDDING - can lam giau noi dung Technique document va/hoac")
        print("   can nhac doi embedding model manh hon nomic-embed-text.")


if __name__ == "__main__":
    main()
