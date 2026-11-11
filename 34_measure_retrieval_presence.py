# -*- coding: utf-8 -*-
"""
34_measure_retrieval_presence.py
--------------------------------------------------------------------
GD5 - Buoc 1 (Step 0 cua ke hoach cai tien): DO RETRIEVAL THUAN TUY,
KHONG GOI LLM, KHONG SUA BAT KY FILE NAO.

Cau hoi duy nhat can tra loi, tren 12 phien C2 beaconing that (BOTS v2):
  - T1071.001 (dap an) va T1071 (cha) co nam trong tap ung vien dua cho LLM
    (top-8 sau rerank, pool 15) hay khong?  O hang may?
  - Neu khong: no nam o hang nao trong pool lon hon (30 / 60 / toan Tactic)?
  - Tactic Top-2 co chua "command-and-control" khong?
  - Ket qua retrieval co on dinh (xac dinh) giua 2 lan chay khong?

Y nghia: neu T1071.001 THUONG XUYEN vang mat khoi top-8 thi nut that A
(retrieval) la that va cai tien retrieval se co tac dung; neu no luon co
mat thi nut that nam o LLM (B) va cai tien retrieval se KHONG giup duoc.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 34_measure_retrieval_presence.py

Ket qua: in ra man hinh + luu knowledge_base/retrieval_presence_results.json
Thoi gian: vai chuc giay den ~2 phut (khong co LLM).
--------------------------------------------------------------------
"""

import importlib.util
import json
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from flashrank import Ranker, RerankRequest

GROUND_TRUTH_FILE = "knowledge_base/ground_truth_final.csv"
OUT_FILE = "knowledge_base/retrieval_presence_results.json"
POOL_SIZES = [15, 30, 60]          # 15 = cau hinh hien tai
TOP_KS = [8, 12]                    # 8 = cau hinh hien tai
BIG = 1000                          # "toan Tactic" (du lon de lay het)


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rank_of(target, ids):
    """Hang (1-based) cua target trong ids, hoac None."""
    return ids.index(target) + 1 if target in ids else None


def fmt(r):
    return "-" if r is None else str(r)


def main():
    gp = _load_module("13_grounded_prompting.py", "grounded_prompting")
    hr = _load_module("12_hybrid_retrieval.py", "hybrid_retrieval")

    cfg_top = getattr(gp, "TOP_TECHNIQUES", 8)
    cfg_pool = getattr(gp, "RERANK_POOL_SIZE", 15)
    print(f"[i] Cau hinh production: TOP_TECHNIQUES={cfg_top}, RERANK_POOL_SIZE={cfg_pool}")
    if (cfg_top, cfg_pool) != (8, 15):
        print("[!] CANH BAO: khac cau hinh dang bao cao (8/15). Hay ghi ro khi dua vao bao cao.")

    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    ranker = Ranker()

    df = pd.read_csv(GROUND_TRUTH_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    attack = df[df["technique_id"].str.strip().str.lower() != "none"].reset_index(drop=True)
    print(f"[+] {len(attack)} phien tan cong that\n")

    def tactic_filter_for(log_text):
        tres = hr.hybrid_search(tactics_index, log_text, top_k=2)
        names = {r["metadata"]["shortname"] for r in tres}

        def f(meta):
            return bool(set(meta.get("tactics", "").split(",")) & names)

        return tres, names, f

    def rerank_ids(log_text, cands):
        if not cands:
            return []
        passages = [{"id": c["id"], "text": c["document"]} for c in cands]
        out = ranker.rerank(RerankRequest(query=log_text, passages=passages))
        by_id = {c["id"]: c for c in cands}
        return [by_id[o["id"]]["metadata"]["technique_id"] for o in out]

    rows = []
    for i, row in attack.iterrows():
        log_text = row["log_excerpt"]
        gt = row["technique_id"].strip()
        parent = gt.split(".")[0]

        tres, tnames, tfilter = tactic_filter_for(log_text)
        tactic_ids = [r["metadata"]["shortname"] for r in tres]

        # (1) Kiem tra khop voi production + tinh xac dinh
        prod1 = hr.hierarchical_retrieve(tactics_index, techniques_index, log_text,
                                         top_techniques=cfg_top, reranker=ranker,
                                         rerank_pool_size=cfg_pool)
        prod2 = hr.hierarchical_retrieve(tactics_index, techniques_index, log_text,
                                         top_techniques=cfg_top, reranker=ranker,
                                         rerank_pool_size=cfg_pool)
        p1 = [r["metadata"]["technique_id"] for r in prod1["techniques"]]
        p2 = [r["metadata"]["technique_id"] for r in prod2["techniques"]]

        # (2) Xep hang hybrid (truoc rerank) trong toan bo ung vien thuoc Tactic
        full_hybrid = hr.hybrid_search(techniques_index, log_text, top_k=BIG, filter_fn=tfilter)
        full_ids = [c["metadata"]["technique_id"] for c in full_hybrid]

        # (3) Hang hybrid khong loc Tactic (de biet loc Tactic co lam mat khong)
        unf = hr.hybrid_search(techniques_index, log_text, top_k=BIG)
        unf_ids = [c["metadata"]["technique_id"] for c in unf]

        rec = {
            "idx": int(i),
            "gt": gt,
            "tactics_top2": tactic_ids,
            "c2_in_tactics_top2": "command-and-control" in tactic_ids,
            "n_candidates_in_tactic": len(full_ids),
            "hybrid_rank_in_tactic": {gt: rank_of(gt, full_ids), parent: rank_of(parent, full_ids)},
            "hybrid_rank_unfiltered": {gt: rank_of(gt, unf_ids), parent: rank_of(parent, unf_ids)},
            "production_top": p1,
            "production_deterministic": p1 == p2,
            "production_has_gt": gt in p1,
            "production_has_parent": parent in p1,
            "production_rank_gt": rank_of(gt, p1),
            "variants": {},
        }

        # (4) Bien the pool/top-K: rerank pool N roi xem hang cua GT trong danh sach da rerank
        for pool in POOL_SIZES:
            cands = hr.hybrid_search(techniques_index, log_text, top_k=pool, filter_fn=tfilter)
            rr = rerank_ids(log_text, cands)
            rec["variants"][f"pool{pool}"] = {
                "rank_gt_after_rerank": rank_of(gt, rr),
                "rank_parent_after_rerank": rank_of(parent, rr),
                "gt_in_pool": gt in [c["metadata"]["technique_id"] for c in cands],
                "parent_in_pool": parent in [c["metadata"]["technique_id"] for c in cands],
                **{f"gt_in_top{k}": (rank_of(gt, rr) or 10**9) <= k for k in TOP_KS},
                **{f"parent_in_top{k}": (rank_of(parent, rr) or 10**9) <= k for k in TOP_KS},
            }
        rows.append(rec)

    # ------------------------------ BAO CAO ------------------------------
    n = len(rows)
    print("=" * 78)
    print("CHI TIET TUNG PHIEN (hang 1-based; '-' = khong co mat)")
    print("=" * 78)
    print(f"{'#':>2} {'GT':<10}{'C2 trong T2':<12}{'#cand':>6} "
          f"{'hyb(GT)':>8}{'hyb(cha)':>9}{'unf(GT)':>8}{'unf(cha)':>9} "
          f"{'prod GT':>8}{'prod cha':>9}{'det':>5}")
    for r in rows:
        gt = r["gt"]; par = gt.split(".")[0]
        print(f"{r['idx']:>2} {gt:<10}{str(r['c2_in_tactics_top2']):<12}{r['n_candidates_in_tactic']:>6} "
              f"{fmt(r['hybrid_rank_in_tactic'][gt]):>8}{fmt(r['hybrid_rank_in_tactic'][par]):>9}"
              f"{fmt(r['hybrid_rank_unfiltered'][gt]):>8}{fmt(r['hybrid_rank_unfiltered'][par]):>9} "
              f"{str(r['production_has_gt']):>8}{str(r['production_has_parent']):>9}"
              f"{str(r['production_deterministic']):>5}")

    def cnt(f):
        return sum(1 for r in rows if f(r))

    print("\n" + "=" * 78)
    print("TONG KET")
    print("=" * 78)
    print(f"Tactic Top-2 chua command-and-control        : {cnt(lambda r: r['c2_in_tactics_top2'])}/{n}")
    print(f"Production top-{cfg_top} chua dap an (T1071.001)   : {cnt(lambda r: r['production_has_gt'])}/{n}")
    print(f"Production top-{cfg_top} chua cha (T1071)          : {cnt(lambda r: r['production_has_parent'])}/{n}")
    print(f"Production top-{cfg_top} chua GT HOAC cha          : "
          f"{cnt(lambda r: r['production_has_gt'] or r['production_has_parent'])}/{n}")
    print(f"Retrieval xac dinh (2 lan giong het nhau)    : {cnt(lambda r: r['production_deterministic'])}/{n}")
    print("\nBien the pool / top-K (rerank lai pool, xem GT/cha co lot top-K khong):")
    print(f"{'pool':<8}" + "".join(f"{'GT@'+str(k):>8}{'cha@'+str(k):>8}" for k in TOP_KS)
          + f"{'GT trong pool':>15}{'cha trong pool':>16}")
    for pool in POOL_SIZES:
        key = f"pool{pool}"
        line = f"{pool:<8}"
        for k in TOP_KS:
            line += f"{cnt(lambda r: r['variants'][key]['gt_in_top'+str(k)]):>5}/{n}"
            line += f"{cnt(lambda r: r['variants'][key]['parent_in_top'+str(k)]):>5}/{n}"
        line += f"{cnt(lambda r: r['variants'][key]['gt_in_pool']):>12}/{n}"
        line += f"{cnt(lambda r: r['variants'][key]['parent_in_pool']):>13}/{n}"
        print(line)

    print("\nTop-8 production cua tung phien (de doi chieu voi _retrieved_techniques):")
    for r in rows:
        print(f"  #{r['idx']:>2}: {r['production_top']}")

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump({"config": {"TOP_TECHNIQUES": cfg_top, "RERANK_POOL_SIZE": cfg_pool},
                   "sessions": rows}, f, ensure_ascii=False, indent=2)
    print(f"\n[+] Da luu chi tiet: {OUT_FILE}")
    print("[i] Hay dan toan bo output tren man hinh vao chat.")


if __name__ == "__main__":
    sys.exit(main())
