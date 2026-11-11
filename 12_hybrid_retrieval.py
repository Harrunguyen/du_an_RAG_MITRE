"""
GD3 - Buoc 3.1 + 3.2: Hybrid Search (BM25 + Vector) va Hierarchical
Retrieval (loc Tactic truoc, Technique sau).
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

VI SAO BAT BUOC PHAI CO HYBRID (khong chi Vector):
    Da xac nhan qua thuc nghiem o GD2: vector search THAT BAI hoan toan voi
    du lieu dang so/CSV (dia chi IP, IoC) - vd truy van dung IP that
    "45.77.65.211" khong tra ve chinh no, chi tra ve cac IP "trong giong"
    ve mat chu. BM25 (khop tu khoa chinh xac) giai quyet dung diem yeu nay.

Cach chay (demo/kiem tra):
    pip install chromadb ollama rank_bm25
    python 12_hybrid_retrieval.py
"""

import re

from rank_bm25 import BM25Okapi
import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"

IP_REGEX = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


def tokenize(text: str) -> list[str]:
    """Tokenizer don gian: chu thuong, tach theo tu va giu nguyen dang so/IP
    (khong bo dau cham trong chuoi so, vi dia chi IP can giu nguyen ven)."""
    text = text.lower()
    tokens = re.findall(r"\d{1,3}(?:\.\d{1,3}){3}|[a-z0-9]+", text)
    return tokens


class CollectionIndex:
    """Nap toan bo 1 collection ChromaDB ra bo nho, dung chung cho ca
    Vector search (qua chinh collection) va BM25 (qua rank_bm25)."""

    def __init__(self, chroma_collection):
        self.collection = chroma_collection
        n = chroma_collection.count()
        data = chroma_collection.get(limit=n, include=["documents", "metadatas"])
        self.ids = data["ids"]
        self.documents = data["documents"]
        self.metadatas = data["metadatas"]
        self.tokenized_corpus = [tokenize(d) for d in self.documents]
        self.bm25 = BM25Okapi(self.tokenized_corpus)


def hybrid_search(
    index: CollectionIndex,
    query: str,
    top_k: int = 5,
    filter_fn=None,
) -> list[dict]:
    """
    Tim kiem ket hop BM25 + Vector. Neu co filter_fn (ham nhan metadata,
    tra ve True/False), chi xet cac document thoa dieu kien do - dung cho
    Hierarchical Retrieval (vd chi xet Technique thuoc 1 Tactic cu the).

    Chuan hoa diem: moi loai tim kiem chia cho diem cao nhat CUA CHINH NO,
    roi cong lai. Sap xep theo (combined_score, bm25_score) - uu tien
    bang chung khop tu khoa CHINH XAC khi diem tong gan bang nhau (da xac
    nhan qua du lieu that: vector co the "nhieu" giua cac document co cau
    truc cau giong nhau, can BM25 lam trong tai khi gan hoa).
    """
    n_probe = index.collection.count() if filter_fn else min(30, index.collection.count())

    vec_res = index.collection.query(query_texts=[query], n_results=n_probe)
    vec_ids, vec_dist, vec_meta = vec_res["ids"][0], vec_res["distances"][0], vec_res["metadatas"][0]
    vec_candidates = [
        (i, 1.0 - d) for i, d, m in zip(vec_ids, vec_dist, vec_meta)
        if filter_fn is None or filter_fn(m)
    ]
    vmax = max((s for _, s in vec_candidates), default=1.0) or 1.0
    vec_scores = {i: s / vmax for i, s in vec_candidates}

    bm25_raw_scores = index.bm25.get_scores(tokenize(query))
    bm25_candidates = [
        (index.ids[i], bm25_raw_scores[i])
        for i in range(len(index.ids))
        if (filter_fn is None or filter_fn(index.metadatas[i])) and bm25_raw_scores[i] > 0
    ]
    bmax = max((s for _, s in bm25_candidates), default=1.0) or 1.0
    bm25_scores = {i: s / bmax for i, s in bm25_candidates}

    all_ids = set(vec_scores) | set(bm25_scores)
    combined = {i: vec_scores.get(i, 0.0) + bm25_scores.get(i, 0.0) for i in all_ids}
    ranked_ids = sorted(
        all_ids, key=lambda i: (combined[i], bm25_scores.get(i, 0.0)), reverse=True
    )[:top_k]

    id_to_idx = {doc_id: idx for idx, doc_id in enumerate(index.ids)}
    results = []
    for doc_id in ranked_ids:
        idx = id_to_idx[doc_id]
        results.append({
            "id": doc_id,
            "document": index.documents[idx],
            "metadata": index.metadatas[idx],
            "score": combined[doc_id],
            "vector_score": vec_scores.get(doc_id, 0.0),
            "bm25_score": bm25_scores.get(doc_id, 0.0),
        })
    return results


def rerank_candidates(query: str, candidates: list[dict], ranker, top_k: int) -> list[dict]:
    """
    Buoc 3.6 (mo rong, RQ4): dung Flashrank (cross-encoder) de xep hang lai
    mot tap ung vien RONG hon (vd top-10 tu Hybrid Search), nham "vot" len
    cac ung vien dung nhung bi xep hang thap do Hybrid Search chua du tinh
    vi (da xac nhan qua thuc nghiem: T1071.001 khong lot top-3 Hybrid cho
    du lieu C2 that, du co the nam gan do trong top-10).
    """
    if not candidates:
        return candidates

    from flashrank import RerankRequest
    passages = [{"id": c["id"], "text": c["document"]} for c in candidates]
    reranked = ranker.rerank(RerankRequest(query=query, passages=passages))

    id_to_candidate = {c["id"]: c for c in candidates}
    results = []
    for r in reranked[:top_k]:
        c = dict(id_to_candidate[r["id"]])
        c["rerank_score"] = float(r["score"])
        results.append(c)
    return results


def hierarchical_retrieve(
    tactics_index: CollectionIndex,
    techniques_index: CollectionIndex,
    log_text: str,
    top_tactics: int = 2,
    top_techniques: int = 3,
    reranker=None,
    rerank_pool_size: int = 10,
) -> dict:
    """
    Buoc 3.2: Hierarchical Retrieval.
    1) Tim Tactic kha di nhat tu log_text.
    2) Chi tim Technique TRONG PHAM VI cac Tactic da tim duoc o buoc 1.
    3) (Tuy chon, Buoc 3.6/RQ4) Neu co 'reranker', lay tap RONG HON
       (rerank_pool_size) roi RERANK lai bang cross-encoder truoc khi
       chot top_techniques cuoi cung - thay vi chi lay thang top_techniques
       tu Hybrid Search.
    """
    tactic_results = hybrid_search(tactics_index, log_text, top_k=top_tactics)
    tactic_shortnames = {r["metadata"]["shortname"] for r in tactic_results}

    def technique_in_tactics(meta: dict) -> bool:
        tech_tactics = set(meta.get("tactics", "").split(","))
        return bool(tech_tactics & tactic_shortnames)

    pool_size = rerank_pool_size if reranker else top_techniques
    technique_candidates = hybrid_search(
        techniques_index, log_text, top_k=pool_size, filter_fn=technique_in_tactics
    )

    if reranker:
        technique_results = rerank_candidates(log_text, technique_candidates, reranker, top_techniques)
    else:
        technique_results = technique_candidates[:top_techniques]

    return {"tactics": tactic_results, "techniques": technique_results}


def lookup_iocs_in_text(iocs_index: CollectionIndex, log_text: str, top_k: int = 3) -> list[dict]:
    """
    Voi moi dia chi IP xuat hien trong log_text, tra cuu trong collection
    iocs.

    QUAN TRONG: uu tien TUYET DOI ket qua KHOP CHUOI CHINH XAC (exact
    substring match) truoc, chi fallback ve Hybrid ranking neu khong co
    khop chinh xac nao.
    """
    found_ips = IP_REGEX.findall(log_text)
    if not found_ips:
        return []

    all_matches = []
    for ip in set(found_ips):
        exact_matches = [
            {"id": doc_id, "document": doc, "metadata": meta,
             "score": 1.0, "vector_score": 0.0, "bm25_score": 1.0, "match_type": "exact"}
            for doc_id, doc, meta in zip(iocs_index.ids, iocs_index.documents, iocs_index.metadatas)
            if ip in doc
        ]
        if exact_matches:
            for m in exact_matches[:top_k]:
                m["queried_ip"] = ip
                all_matches.append(m)
            continue

        results = hybrid_search(iocs_index, ip, top_k=top_k)
        for r in results:
            r["match_type"] = "hybrid_fallback"
            r["queried_ip"] = ip
            all_matches.append(r)

    return all_matches


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap cac collection vao bo nho (BM25 + Vector)...")
    tactics_index = CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))
    iocs_index = CollectionIndex(client.get_collection("iocs", embedding_function=embedding_fn))
    print(f"[+] Da nap: {tactics_index.collection.count()} Tactic, "
          f"{techniques_index.collection.count()} Technique, "
          f"{iocs_index.collection.count()} IoC")

    demo_log = (
        "Network traffic summary: 217 outbound connections observed in this time window. "
        "Destination addresses: 45.77.65.211 (217 connections). Destination ports: 443 (217 times). "
        "Protocol(s): tcp. Action(s): allow. This pattern of repeated, regularly-spaced "
        "connections to the same external address is consistent with automated "
        "command-and-control (C2) beaconing behavior."
    )
    print(f"\n{'='*70}\n[*] DEMO 1 - Hierarchical Retrieval cho doan log C2 that:\n{'='*70}")
    result = hierarchical_retrieve(tactics_index, techniques_index, demo_log)
    print("\nTactic kha di nhat:")
    for r in result["tactics"]:
        print(f"  -> [{r['metadata']['tactic_id']}] {r['metadata']['tactic_name']} "
              f"(score={r['score']:.3f}, vector={r['vector_score']:.3f}, bm25={r['bm25_score']:.3f})")
    print("\nTechnique kha di nhat (da loc theo Tactic o tren):")
    for r in result["techniques"]:
        print(f"  -> [{r['metadata']['technique_id']}] {r['metadata']['technique_name']} "
              f"(score={r['score']:.3f}, vector={r['vector_score']:.3f}, bm25={r['bm25_score']:.3f})")

    print(f"\n{'='*70}\n[*] DEMO 2 - Tra cuu IoC KHONG co trong CSDL (fallback, minh bach):\n{'='*70}")
    ioc_matches = lookup_iocs_in_text(iocs_index, demo_log)
    for m in ioc_matches[:3]:
        print(f"  -> [{m['match_type']}] Tim '{m['queried_ip']}': {m['document'][:80]}...")
        print(f"     score={m['score']:.3f}, vector={m['vector_score']:.3f}, bm25={m['bm25_score']:.3f}")

    print(f"\n{'='*70}\n[*] DEMO 3 - Tra cuu IoC THAT SU CO trong CSDL (kiem chung exact match):\n{'='*70}")
    demo_log_real_ioc = (
        "Suspicious connection detected from internal host to 45.130.203.245, "
        "possible brute force scanning activity observed."
    )
    ioc_matches_real = lookup_iocs_in_text(iocs_index, demo_log_real_ioc)
    for m in ioc_matches_real[:3]:
        print(f"  -> [{m['match_type']}] Tim '{m['queried_ip']}': {m['document'][:100]}...")
        print(f"     score={m['score']:.3f}, vector={m['vector_score']:.3f}, bm25={m['bm25_score']:.3f}")


if __name__ == "__main__":
    main()
