# -*- coding: utf-8 -*-
"""
37_repeat_config_c.py   (phien ban 2)
--------------------------------------------------------------------
GD5: CHAY LAP RIENG CAU HINH C (full pipeline) o nhieu muc RERANK_POOL_SIZE.

Thay doi so voi phien ban 1:
  - --gt  : chon file Ground Truth (de chay tren cac bien the du lieu da sua).
  - --out : chon file ket qua JSON (moi bien the 1 file, khong ghi de nhau).
  - Thu lai toi da 3 lan khi goi LLM bi loi/qua thoi gian (timeout), roi moi ghi
    nhan "error".
  - BAN GHI LOI KHONG con bi dem la du doan "co tan cong": bao cao ca 2 bo so
    (tho: giong cach 14 tinh; da loai loi: chi tinh cac phien co du doan that)
    va so loi o moi lan chay.

- KHONG sua file nao: pool duoc doi bang cach gan gp.RERANK_POOL_SIZE trong bo nho.
- Dung dung ham danh gia cua 14_run_baseline_comparison.py.
- Mac dinh CACHE ket qua Triage theo noi dung log (--no-triage-cache de tat).

Cach chay (trong C:\\Du an\\project, Ollama dang chay), vi du:
    python 37_repeat_config_c.py --pools 15 30 --repeats 3 ^
        --gt knowledge_base/ground_truth_portfix.csv ^
        --out knowledge_base/step5_portfix_results.json > step5_portfix_output.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import time

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

GT_ID = "T1071.001"
MAX_ATTEMPTS = 3


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def is_error(pred):
    return str(pred).strip().lower().startswith("error")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", type=int, nargs="+", default=[15, 30])
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--gt", default=None, help="file Ground Truth CSV (mac dinh: nhu file 14)")
    ap.add_argument("--out", default="knowledge_base/step3_repeat_results.json")
    ap.add_argument("--no-triage-cache", action="store_true")
    args = ap.parse_args()

    logging.getLogger("httpx").setLevel(logging.WARNING)

    bl = _load_module("14_run_baseline_comparison.py", "baseline14")
    gp, hr = bl.gp, bl.hr
    gt_file = args.gt or bl.GROUND_TRUTH_FILE

    print("=" * 70)
    print("CAU HINH THUC TE")
    print("=" * 70)
    print(f"LLM cua cau hinh C  (gp.LLM_MODEL)       : {getattr(gp, 'LLM_MODEL', '?')}")
    print(f"gp.LLM_NUM_CTX={getattr(gp, 'LLM_NUM_CTX', '?')}  "
          f"TOP_TECHNIQUES={getattr(gp, 'TOP_TECHNIQUES', '?')}  "
          f"RERANK_POOL_SIZE (file)={getattr(gp, 'RERANK_POOL_SIZE', '?')}")
    print(f"Ground Truth: {gt_file}")
    print(f"Pools: {args.pools}  Lap lai: {args.repeats}  Cache Triage: {not args.no_triage_cache}  "
          f"Ket qua: {args.out}\n")

    emb = OllamaEmbeddingFunction(url=bl.OLLAMA_URL, model_name=bl.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=bl.CHROMA_DB_DIR)
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    iocs_index = hr.CollectionIndex(client.get_collection("iocs", embedding_function=emb))
    nist_index = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=emb))

    df = pd.read_csv(gt_file, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if args.limit:
        df = df.head(args.limit)
    print(f"[+] {len(df)} phien Ground Truth\n")

    if not args.no_triage_cache:
        original_triage = gp.run_triage_check
        cache = {}

        def cached_triage(log_text, *a, **k):
            if log_text not in cache:
                cache[log_text] = original_triage(log_text, *a, **k)
            return cache[log_text]

        gp.run_triage_check = cached_triage

    runs = []
    for rep in range(args.repeats):
        for pool in args.pools:
            gp.RERANK_POOL_SIZE = pool
            rows, detail = [], []
            t0 = time.time()
            print(f"[*] Lan {rep + 1}/{args.repeats}  pool={pool} ", end="", flush=True)
            for idx, row in df.iterrows():
                log_text, gt = row["log_excerpt"], row["technique_id"]
                res, last_err, attempts = None, None, 0
                for attempts in range(1, MAX_ATTEMPTS + 1):
                    try:
                        res = gp.analyze_log(log_text, tactics_index, techniques_index,
                                             iocs_index, nist_index)
                        last_err = None
                        break
                    except Exception as e:
                        last_err = e
                        time.sleep(2)
                if res is None:
                    pred = f"error: {last_err}"
                    rec = {"idx": int(idx), "gt": gt, "pred": pred, "triage_passed": False,
                           "retrieved": [], "tactic": None, "confidence": None,
                           "rationale": "", "attempts": attempts}
                else:
                    pred = res.get("technique_id", "error")
                    retrieved = res.get("_retrieved_techniques", []) or []
                    rec = {"idx": int(idx), "gt": gt, "pred": pred,
                           "triage_passed": len(retrieved) > 0, "retrieved": retrieved,
                           "tactic": res.get("tactic"), "confidence": res.get("confidence"),
                           "rationale": str(res.get("rationale", ""))[:250],
                           "attempts": attempts}
                rows.append({"ground_truth": gt, "predicted": pred})
                detail.append(rec)
                print(".", end="", flush=True)
            rows_ok = [r for r in rows if not is_error(r["predicted"])]
            m_raw = bl.evaluate_predictions(rows)
            m_ok = bl.evaluate_predictions(rows_ok)
            n_err = len(rows) - len(rows_ok)
            elapsed = time.time() - t0
            print(f" xong {elapsed / 60:.1f} phut, loi={n_err}")
            runs.append({"rep": rep + 1, "pool": pool, "metrics": m_raw, "metrics_no_errors": m_ok,
                         "n_errors": n_err, "elapsed_s": round(elapsed, 1), "sessions": detail})
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump({"gt_file": gt_file, "runs": runs}, f, ensure_ascii=False, indent=2)

    # --------------------------- BAO CAO ---------------------------
    print("\n" + "=" * 70)
    print("TONG KET TUNG LAN CHAY (cau hinh C)  -  'tho' = tinh nhu file 14; 'sach' = da loai ban ghi loi")
    print("=" * 70)
    print(f"{'Lan':>3} {'Pool':>5} {'loi':>4} | {'TP/FP/TN/FN tho':>16} {'F1 tho':>7} | "
          f"{'TP/FP/TN/FN sach':>17} {'F1 sach':>8} | {'Exact':>6} {'Ho':>5} "
          f"{'GT@top8':>8} {'chon GT':>8}")
    for r in runs:
        mr, mo, s = r["metrics"], r["metrics_no_errors"], r["sessions"]
        atk = [x for x in s if str(x["gt"]).strip().lower() != "none" and not is_error(x["pred"])]
        in_top = sum(1 for x in atk if GT_ID in x["retrieved"])
        chosen = sum(1 for x in atk if str(x["pred"]).strip() == GT_ID)
        print(f"{r['rep']:>3} {r['pool']:>5} {r['n_errors']:>4} | "
              f"{mr['tp']:>3}/{mr['fp']}/{mr['tn']}/{mr['fn']:<9} {mr['detection_f1']:>7} | "
              f"{mo['tp']:>3}/{mo['fp']}/{mo['tn']}/{mo['fn']:<10} {mo['detection_f1']:>8} | "
              f"{mo['technique_correct']:>3}/{mo['technique_total']:<2} "
              f"{mo['family_correct']:>3}/{mo['technique_total']:<1} "
              f"{in_top:>5}/{len(atk):<2} {chosen:>5}/{len(atk):<2}")

    print("\nPhan bo Technique LLM chon tren cac phien tan cong (loai loi), theo tung lan chay:")
    for r in runs:
        atk = [x for x in r["sessions"]
               if str(x["gt"]).strip().lower() != "none" and not is_error(x["pred"])]
        c = collections.Counter(str(x["pred"]) for x in atk)
        print(f"  Lan {r['rep']} pool {r['pool']}: {dict(c)}")

    print("\nTinh xac dinh giua cac lan lap (so phien doi dap an giua cac lan, cung pool):")
    for pool in args.pools:
        pr = [r for r in runs if r["pool"] == pool]
        if len(pr) < 2:
            continue
        varying = [i for i in range(len(pr[0]["sessions"]))
                   if len({r["sessions"][i]["pred"] for r in pr}) > 1]
        print(f"  pool {pool}: {len(varying)} phien thay doi {varying}")

    print("\nPhien benign (GT None) co du doan KHAC None/Uncertain va khong phai loi, theo lan chay:")
    for r in runs:
        idxs = [x["idx"] for x in r["sessions"]
                if str(x["gt"]).strip().lower() == "none" and not is_error(x["pred"])
                and bl.normalize_prediction(x["pred"]) != "None"]
        print(f"  Lan {r['rep']} pool {r['pool']}: {idxs}")

    print(f"\n[+] Da luu chi tiet: {args.out}")
    print("[i] Hay gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
