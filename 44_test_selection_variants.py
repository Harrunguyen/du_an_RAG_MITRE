# -*- coding: utf-8 -*-
"""
44_test_selection_variants.py
--------------------------------------------------------------------
GD5 - Buoc 9: TACH RIENG khau LLM CHON TECHNIQUE de thu nghiem, BO QUA cong Triage.

Vi sao bo qua Triage: tren du lieu khong co cau ket luan C2, Triage tu choi ca 12
phien tan cong, nen pipeline khong bao gio chay toi buoc chon Technique. Muon do
rieng khau chon, phai cho qua Triage. Day la THI NGHIEM TACH THANH PHAN (ablation),
KHONG phai ket qua dau-cuoi; con so o day KHONG duoc dua vao bang ket qua chinh.

Phat hien o Buoc 8 can kiem chung (nhin file step8_prompt_dump.txt):
  - Diem "do tin cay retrieval" cua T1071.001 la 2.00 - CAO NHAT trong moi phien,
    nhung no lai bi xep thu 5-8 trong danh sach dua cho LLM. Nghia la thu tu danh
    sach KHONG theo diem so nay (nhieu kha nang la thu tu cua Flashrank).
  - Vay reranker dang DAY dap an dung xuong duoi, trong khi truy xuat lai (hybrid)
    xep no dau bang.

Cac che do thu nghiem:
  current      : nguyen trang (thu tu reranker, co in diem)
  sort         : sap xep lai ung vien theo diem hybrid giam dan
  noscore      : bo cac con so "do tin cay retrieval=..." khoi prompt
  sort_noscore : ca hai
  norerank     : khong dung reranker (neu 12_hybrid_retrieval.py cho phep)

TIEU CHI NGHIEM THU DAT RA TRUOC KHI DO (de khong chon ket qua dep sau khi nhin so):
  Mot che do duoc coi la TOT HON 'current' chi khi Exact Accuracy cua no cao hon
  'current' o DA SO cac lan lap, va khong lam giam Family Accuracy.
  Neu khong che do nao dat, tôi se bao cao dung nhu vay.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 44_test_selection_variants.py --pools 15 --repeats 2 > step9_selection.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import time

import chromadb
import ollama
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

MODES = ["current", "sort", "noscore", "sort_noscore", "norerank"]


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def format_no_score(technique_results, gp):
    """Giong format_technique_candidates nhung BO con so 'do tin cay retrieval'."""
    lines = []
    for r in technique_results:
        m = r["metadata"]
        dl = [l.strip() for l in r["document"].split("\n") if l.strip()]
        snippet = " ".join(dl[1:])[:gp.DESC_SNIPPET_CHARS] if len(dl) > 1 else ""
        lines.append(f"- {m['technique_id']} ({m['technique_name']})\n  {snippet}")
    return "\n".join(lines) if lines else "(khong tim thay Technique nao phu hop)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v2_nohint.csv")
    ap.add_argument("--pools", type=int, nargs="+", default=[15])
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--modes", nargs="+", default=MODES)
    ap.add_argument("--out", default="knowledge_base/step9_selection_results.json")
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)

    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = gp.hr
    orig_format = gp.format_technique_candidates

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(client.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=emb))

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    atk = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
    print(f"[+] Ground Truth: {args.gt}  |  {len(atk)} phien tan cong")
    print(f"[+] LLM={gp.LLM_MODEL}  TOP_TECHNIQUES={gp.TOP_TECHNIQUES}")
    print("[!] LUU Y: thi nghiem nay BO QUA cong Triage - khong phai ket qua dau-cuoi.\n")

    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=180)
    runs = []

    for rep in range(args.repeats):
        for pool in args.pools:
            for mode in args.modes:
                use_rerank = mode != "norerank"
                do_sort = mode in ("sort", "sort_noscore")
                hide_score = mode in ("noscore", "sort_noscore")
                gp.format_technique_candidates = (
                    (lambda t: format_no_score(t, gp)) if hide_score else orig_format)

                rows, t0, skipped = [], time.time(), None
                print(f"[*] Lan {rep + 1}  pool={pool}  che do={mode:>13} ", end="", flush=True)
                for i in atk:
                    text, gt = df.at[i, "log_excerpt"], df.at[i, "technique_id"].strip()
                    try:
                        ret = hr.hierarchical_retrieve(
                            tac, tec, text, top_techniques=gp.TOP_TECHNIQUES,
                            reranker=(gp._get_ranker() if use_rerank else None),
                            rerank_pool_size=pool)
                    except Exception as e:
                        skipped = f"{type(e).__name__}: {e}"
                        break

                    techs = ret["techniques"]
                    if do_sort:
                        techs = sorted(techs, key=lambda r: r["score"], reverse=True)

                    ids = [r["metadata"]["technique_id"] for r in techs]
                    rank = ids.index(gt) + 1 if gt in ids else None
                    # Nhan co the la ky thuat CHA (vd T1059) trong khi ung vien la
                    # ky thuat CON (T1059.001). Khop chuoi chinh xac se bao "khong co"
                    # du ung vien dung ho da nam trong danh sach, nen phai do rieng.
                    fam = gt.split(".")[0]
                    rank_fam = next((k + 1 for k, t in enumerate(ids)
                                     if t.split(".")[0] == fam), None)

                    prompt = gp.build_grounded_prompt(
                        text, ret["tactics"], techs,
                        hr.lookup_iocs_in_text(ioc, text),
                        hr.hybrid_search(nist, text, top_k=2))
                    try:
                        resp = llm.chat(model=gp.LLM_MODEL,
                                        messages=[{"role": "user", "content": prompt}],
                                        format="json",
                                        options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
                        res = gp.parse_llm_json(resp["message"]["content"])
                        if "error" not in res:
                            res = gp.enforce_grounding(res, techs)
                        pred = str(res.get("technique_id", "error")).strip()
                        why = str(res.get("comparison_analysis", ""))[:300]
                    except Exception as e:
                        pred, why = f"error: {e}", ""
                    rows.append({"idx": int(i), "gt": gt, "pred": pred, "gt_rank": rank,
                                 "gt_rank_family": rank_fam, "candidates": ids, "why": why})
                    print(".", end="", flush=True)

                if skipped:
                    print(f" BO QUA ({skipped})")
                    continue

                ok = [r for r in rows if not r["pred"].lower().startswith("error")]
                exact = sum(1 for r in ok if r["pred"] == r["gt"])
                fam = sum(1 for r in ok if r["pred"].split(".")[0] == r["gt"].split(".")[0])
                intop = sum(1 for r in ok if r["gt_rank"])
                intop_fam = sum(1 for r in ok if r.get("gt_rank_family"))
                print(f" xong {(time.time() - t0) / 60:.1f} phut | "
                      f"dung chinh xac {exact}/{len(ok)} | cung ho {fam}/{len(ok)} | "
                      f"GT trong danh sach {intop}/{len(ok)} "
                      f"(cung ho {intop_fam}/{len(ok)})")
                runs.append({"rep": rep + 1, "pool": pool, "mode": mode, "exact": exact,
                             "family": fam, "gt_in_list": intop,
                             "gt_in_list_family": intop_fam, "n": len(ok),
                             "n_error": len(rows) - len(ok), "rows": rows})
                with open(args.out, "w", encoding="utf-8") as f:
                    json.dump({"gt_file": args.gt, "runs": runs}, f, ensure_ascii=False, indent=2)

    gp.format_technique_candidates = orig_format

    print("\n" + "=" * 70)
    print("TONG KET (chi do khau CHON Technique, da bo qua Triage)")
    print("=" * 70)
    print(f"{'Lan':>3} {'Pool':>5} {'Che do':>13} {'Dung chinh xac':>15} {'Cung ho':>9} "
          f"{'GT trong ds':>12} {'GT cung ho trong ds':>20} {'Loi':>4} | hang TB cua GT")
    for r in runs:
        ranks = [x["gt_rank"] for x in r["rows"] if x["gt_rank"]]
        avg = f"{sum(ranks) / len(ranks):.1f}" if ranks else "-"
        print(f"{r['rep']:>3} {r['pool']:>5} {r['mode']:>13} {r['exact']:>11}/{r['n']:<3} "
              f"{r['family']:>6}/{r['n']:<2} {r['gt_in_list']:>9}/{r['n']:<2} "
              f"{r.get('gt_in_list_family', 0):>17}/{r['n']:<2} {r['n_error']:>4} | {avg}")

    print("\nTechnique LLM chon, theo tung che do:")
    for r in runs:
        c = collections.Counter(x["pred"] for x in r["rows"])
        print(f"  Lan {r['rep']} pool {r['pool']} {r['mode']:>13}: {dict(c)}")

    print("\nSo sanh voi tieu chi dat ra truoc: che do tot hon 'current' phai co")
    print("Exact cao hon o DA SO cac lan lap VA khong lam giam Family.")
    base = collections.defaultdict(list)
    for r in runs:
        base[r["mode"]].append((r["exact"], r["family"]))
    cur = base.get("current", [])
    for m, vals in base.items():
        if m == "current" or not cur:
            continue
        n = min(len(vals), len(cur))
        better = sum(1 for k in range(n) if vals[k][0] > cur[k][0])
        worse_fam = sum(1 for k in range(n) if vals[k][1] < cur[k][1])
        verdict = "DAT" if better > n / 2 and worse_fam == 0 else "KHONG DAT"
        print(f"  {m:>13}: Exact cao hon {better}/{n} lan, Family thap hon {worse_fam}/{n} lan -> {verdict}")

    print(f"\n[+] Da luu chi tiet: {args.out}")
    print("[i] Hay gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
