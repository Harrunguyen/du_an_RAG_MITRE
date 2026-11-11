# -*- coding: utf-8 -*-
"""
60_measure_context_precision.py   (KHONG goi LLM - chi embedding + BM25 + rerank)
--------------------------------------------------------------------
GD5 - Buoc 29: TRA LOI RQ2 DUNG BANG THUOC DO GHI TRONG DE CUONG.

RQ2 trong de cuong: "Truy xuat phan cap (loc Tactic -> Technique) co cai thien
CONTEXT PRECISION so voi truy xuat phang (flat vector search) khong?"

Buoc 24 va 27 da tra loi RQ2, nhung bang thuoc do KHAC: do chinh xac anh xa
dau-cuoi (Exact / Family) sau khi LLM chon. Danh sach ung vien khong duoc luu
trong 58_fair_baseline_comparison.py (moi dong chi luu idx, gt, pred, triage),
nen Context Precision CHUA TUNG duoc tinh. File nay tinh no.

VAN HANH HOA "CONTEXT PRECISION" - PHAI NOI RO VI SAO CHON DANG NAY:
  Trong bai toan nay moi cua so chi co DUNG MOT Technique dung (T1071.001).
  Voi mot tai lieu vang duy nhat va k = 8 ung vien, precision@8 cao nhat chi
  dat 1/8 = 0,125 ngay ca khi truy xuat hoan hao - con so do khong noi len
  dieu gi. Cac dang co y nghia la:
     hit@8  : ty le cua so co Technique dung nam trong 8 ung vien dua cho LLM
     hit@1  : ty le cua so co Technique dung o ngay vi tri dau
     MRR    : trung binh cua 1/hang, voi hang = vi tri cua Technique dung
              (0 neu khong co trong danh sach). Day chinh la Mean Reciprocal
              Rank, dang chuan cua Context Precision khi chi co mot tai lieu
              vang - no thuong duoc goi la context_precision trong RAGAS.
  Bao cao ca ba, va bao cao rieng hai muc do khop:
     CHINH XAC : dung T1071.001
     CUNG HO   : bat ky T1071.* (vi nhan cap duoi co the khac ma van dung ho)

HAI CAU HINH SO SANH - GIONG HOAN TOAN 58_fair_baseline_comparison.py:
  phang    : hybrid_search tren toan bo 697 Technique, top_k = RERANK_POOL_SIZE,
             roi rerank xuong TOP_TECHNIQUES. KHONG loc Tactic.
  phan cap : hierarchical_retrieve - lay top-2 Tactic truoc, chi tim Technique
             trong pham vi 2 Tactic do, roi rerank xuong TOP_TECHNIQUES.
  Hai cau hinh chi khac nhau o BO LOC TACTIC.

DUNG DUNG 150 CUA SO cua Buoc 26 va 27: lay mau phan tang voi hat giong 0,
sao lai nguyen doan ma trong file 58, nen so sanh truc tiep duoc voi hai buoc
do. Script tu in ra so phien va so phien tan cong de nguoi doc tu doi chieu.

KHONG CO TIEU CHI NGHIEM THU: day khong phai mot gia thuyet can bac bo ma la
mot thuoc do con thieu. Ket luan ve RQ2 da co o Buoc 27 (Exact 25/50 so voi
7/50, p = 2,1e-04); file nay cho biet khac biet do xuat hien o khau truy xuat
den muc nao, truoc khi LLM can thiep.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 60_measure_context_precision.py > step29_context_precision.txt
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


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rank_of(ids, gt, cung_ho=False):
    """Vi tri (1-based) cua Technique dung trong danh sach ung vien, hoac None."""
    if cung_ho:
        fam = gt.split(".")[0]
        return next((i + 1 for i, t in enumerate(ids) if t.split(".")[0] == fam), None)
    return next((i + 1 for i, t in enumerate(ids) if t == gt), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--sample", type=int, default=150)
    ap.add_argument("--out", default="knowledge_base/step29_context_precision.json")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    logging.getLogger("httpx").setLevel(logging.WARNING)

    hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    TOP_TECH, POOL = gp.TOP_TECHNIQUES, gp.RERANK_POOL_SIZE

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ranker = gp._get_ranker()

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if args.sample and args.sample < len(df):
        # Sao lai NGUYEN doan ma lay mau cua 58_fair_baseline_comparison.py
        is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
        k_atk = max(1, round(args.sample * is_atk.mean()))
        part = [df[is_atk].sample(n=min(k_atk, int(is_atk.sum())), random_state=0),
                df[~is_atk].sample(n=min(args.sample - k_atk, int((~is_atk).sum())),
                                   random_state=0)]
        df = pd.concat(part).sort_index()

    atk = [i for i in df.index
           if str(df.at[i, "technique_id"]).strip().lower() != "none"]
    print(f"[+] Ground Truth : {args.gt}")
    print(f"[+] Mau          : {len(df)} cua so, trong do {len(atk)} duong "
          f"(hat giong 0, giong Buoc 26 va 27)")
    print(f"[+] Ung vien     : {TOP_TECH} cuoi cung, pool {POOL}, co rerank")
    print(f"[+] Hai cau hinh chi khac nhau o BO LOC TACTIC\n")
    print("[i] Context Precision duoc van hanh hoa thanh hit@8, hit@1 va MRR, vi moi")
    print("    cua so chi co MOT Technique dung - precision@8 cao nhat chi la 0,125.\n")

    rows = []
    print(f"{'phien':>36} | {'phang: hang':>12} {'(cung ho)':>10} | "
          f"{'phan cap: hang':>14} {'(cung ho)':>10}")
    for i in atk:
        text = df.at[i, "log_excerpt"]
        gt = str(df.at[i, "technique_id"]).strip()
        sid = str(df.at[i, "session_id"])[:36]

        # phang: giong cfg_b cua file 58
        cands = hr.hybrid_search(tec, text, top_k=POOL)
        flat = [r["metadata"]["technique_id"]
                for r in hr.rerank_candidates(text, cands, ranker, TOP_TECH)]
        # phan cap: giong cfg_c cua file 58
        ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                       reranker=ranker, rerank_pool_size=POOL)
        hier = [r["metadata"]["technique_id"] for r in ret["techniques"]]

        rec = {"idx": int(i), "session_id": sid, "gt": gt,
               "phang": {"hang": rank_of(flat, gt), "hang_ho": rank_of(flat, gt, True),
                         "ung_vien": flat},
               "phan_cap": {"hang": rank_of(hier, gt),
                            "hang_ho": rank_of(hier, gt, True),
                            "ung_vien": hier,
                            "tactic": [r["metadata"]["shortname"] for r in ret["tactics"]]}}
        rows.append(rec)
        f = lambda d, k: str(d[k] or "-")
        print(f"{sid:>36} | {f(rec['phang'], 'hang'):>12} "
              f"{f(rec['phang'], 'hang_ho'):>10} | "
              f"{f(rec['phan_cap'], 'hang'):>14} "
              f"{f(rec['phan_cap'], 'hang_ho'):>10}")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"gt_file": args.gt, "sample": args.sample,
                   "top_techniques": TOP_TECH, "pool": POOL, "rows": rows},
                  f, ensure_ascii=False, indent=2)

    def tong_ket(key, hkey):
        hs = [r[key][hkey] for r in rows]
        n = len(hs)
        hit8 = sum(1 for h in hs if h)
        hit1 = sum(1 for h in hs if h == 1)
        mrr = sum((1.0 / h) if h else 0.0 for h in hs) / n
        co = [h for h in hs if h]
        return {"n": n, "hit8": hit8, "hit1": hit1, "mrr": mrr,
                "hang_trung_vi": statistics.median(co) if co else None}

    print("\n" + "=" * 84)
    print("CONTEXT PRECISION - RQ2")
    print("=" * 84)
    print(f"{'cau hinh':>12} {'muc khop':>10} | {'hit@8':>12} {'hit@1':>12} "
          f"{'MRR':>7} {'hang trung vi':>14}")
    kq = {}
    for key, ten in (("phang", "phang"), ("phan_cap", "phan cap")):
        for hkey, muc in (("hang", "chinh xac"), ("hang_ho", "cung ho")):
            t = tong_ket(key, hkey)
            kq[(key, hkey)] = t
            print(f"{ten:>12} {muc:>10} | {t['hit8']:>4}/{t['n']:<3} "
                  f"{t['hit8'] / t['n']:>5.1%} {t['hit1']:>4}/{t['n']:<3} "
                  f"{t['hit1'] / t['n']:>5.1%} {t['mrr']:>7.3f} "
                  f"{str(t['hang_trung_vi'] or '-'):>14}")

    print("\n" + "=" * 84)
    print("CACH DOC KET QUA")
    print("=" * 84)
    a = kq[("phang", "hang")]
    b = kq[("phan_cap", "hang")]
    print(f"  hit@8 chinh xac: phang {a['hit8']}/{a['n']} -> phan cap {b['hit8']}/{b['n']}")
    print(f"  MRR chinh xac  : phang {a['mrr']:.3f} -> phan cap {b['mrr']:.3f}")
    print()
    print("  - Neu hit@8 cua hai cau hinh GAN NHAU nhung do chinh xac dau-cuoi lech xa")
    print("    (Buoc 27: 25/50 so voi 7/50), thi loi ich cua phan cap KHONG nam o cho")
    print("    'tim ra dap an' ma o cho 'dua cho LLM mot tap ung vien mach lac de chon'.")
    print("    Khop voi quan sat o Buoc 27: phang tra Uncertain o 30/50 cua so duong,")
    print("    phan cap chi 4/50.")
    print("  - Neu hit@8 cua phan cap CAO HON han, thi loi ich den tu chinh khau truy")
    print("    xuat, va ket luan RQ2 duoc chung minh o ca hai muc: truy xuat va dau-cuoi.")
    print("  - Hai cach doc nay dan den hai cach viet Mucs 4 va 7 khac nhau, nen phai do")
    print("    chu khong doan.")
    print(f"\n[+] Da luu chi tiet (ke ca danh sach ung vien tung phien): {args.out}")


if __name__ == "__main__":
    main()
