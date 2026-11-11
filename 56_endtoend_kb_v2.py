# -*- coding: utf-8 -*-
"""
56_endtoend_kb_v2.py   (CO goi LLM - chay lau)
--------------------------------------------------------------------
GD5 - Buoc 21: QUYET DINH NHAN HAY BO co so tri thuc v2, bang phep do
DAU-CUOI ma toi CHUA TUNG NHIN THAY SO.

VI SAO PHAI LAM LAI: o Buoc 19 toi tuyen bo chi so quyet dinh la "ky thuat
cung ho trong top-8, khong loc Tactic". Buoc 20 cho thay chinh chi so do la
hien vat cua mot duong code: khi khong truyen filter_fn, hybrid_search chi
probe 30 tai lieu, nen top-8 BOTS v1 la 12/12 voi probe 30 nhung chi 1/12
voi probe day du. Mot thuoc do nhu vay khong duoc dung de quyet dinh.

Nhung chuyen sang dung chi so pipeline (Mordor 3/6 -> 4/6) thi la doi thuoc
do SAU KHI da nhin thay so - dung cai viec toi van tranh. Cach thoat duy nhat
la do bang mot thuoc do khac ma toi chua nhin thay ket qua: do DAU-CUOI co LLM.

TIEU CHI NGHIEM THU - DAT RA TRUOC KHI CHAY, GHI VAO DAY DE KHONG SUA DUOC:
  v2 duoc nhan CHI KHI:
    (1) Family Accuracy tren Mordor TANG so voi v1, VA
    (2) Family Accuracy tren BOTS KHONG GIAM so voi v1.
  Tinh tren TRUNG BINH cac lan lap. Chi dat mot trong hai thi KHONG ap dung.

Vi sao lay Family Accuracy lam chi so chinh: nhan cua tap Mordor la ky thuat
CHA (T1059, T1110, T1190) vi du lieu goc chi ghi den muc do. Neu LLM tra ve
T1059.001 thi Exact Accuracy tinh la SAI du cau tra loi dung ve ban chat.
Exact Accuracy van duoc bao cao, nhung la chi so PHU.

HAI DIEU PHAI DEM RIENG, KHONG DUOC GOP:
  - Loi LLM (timeout, JSON khong parse duoc) KHONG tinh la dung. Dem rieng.
  - Phien ma dap an khong co trong danh sach ung vien thi LLM khong the dung
    duoc; dem rieng de biet tran accuracy do khau truy xuat quyet dinh.

BO QUA CONG TRIAGE - day la THI NGHIEM TACH THANH PHAN:
  Tren du lieu khong co cau ket luan C2, Triage tu choi ca 12 phien tan cong
  nen pipeline khong bao gio chay den khau chon Technique. Muon do rieng anh
  huong cua co so tri thuc thi phai cho qua Triage. Con so o day KHONG phai
  ket qua dau-cuoi cua he thong hoan chinh, va KHONG duoc dua vao bang ket
  qua chinh cua bao cao.

Cach chay (trong C:\\Du an\\project, Ollama dang chay). Chay lau - 2 ban co
so tri thuc x 18 phien x 2 lan lap = 72 luot goi LLM:
    python 56_endtoend_kb_v2.py > step21_endtoend.txt
Neu muon chay nhanh de thu truoc:
    python 56_endtoend_kb_v2.py --repeats 1 > step21_endtoend.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import statistics
import sys
import time

import chromadb
import ollama
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", nargs="+", default=["knowledge_base/ground_truth_mordor.csv",
                                                "knowledge_base/ground_truth_v2_nohint.csv"])
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--pool", type=int, default=15)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step21_endtoend.json")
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
        print("[!] Chua co 'mitre_techniques_v2'. Chay 53_index_kb_v2.py truoc.")
        return

    tac = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    ioc = hr.CollectionIndex(client.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=emb))
    KB = {
        "v1": hr.CollectionIndex(client.get_collection("mitre_techniques",
                                                       embedding_function=emb)),
        "v2": hr.CollectionIndex(client.get_collection("mitre_techniques_v2",
                                                       embedding_function=emb)),
    }

    print(f"[+] LLM={gp.LLM_MODEL}  TOP_TECHNIQUES={gp.TOP_TECHNIQUES}  "
          f"pool={args.pool}  lan lap={args.repeats}")
    print("[+] TIEU CHI DAT RA TRUOC: Family Accuracy TANG tren Mordor VA "
          "KHONG GIAM tren BOTS")
    print("[!] BO QUA cong Triage - thi nghiem tach thanh phan, KHONG phai "
          "ket qua dau-cuoi cua he thong\n")

    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)
    ranker = gp._get_ranker()
    runs, rows_all = [], []

    for gt_file in args.gt:
        try:
            df = pd.read_csv(gt_file, encoding="utf-8-sig",
                             keep_default_na=False, na_values=[])
        except FileNotFoundError:
            print(f"[!] Khong tim thay {gt_file} - bo qua\n")
            continue
        atk = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
        print("=" * 90)
        print(f"TAP: {gt_file}   ({len(atk)} phien tan cong)")
        print("=" * 90)

        for rep in range(args.repeats):
            for ver, tec in KB.items():
                rows, t0 = [], time.time()
                print(f"[*] Lan {rep + 1}  co so tri thuc {ver} ", end="", flush=True)
                for i in atk:
                    text = df.at[i, "log_excerpt"]
                    gt = df.at[i, "technique_id"].strip()
                    ret = hr.hierarchical_retrieve(
                        tac, tec, text, top_techniques=gp.TOP_TECHNIQUES,
                        reranker=ranker, rerank_pool_size=args.pool)
                    techs = ret["techniques"]
                    ids = [r["metadata"]["technique_id"] for r in techs]
                    fam = gt.split(".")[0]
                    co_dap_an = any(t.split(".")[0] == fam for t in ids)

                    prompt = gp.build_grounded_prompt(
                        text, ret["tactics"], techs,
                        hr.lookup_iocs_in_text(ioc, text),
                        hr.hybrid_search(nist, text, top_k=2))
                    try:
                        resp = llm.chat(
                            model=gp.LLM_MODEL,
                            messages=[{"role": "user", "content": prompt}],
                            format="json",
                            options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
                        res = gp.parse_llm_json(resp["message"]["content"])
                        if "error" not in res:
                            res = gp.enforce_grounding(res, techs)
                        pred = str(res.get("technique_id", "error")).strip()
                        loi = pred.lower().startswith("error") or not pred
                    except Exception as e:
                        pred, loi = f"error: {type(e).__name__}", True
                    rows.append({"idx": int(i), "gt": gt, "pred": pred, "loi": loi,
                                 "co_dap_an_trong_ds": co_dap_an, "ung_vien": ids})
                    print("." if not loi else "x", end="", flush=True)

                ok = [r for r in rows if not r["loi"]]
                n_loi = len(rows) - len(ok)
                exact = sum(1 for r in ok if r["pred"] == r["gt"])
                family = sum(1 for r in ok
                             if r["pred"].split(".")[0] == r["gt"].split(".")[0])
                co_ds = sum(1 for r in rows if r["co_dap_an_trong_ds"])
                # Tran tren cua accuracy: LLM khong the dung neu dap an khong
                # nam trong danh sach ung vien dua cho no
                print(f" xong {(time.time() - t0) / 60:.1f} phut | "
                      f"cung ho {family}/{len(rows)} | chinh xac {exact}/{len(rows)} | "
                      f"loi {n_loi} | co dap an trong ds {co_ds}/{len(rows)}")
                runs.append({"gt_file": gt_file, "rep": rep + 1, "kb": ver,
                             "n": len(rows), "n_loi": n_loi, "exact": exact,
                             "family": family, "co_dap_an": co_ds})
                rows_all.append({"gt_file": gt_file, "rep": rep + 1, "kb": ver,
                                 "rows": rows})
                with open(args.out, "w", encoding="utf-8") as f:
                    json.dump({"runs": runs, "chi_tiet": rows_all}, f,
                              ensure_ascii=False, indent=2)
        print()

    # ------------------------- tong ket -------------------------
    print("=" * 90)
    print("TONG KET")
    print("=" * 90)
    print(f"{'tap':>44} {'KB':>4} {'lan':>4} {'cung ho':>9} {'chinh xac':>10} "
          f"{'loi':>4} {'co dap an':>10}")
    for r in runs:
        print(f"{r['gt_file'][-40:]:>44} {r['kb']:>4} {r['rep']:>4} "
              f"{r['family']:>6}/{r['n']:<2} {r['exact']:>7}/{r['n']:<2} "
              f"{r['n_loi']:>4} {r['co_dap_an']:>7}/{r['n']:<2}")

    print("\nTechnique LLM chon, theo tung cau hinh:")
    for d in rows_all:
        c = collections.Counter(x["pred"] for x in d["rows"])
        print(f"  {d['gt_file'][-34:]:>36} {d['kb']} lan {d['rep']}: {dict(c)}")

    def avg(gt_key, ver, field):
        v = [r[field] / r["n"] for r in runs
             if (gt_key in r["gt_file"]) == True and r["kb"] == ver]
        return statistics.mean(v) if v else None

    print("\n" + "=" * 90)
    print("DOI CHIEU VOI TIEU CHI DAT RA TRUOC KHI CHAY")
    print("=" * 90)
    mor = [r for r in runs if "mordor" in r["gt_file"]]
    bot = [r for r in runs if "mordor" not in r["gt_file"]]
    if not (mor and bot):
        print("  [!] Thieu mot trong hai tap, khong doi chieu duoc tieu chi.")
        return

    def mean_fam(sub, ver):
        v = [r["family"] / r["n"] for r in sub if r["kb"] == ver]
        return statistics.mean(v) if v else None

    m1, m2 = mean_fam(mor, "v1"), mean_fam(mor, "v2")
    b1, b2 = mean_fam(bot, "v1"), mean_fam(bot, "v2")
    d1 = (m2 is not None and m1 is not None and m2 > m1)
    d2 = (b2 is not None and b1 is not None and b2 >= b1)
    print(f"  (1) Family Accuracy TANG tren Mordor    : "
          f"{'DAT' if d1 else 'KHONG DAT'}  ({m1:.1%} -> {m2:.1%})")
    print(f"  (2) Family Accuracy KHONG GIAM tren BOTS: "
          f"{'DAT' if d2 else 'KHONG DAT'}  ({b1:.1%} -> {b2:.1%})")
    print(f"\n  KET LUAN: "
          f"{'DAT - nhan co so tri thuc v2' if (d1 and d2) else 'KHONG DAT - KHONG nhan v2'}")

    if d1 and d2:
        print("  Buoc sau: sua 09_chunk_and_index_mitre.py sinh van ban v2, va cho")
        print("  pipeline dung collection v2. Giu nguyen collection v1 de doi chieu.")
    else:
        print("  Khong nhan. Ghi dung ket qua nay vao bao cao. KHONG noi rong gioi han")
        print("  DETECT_DESC_MAXLEN, khong doi so lan lap, khong doi chi so quyet dinh")
        print("  de tim con so dep hon - lam the la hieu chinh theo tap kiem thu.")

    print("\n[i] Nhac lai: con so o day da BO QUA cong Triage, nen khong phai ket qua")
    print("    dau-cuoi cua he thong hoan chinh. Cong Triage van la diem yeu rieng,")
    print("    chua duoc giai quyet.")


if __name__ == "__main__":
    main()
