# -*- coding: utf-8 -*-
"""
43_dump_prompt_and_scores.py   (CHI DOC - khong ghi/sua file nao, KHONG goi LLM)
--------------------------------------------------------------------
Muc dich: nhin DUNG NHUNG GI LLM nhin thay, de kiem chung 2 gia thuyet ve
nguyen nhan LLM luon chon T1090.002 thay vi T1071.001 (nghen da xac dinh o Buoc 5).

  Gia thuyet 1 - NEO THEO DIEM SO: trong prompt, moi ung vien duoc in kem
    "do tin cay retrieval=0.xx" (ham format_technique_candidates). Quy tac 5 noi
    danh sach KHONG xep theo do chinh xac, nhung moi dong lai mang mot con so
    duoc goi la "do tin cay". Hai thong tin nay mau thuan nhau; LLM co the bam
    vao con so cao nhat.

  Gia thuyet 2 - MO TA BI CAT: moi Technique chi duoc dua 400 ky tu mo ta
    (DESC_SNIPPET_CHARS). Neu phan phan biet T1071.001 (giao thuc web/HTTPS)
    nam ngoai 400 ky tu do thi LLM khong co co so de chon dung.

Script in ra:
  (1) Prompt Triage DAY DU cua 1 phien tan cong (de thay no khong he co tieu chi
      nao ve luu luong mang).
  (2) Prompt chinh DAY DU cua 1 phien tan cong, o ca pool 15 va pool 30.
  (3) Bang vi tri + diem so cua T1071.001 va T1090.002 tren ca 12 phien tan cong.
  (4) Doan mo ta 400 ky tu ma LLM thuc su doc duoc cua 2 Technique do.

KHONG goi LLM -> chay nhanh (vai chuc giay), chi dung Ollama cho embedding.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 43_dump_prompt_and_scores.py > step8_prompt_dump.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import logging

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

GT_ID, RIVAL_ID = "T1071.001", "T1090.002"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v2_nohint.csv")
    ap.add_argument("--pools", type=int, nargs="+", default=[15, 30])
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)

    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = gp.hr

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(client.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=emb))

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    atk = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
    print(f"[+] Ground Truth: {args.gt}  ({len(atk)} phien tan cong)")
    print(f"[+] TOP_TECHNIQUES={gp.TOP_TECHNIQUES}  DESC_SNIPPET_CHARS={gp.DESC_SNIPPET_CHARS}")

    first = atk[0]
    log_text = df.at[first, "log_excerpt"]

    print("\n" + "=" * 70)
    print(f"(1) PROMPT TRIAGE DAY DU - phien dong {first}")
    print("=" * 70)
    print(gp.build_triage_prompt(log_text))

    for pool in args.pools:
        gp.RERANK_POOL_SIZE = pool
        ret = hr.hierarchical_retrieve(tac, tec, log_text,
                                        top_techniques=gp.TOP_TECHNIQUES,
                                        reranker=gp._get_ranker(),
                                        rerank_pool_size=pool)
        iocs = hr.lookup_iocs_in_text(ioc, log_text)
        ng = hr.hybrid_search(nist, log_text, top_k=2)
        print("\n" + "=" * 70)
        print(f"(2) PROMPT CHINH DAY DU - phien dong {first}, pool={pool}")
        print("=" * 70)
        print(gp.build_grounded_prompt(log_text, ret["tactics"], ret["techniques"], iocs, ng))
        print(f"\n--- ket qua lookup_iocs_in_text (pool {pool}) ---")
        print(iocs if iocs else "(rong)")

    print("\n" + "=" * 70)
    print(f"(3) VI TRI VA DIEM SO CUA {GT_ID} SO VOI {RIVAL_ID} TREN 12 PHIEN")
    print("=" * 70)
    for pool in args.pools:
        gp.RERANK_POOL_SIZE = pool
        print(f"\n--- pool {pool} (danh sach dua cho LLM: {gp.TOP_TECHNIQUES} ung vien) ---")
        print(f"{'dong':>5} | {'hang ' + GT_ID:>16} {'diem':>7} | "
              f"{'hang ' + RIVAL_ID:>16} {'diem':>7} | ung vien hang 1")
        for i in atk:
            ret = hr.hierarchical_retrieve(tac, tec, df.at[i, "log_excerpt"],
                                            top_techniques=gp.TOP_TECHNIQUES,
                                            reranker=gp._get_ranker(),
                                            rerank_pool_size=pool)
            ids = [r["metadata"]["technique_id"] for r in ret["techniques"]]
            sc = [r["score"] for r in ret["techniques"]]

            def info(tid):
                if tid in ids:
                    k = ids.index(tid)
                    return f"{k + 1}/{len(ids)}", f"{sc[k]:.2f}"
                return "KHONG CO", "-"

            g_rank, g_sc = info(GT_ID)
            r_rank, r_sc = info(RIVAL_ID)
            top1 = f"{ids[0]} ({sc[0]:.2f})" if ids else "(khong co ung vien)"
            print(f"{i:>5} | {g_rank:>16} {g_sc:>7} | {r_rank:>16} {r_sc:>7} | {top1}")

    print("\n" + "=" * 70)
    print(f"(4) DOAN MO TA {gp.DESC_SNIPPET_CHARS} KY TU MA LLM THUC SU DOC DUOC")
    print("=" * 70)
    gp.RERANK_POOL_SIZE = max(args.pools)
    ret = hr.hierarchical_retrieve(tac, tec, log_text, top_techniques=gp.TOP_TECHNIQUES,
                                    reranker=gp._get_ranker(), rerank_pool_size=max(args.pools))
    for r in ret["techniques"]:
        tid = r["metadata"]["technique_id"]
        if tid not in (GT_ID, RIVAL_ID):
            continue
        doc_lines = [l.strip() for l in r["document"].split("\n") if l.strip()]
        full = " ".join(doc_lines[1:]) if len(doc_lines) > 1 else ""
        print(f"\n--- {tid} ({r['metadata']['technique_name']}) ---")
        print(f"  Mo ta day du dai {len(full)} ky tu; LLM chi doc {gp.DESC_SNIPPET_CHARS} ky tu dau:")
        print(f"  [LLM DOC] {full[:gp.DESC_SNIPPET_CHARS]}")
        if len(full) > gp.DESC_SNIPPET_CHARS:
            print(f"  [BI CAT ] {full[gp.DESC_SNIPPET_CHARS:gp.DESC_SNIPPET_CHARS + 400]}")

    print("\n[+] Xong (chi doc, khong goi LLM). Gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
