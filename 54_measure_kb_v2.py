# -*- coding: utf-8 -*-
"""
54_measure_kb_v2.py   (KHONG goi LLM - chi embedding + BM25 + reranker)
--------------------------------------------------------------------
GD5 - Buoc 19 (phan 2/2): DO co so tri thuc v2 (co tu vung phat hien) so voi
v1 (nguyen trang), tren CA HAI tap danh gia.

TIEU CHI NGHIEM THU - DAT RA TRUOC KHI DO, GIONG NGUYEN VAN Buoc 18:
  "Mot thay doi chi duoc nhan neu so phien co dap an trong top-8 TANG tren
   Mordor VA KHONG GIAM tren BOTS."

CHI SO QUYET DINH (chon truoc khi do, de khong doi tieu chi sau khi nhin so):
  So phien co ky thuat CUNG HO nam trong top-8 khi tim Technique KHONG LOC
  Tactic. Day dung la chi so da dung o Buoc 17 va Buoc 18, nen so sanh duoc
  truc tiep voi hai buoc truoc. (v1 tren Mordor = 0/6, tren BOTS = 12/12.)

HAI CHI SO PHU - bao cao de biet them, KHONG dung de ket luan:
  (a) Hang trung vi cua ky thuat cung ho (thap hon la tot hon).
  (b) Top-8 cua pipeline THUC (hierarchical_retrieve: loc Tactic + reranker).
      Chi so nay cho biet neu khau truy xuat co cai thien thi pipeline that co
      huong loi khong, hay van bi cong loc Tactic chan.

VI SAO LAN NAY DANG THU, khac voi Buoc 18:
  Buoc 18 (truy van da khia canh) cat nho truy van, nen cai thien o tap nay
  keo theo mat mat o tap kia - va do dung la dieu da xay ra. Lan nay khong
  cat gi khoi truy van; chi THEM tu vung vao phia co so tri thuc. Ve nguyen
  tac no khong the lam hong BOTS. Nhung "ve nguyen tac" khong phai bang chung:
  them 900 ky tu moi tai lieu CO THE lam loang vector va doi thu tu BM25, nen
  van phai do tren CA HAI tap moi biet.

Cach chay (sau khi da chay 53_index_kb_v2.py):
    python 54_measure_kb_v2.py > step19_measure_v2.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import statistics
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

BIG = 1500
TOP_N = 8


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fam_rank(ids, gt):
    fam = gt.split(".")[0]
    return next((i + 1 for i, t in enumerate(ids) if t.split(".")[0] == fam), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", nargs="+", default=["knowledge_base/ground_truth_mordor.csv",
                                                "knowledge_base/ground_truth_v2_nohint.csv"])
    ap.add_argument("--out", default="knowledge_base/step19_kb_v2.json")
    ap.add_argument("--pool", type=int, default=15)
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    logging.getLogger("httpx").setLevel(logging.WARNING)

    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = gp.hr
    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)

    names = {c.name for c in client.list_collections()}
    if "mitre_techniques_v2" not in names:
        print("[!] Chua co collection 'mitre_techniques_v2'. Chay 53_index_kb_v2.py truoc.")
        return

    tac = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    v1 = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    v2 = hr.CollectionIndex(client.get_collection("mitre_techniques_v2", embedding_function=emb))
    n_enr = sum(1 for m in v2.metadatas if m.get("co_tu_vung_phat_hien"))
    print(f"[+] v1: {len(v1.ids)} Technique  |  v2: {len(v2.ids)} Technique "
          f"({n_enr} co tu vung phat hien)")
    print(f"[+] Chi so quyet dinh: ky thuat cung ho trong top-{TOP_N}, "
          f"KHONG loc Tactic")
    print(f"[+] Tieu chi dat ra TRUOC: TANG tren Mordor VA KHONG GIAM tren BOTS\n")

    ranker = gp._get_ranker()
    out, summary = [], {}

    for gt_file in args.gt:
        try:
            df = pd.read_csv(gt_file, encoding="utf-8-sig",
                             keep_default_na=False, na_values=[])
        except FileNotFoundError:
            print(f"[!] Khong tim thay {gt_file} - bo qua\n")
            continue
        idx = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
        print("=" * 92)
        print(f"TAP: {gt_file}   ({len(idx)} phien)")
        print("=" * 92)
        print(f"{'phien':>32} {'nhan':>10} | {'v1 hang':>8} {'v2 hang':>8} "
              f"{'doi':>6} | {'v1 pipeline':>11} {'v2 pipeline':>11}")

        n1 = n2 = p1 = p2 = 0
        r1s, r2s = [], []
        for i in idx:
            gt = df.at[i, "technique_id"].strip()
            text = df.at[i, "log_excerpt"]
            sid = str(df.at[i, "session_id"])[:32]

            ids1 = [r["metadata"]["technique_id"]
                    for r in hr.hybrid_search(v1, text, top_k=BIG)]
            ids2 = [r["metadata"]["technique_id"]
                    for r in hr.hybrid_search(v2, text, top_k=BIG)]
            r1, r2 = fam_rank(ids1, gt), fam_rank(ids2, gt)

            # Pipeline thuc: loc Tactic top-2 + reranker, dung TOP_TECHNIQUES
            def pipe(tecidx):
                ret = hr.hierarchical_retrieve(
                    tac, tecidx, text, top_techniques=gp.TOP_TECHNIQUES,
                    reranker=ranker, rerank_pool_size=args.pool)
                return [r["metadata"]["technique_id"] for r in ret["techniques"]]
            pr1 = fam_rank(pipe(v1), gt)
            pr2 = fam_rank(pipe(v2), gt)

            in1 = bool(r1 and r1 <= TOP_N)
            in2 = bool(r2 and r2 <= TOP_N)
            n1 += in1
            n2 += in2
            p1 += bool(pr1)
            p2 += bool(pr2)
            if r1:
                r1s.append(r1)
            if r2:
                r2s.append(r2)
            doi = (f"{r1 - r2:+d}" if (r1 and r2) else "-")
            print(f"{sid:>32} {gt:>10} | {str(r1 or '-'):>8} {str(r2 or '-'):>8} "
                  f"{doi:>6} | {str(pr1 or '-'):>11} {str(pr2 or '-'):>11}")
            out.append({"gt_file": gt_file, "session_id": sid, "gt": gt,
                        "hang_v1": r1, "hang_v2": r2,
                        "top8_v1": in1, "top8_v2": in2,
                        "pipeline_v1": pr1, "pipeline_v2": pr2})

        summary[gt_file] = {"n": len(idx), "top8_v1": n1, "top8_v2": n2,
                            "pipe_v1": p1, "pipe_v2": p2,
                            "med_v1": statistics.median(r1s) if r1s else None,
                            "med_v2": statistics.median(r2s) if r2s else None}
        s = summary[gt_file]
        print(f"\n  Top-8 cung ho (khong loc Tactic): v1 {n1}/{len(idx)}  ->  "
              f"v2 {n2}/{len(idx)}")
        print(f"  Hang trung vi                   : v1 {s['med_v1']}  ->  v2 {s['med_v2']}")
        print(f"  Top-8 pipeline thuc (co loc+rerank): v1 {p1}/{len(idx)}  ->  "
              f"v2 {p2}/{len(idx)}\n")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"top_n": TOP_N, "pool": args.pool,
                   "tong_ket": summary, "rows": out}, f,
                  ensure_ascii=False, indent=2)

    print("=" * 92)
    print("DOI CHIEU VOI TIEU CHI DAT RA TRUOC KHI DO")
    print("=" * 92)
    mordor = next((v for k, v in summary.items() if "mordor" in k), None)
    bots = next((v for k, v in summary.items() if "mordor" not in k), None)
    if not (mordor and bots):
        print("  [!] Thieu mot trong hai tap, khong doi chieu duoc tieu chi.")
        return

    d1 = mordor["top8_v2"] > mordor["top8_v1"]
    d2 = bots["top8_v2"] >= bots["top8_v1"]
    print(f"  (1) Tang tren Mordor     : {'DAT' if d1 else 'KHONG DAT'} "
          f"({mordor['top8_v1']}/{mordor['n']} -> {mordor['top8_v2']}/{mordor['n']})")
    print(f"  (2) Khong giam tren BOTS : {'DAT' if d2 else 'KHONG DAT'} "
          f"({bots['top8_v1']}/{bots['n']} -> {bots['top8_v2']}/{bots['n']})")
    print(f"\n  KET LUAN: {'DAT' if (d1 and d2) else 'KHONG DAT - KHONG ap dung v2'}")

    if d1 and d2:
        print("  Buoc sau: doi 09_chunk_and_index_mitre.py sinh van ban v2 va cho")
        print("  pipeline dung collection v2, roi do lai DAU-CUOI (co LLM) tren ca hai")
        print("  tap. Con so truy xuat o day CHUA phai ket qua dau-cuoi.")
    else:
        print("  Khong ap dung. Ghi nhan dung ket qua nay vao bao cao, KHONG noi rong")
        print("  gioi han DETECT_DESC_MAXLEN hay so nguon log de tim con so dep hon -")
        print("  lam the la hieu chinh theo tap kiem thu.")

    if mordor["pipe_v2"] > mordor["pipe_v1"] and not d1:
        print("\n  [i] Dang chu y: pipeline thuc tot hon trong khi chi so quyet dinh")
        print("      khong tang. Ghi nhan, nhung KHONG duoc lay chi so phu de thay")
        print("      the tieu chi da dat ra truoc.")


if __name__ == "__main__":
    main()
