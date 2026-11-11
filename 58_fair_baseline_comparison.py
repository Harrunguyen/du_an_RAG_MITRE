# -*- coding: utf-8 -*-
"""
58_fair_baseline_comparison.py   (CO goi LLM - chay lau)
--------------------------------------------------------------------
GD5 - Buoc 23: DO LAI BANG SO SANH 3 CAU HINH CHO CONG BANG.

VI SAO PHAI DO LAI: bang so sanh o Muc 4.2 cua bao cao (sinh boi
14_run_baseline_comparison.py) tron BON bien cung luc, nen khong the dung de
ket luan rang kien truc C tot hon A va B:

  Bien            | Cau hinh A, B                      | Cau hinh C
  ----------------|------------------------------------|---------------------
  Mo hinh         | llama3.1 (hard-code trong file 14) | qwen2.5:7b (file 13)
  temperature     | KHONG truyen -> mac dinh 0.8       | 0
  num_ctx         | KHONG truyen -> mac dinh 2048      | 8192
  So ung vien     | B: top_k=5, khong rerank           | 8, rerank pool 15
  Cong Triage     | khong co                           | co

Hai bien o giua nghiem trong hon ca mo hinh. Chinh file 13 ghi:
"LLM_NUM_CTX = 8192  # BAT BUOC: mac dinh Ollama chi 2048 -> cat mat prompt".
Nghia la A va B da chay suot voi prompt bi cat va nhiet do 0.8 (khong tat
dinh), trong khi C chay voi prompt day du va nhiet do 0. Moi so sanh giua
chung do do khong noi len dieu gi ve kien truc.

NHUNG GI FILE NAY GIU CO DINH CHO CA BA CAU HINH:
  mo hinh, temperature = 0, num_ctx, timeout, so ung vien dua cho LLM,
  va cong Triage (xem duoi).

CAU HINH B DUOC DINH NGHIA LAI - PHAI NOI RO:
  B cu  = hybrid search thang, top_k=5, khong rerank, khong IoC, khong NIST,
          khong Triage.
  B moi = Triage + hybrid search thang (KHONG loc Tactic) + rerank tu pool
          RERANK_POOL_SIZE xuong TOP_TECHNIQUES + IoC + NIST.
  Nghia la B moi khac C DUNG MOT THU: bo loc Tactic. Day moi la phep so
  sanh tra loi duoc RQ2 ("phan cap co hon khong phan cap khong"). So cua
  B moi KHONG so sanh truc tiep duoc voi so cua B cu trong bao cao.

  Mot khac biet con lai la khong the bo: prompt cua C co khoi Tactic duoc
  truy xuat, prompt cua B khong co, vi B khong truy xuat Tactic. Do la hau
  qua tat yeu cua viec bo phan cap, khong phai bien ngoai lai.

COND TRIAGE DUNG CHUNG: run_triage_check duoc goi MOT LAN moi phien, ket qua
dung cho ca B va C. Lam vay de Triage khong tro thanh mot nguon khac biet
giua B va C (no khong tat dinh, da do o Buoc 12-13). Cau hinh A giu nguyen
la baseline "ngay tho": khong RAG, khong Triage.

LOI LLM KHONG DUOC TINH LA PHAT HIEN. Ham evaluate_predictions trong file 14
goi normalize_prediction("error: ...") va chuoi do khong nam trong
("none","uncertain","nan",""), nen moi loi LLM bi tinh la MOT PHAT HIEN
DUONG - lam phong TP/FP. File nay dem loi rieng va loai chung khoi ca
TP/FP/TN/FN lan mau so cua accuracy.

KHONG CO TIEU CHI NGHIEM THU: day khong phai mot gia thuyet can bac bo, ma
la do lai cho dung. Hai dieu toi tu rang buoc truoc khi chay:
  (1) Mo hinh va tham so lay DUNG gia tri dang co trong 13_grounded_prompting.py,
      khong chon gia tri nao de C dep hon.
  (2) Du ket qua the nao - ke ca neu C khong con hon A va B - bang moi se
      thay bang cu trong bao cao, va bang cu duoc danh dau la khong cong bang.

MOT HAN CHE CUA CHINH PHEP DO NAY: dung qwen2.5:7b cho ca ba cau hinh la
dung mo hinh ma he thong da chon cho C, trong khi A va B chua bao gio duoc
hieu chinh theo mo hinh nao. De biet khac biet den tu kien truc hay tu mo
hinh, phai chay HAI lan: mot lan --model qwen2.5:7b (mac dinh) va mot lan
--model llama3.1. Khac biet nao con lai o ca hai mo hinh thi moi la khac
biet cua kien truc.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 58_fair_baseline_comparison.py --limit 24 --repeats 1 > step23_thu.txt
    python 58_fair_baseline_comparison.py --repeats 3 > step23_fair_qwen.txt
    python 58_fair_baseline_comparison.py --repeats 3 --model llama3.1 > step23_fair_llama.txt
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


hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
gp = _load("13_grounded_prompting.py", "grounded_prompting")

PROMPT_A = """Ban la tro ly phan tich an ninh mang. Doc doan log sau va xac dinh
Tactic va Technique MITRE ATT&CK phu hop nhat (neu co).

LOG:
{log}

Neu khong chac chan, tra ve technique_id = "Uncertain".
Chi tra ve JSON: {{"tactic": "...", "technique_id": "...", "confidence": "High/Medium/Low", "rationale": "..."}}
"""


def normalize(tid):
    """None / Uncertain / rong -> 'None'. Chuoi loi giu nguyen de dem rieng."""
    if tid is None:
        return "None"
    v = str(tid).strip()
    return "None" if v.lower() in ("none", "uncertain", "nan", "") else v


def is_error(pred):
    return str(pred).lower().startswith("error")


def family(tid):
    return tid.split(".")[0]


def evaluate(rows):
    """Loi LLM bi loai khoi MOI mau so, khong tinh la phat hien duong."""
    n_err = sum(1 for r in rows if is_error(r["pred"]))
    ok = [r for r in rows if not is_error(r["pred"])]
    tp = fp = tn = fn = 0
    exact = fam_ok = n_atk = 0
    for r in ok:
        gt, pred = normalize(r["gt"]), normalize(r["pred"])
        g, p = gt != "None", pred != "None"
        if g and p:
            tp += 1
        elif not g and p:
            fp += 1
        elif not g and not p:
            tn += 1
        else:
            fn += 1
        if g:
            n_atk += 1
            if gt == pred:
                exact += 1
            if p and family(gt) == family(pred):
                fam_ok += 1
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "n_loi": n_err,
            "n_hop_le": len(ok), "n_tan_cong": n_atk,
            "precision": pr, "recall": rc, "f1": f1,
            "exact": exact, "family": fam_ok,
            "acc_exact": exact / n_atk if n_atk else 0.0,
            "acc_family": fam_ok / n_atk if n_atk else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_final.csv",
                    help="Mac dinh giu nguyen file cua Muc 4.2 de so sanh duoc. "
                         "Nen chay them tren ground_truth_v2_nohint.csv.")
    ap.add_argument("--model", default=None,
                    help="Mac dinh lay LLM_MODEL cua 13_grounded_prompting.py.")
    ap.add_argument("--triage", choices=["on", "off", "both"], default="on",
                    help="on (mac dinh, giu nguyen hanh vi cu): B va C co cong "
                         "Triage. off: bo qua Triage. both: do ca hai, them hai "
                         "dong B' va C' - can thiet de tach nut that Triage khoi "
                         "khau anh xa Technique.")
    ap.add_argument("--configs", nargs="+", default=None,
                    choices=["A", "B", "C", "Bp", "Cp"],
                    help="Chon dung cac cau hinh can chay (Bp = B', Cp = C'). "
                         "Mac dinh suy ra tu --triage. Dung de cat thoi gian: tren "
                         "bo 300 phien, B' mot minh ton ~149 phut moi lan lap, va "
                         "B' chi can cho RQ2 - cau da co dap an tren 12 phien BOTS.")
    ap.add_argument("--sample", type=int, default=None,
                    help="Lay mau PHAN TANG N phien, giu dung ty le hai lop, hat "
                         "giong co dinh 0. Dung cai nay thay cho --limit tren bo v3, "
                         "vi file sap theo src_ip nen --limit lam lech ty le hai lop.")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step23_fair_baseline.json")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    logging.getLogger("httpx").setLevel(logging.WARNING)

    MODEL = args.model or gp.LLM_MODEL
    NUM_CTX = gp.LLM_NUM_CTX
    TOP_TECH = gp.TOP_TECHNIQUES
    POOL = gp.RERANK_POOL_SIZE

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)
    ranker = gp._get_ranker()

    OPTS = {"temperature": 0, "num_ctx": NUM_CTX}

    def call(prompt):
        r = llm.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                     format="json", options=OPTS)
        return gp.parse_llm_json(r["message"]["content"])

    NONE = {"technique_id": "None"}

    def cfg_a(text):
        return call(PROMPT_A.format(log=text))

    def cfg_b(text, suspicious):
        """Triage + hybrid THANG (khong loc Tactic) + rerank + IoC + NIST."""
        if not suspicious:
            return dict(NONE), []
        cands = hr.hybrid_search(tec, text, top_k=POOL)
        techs = hr.rerank_candidates(text, cands, ranker, TOP_TECH)
        prompt = gp.build_grounded_prompt(
            text, [], techs, hr.lookup_iocs_in_text(ioc, text),
            hr.hybrid_search(nist, text, top_k=2))
        res = call(prompt)
        if "error" not in res:
            res = gp.enforce_grounding(res, techs)
        return res, [t["metadata"]["technique_id"] for t in techs]

    def cfg_c(text, suspicious):
        """Giong analyze_log cua file 13, nhung dung lai quyet dinh Triage
        da co va dung tham so dung chung. Sao lai nguyen cac tham so."""
        if not suspicious:
            return dict(NONE), []
        ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                       reranker=ranker, rerank_pool_size=POOL)
        techs = ret["techniques"]
        prompt = gp.build_grounded_prompt(
            text, ret["tactics"], techs, hr.lookup_iocs_in_text(ioc, text),
            hr.hybrid_search(nist, text, top_k=2))
        res = call(prompt)
        if "error" not in res:
            res = gp.enforce_grounding(res, techs)
        return res, [t["metadata"]["technique_id"] for t in techs]

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if args.sample and args.sample < len(df):
        # Lay mau PHAN TANG: giu dung ty le hai lop cua bo goc.
        is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
        k_atk = max(1, round(args.sample * is_atk.mean()))
        part = [df[is_atk].sample(n=min(k_atk, int(is_atk.sum())), random_state=0),
                df[~is_atk].sample(n=min(args.sample - k_atk, int((~is_atk).sum())),
                                   random_state=0)]
        df = pd.concat(part).sort_index()
        print(f"[+] Lay mau phan tang: {len(df)} phien "
              f"({int(is_atk.loc[df.index].sum())} tan cong), hat giong 0")
    if args.limit:
        df = df.head(args.limit)
    n_atk_gt = sum(1 for i in df.index
                   if str(df.at[i, "technique_id"]).strip().lower() != "none")

    print(f"[+] Ground Truth : {args.gt}  |  {len(df)} phien ({n_atk_gt} tan cong)")
    print(f"[+] Dung chung   : model={MODEL}  temperature=0  num_ctx={NUM_CTX}  "
          f"timeout={args.timeout}s  ung vien={TOP_TECH} (pool {POOL})")
    # Danh sach cau hinh se chay. B' va C' la B va C nhung BO QUA Triage -
    # dung de tach nut that Triage khoi khau anh xa Technique.
    if args.configs:
        CFGS = [c.replace("p", "'") for c in args.configs]
    else:
        CFGS = ["A"]
        if args.triage in ("on", "both"):
            CFGS += ["B", "C"]
        if args.triage in ("off", "both"):
            CFGS += ["B'", "C'"]
    TRIAGE_OF = {"B": True, "C": True, "B'": False, "C'": False}
    FN_OF = {"B": "b", "C": "c", "B'": "b", "C'": "c"}
    # Chi goi cong Triage khi co cau hinh thuc su can - tiet kiem 6,7 s moi phien
    CAN_TRIAGE = any(TRIAGE_OF.get(c, False) for c in CFGS)

    print(f"[+] Cong Triage  : che do --triage {args.triage}; goi 1 lan moi phien, "
          f"dung chung; A khong bao gio co Triage")
    print(f"[+] Cau hinh     : {', '.join(CFGS)}")
    print(f"[+] Lan lap      : {args.repeats}")
    print("[!] B da duoc DINH NGHIA LAI de chi khac C o bo loc Tactic - so cua B")
    print("    KHONG so sanh truc tiep duoc voi bang cu o Muc 4.2.")
    print("[!] Loi LLM dem rieng, KHONG tinh la phat hien duong.\n")

    runs = []
    for rep in range(args.repeats):
        rows = {k: [] for k in CFGS}
        lat = {k: [] for k in CFGS}
        n_susp = 0
        t0 = time.time()
        print(f"[*] Lan {rep + 1}/{args.repeats} ", end="", flush=True)
        for i in df.index:
            text = df.at[i, "log_excerpt"]
            gt = str(df.at[i, "technique_id"]).strip()

            if CAN_TRIAGE:
                try:
                    susp = gp.run_triage_check(text)
                except Exception:
                    susp = True   # Triage loi -> khong chan, de LLM quyet dinh
            else:
                susp = True       # khong cau hinh nao dung cong Triage
            n_susp += bool(susp)

            def make(name):
                if name == "A":
                    return lambda: cfg_a(text)
                s = susp if TRIAGE_OF[name] else True
                f = cfg_b if FN_OF[name] == "b" else cfg_c
                return lambda: f(text, s)

            for name in CFGS:
                fn = make(name)
                t1 = time.time()
                try:
                    out = fn()
                    res = out[0] if isinstance(out, tuple) else out
                    pred = str(res.get("technique_id", "error")).strip()
                    if "error" in res and not pred:
                        pred = "error: parse"
                except Exception as e:
                    pred = f"error: {type(e).__name__}"
                lat[name].append(time.time() - t1)
                rows[name].append({"idx": int(i), "gt": gt, "pred": pred,
                                   "triage": bool(susp)})
            print("." if (i + 1) % 5 == 0 else "", end="", flush=True)

        print(f" xong {(time.time() - t0) / 60:.1f} phut  "
              f"(Triage cho qua {n_susp}/{len(df)} phien)")
        for name in CFGS:
            m = evaluate(rows[name])
            m.update({"rep": rep + 1, "cau_hinh": name,
                      "do_tre_tb": statistics.mean(lat[name]),
                      "do_tre_max": max(lat[name]), "rows": rows[name]})
            runs.append(m)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"gt_file": args.gt, "model": MODEL, "num_ctx": NUM_CTX,
                       "top_techniques": TOP_TECH, "pool": POOL,
                       "triage": args.triage, "cau_hinh": CFGS,
                       "repeats": args.repeats, "runs": runs}, f,
                      ensure_ascii=False, indent=2)

    # --------------------------- tong ket ---------------------------
    TEN = {"A": "A. Khong RAG, khong Triage",
           "B": "B. Triage + RAG phang (khong loc Tactic)",
           "C": "C. Triage + RAG phan cap (loc Tactic)",
           "B'": "B'. RAG phang, BO QUA Triage (tach thanh phan)",
           "C'": "C'. RAG phan cap, BO QUA Triage (tach thanh phan)"}
    print("\n" + "=" * 100)
    print(f"KET QUA TUNG LAN  (model={MODEL}, temperature=0, num_ctx={NUM_CTX})")
    print("=" * 100)
    print(f"{'lan':>4} {'cfg':>4} {'Precision':>10} {'Recall':>8} {'F1':>7} "
          f"{'Exact':>9} {'Family':>9} {'loi':>4} {'TP/FP/TN/FN':>14} {'tre TB (s)':>11}")
    for r in runs:
        cm = "{}/{}/{}/{}".format(r["tp"], r["fp"], r["tn"], r["fn"])
        print(f"{r['rep']:>4} {r['cau_hinh']:>4} {r['precision']:>10.3f} "
              f"{r['recall']:>8.3f} {r['f1']:>7.3f} "
              f"{r['acc_exact']:>8.1%} {r['acc_family']:>9.1%} {r['n_loi']:>4} "
              f"{cm:>14} {r['do_tre_tb']:>11.1f}")

    print("\n" + "=" * 100)
    print("TRUNG BINH VA KHOANG BIEN DONG QUA CAC LAN LAP")
    print("=" * 100)
    for name in CFGS:
        sub = [r for r in runs if r["cau_hinh"] == name]
        if not sub:
            continue
        def ms(k, pct=False):
            v = [r[k] for r in sub]
            a = statistics.mean(v)
            s = f"{a:.1%}" if pct else f"{a:.3f}"
            if len(v) > 1:
                lo = f"{min(v):.1%}" if pct else f"{min(v):.3f}"
                hi = f"{max(v):.1%}" if pct else f"{max(v):.3f}"
                return f"{s}  (tu {lo} den {hi})"
            return s
        print(f"\n--- {TEN[name]} ---")
        print(f"  Precision : {ms('precision')}")
        print(f"  Recall    : {ms('recall')}")
        print(f"  F1        : {ms('f1')}")
        print(f"  Exact     : {ms('acc_exact', True)}")
        print(f"  Family    : {ms('acc_family', True)}")
        print(f"  Loi LLM   : trung binh {statistics.mean([r['n_loi'] for r in sub]):.1f}"
              f"/{len(df)} phien")
        print(f"  Do tre    : {statistics.mean([r['do_tre_tb'] for r in sub]):.1f} s/phien "
              f"(cao nhat {max(r['do_tre_max'] for r in sub):.1f} s)")

    print("\nTechnique duoc chon, theo cau hinh (gop moi lan lap):")
    for name in CFGS:
        c = collections.Counter(x["pred"] for r in runs if r["cau_hinh"] == name
                                for x in r["rows"])
        print(f"  {name}: {dict(c.most_common(8))}")

    print("\n" + "=" * 100)
    print("CACH DOC KET QUA")
    print("=" * 100)
    print("  - B so C tra loi RQ2: hai cau hinh nay gio chi khac nhau o bo loc Tactic.")
    print("  - A so (B, C) tra loi RQ1: co RAG hon khong RAG bao nhieu.")
    print("  - Khoang bien dong qua cac lan lap KHONG phai khoang tin cay. Chenh lech")
    print("    nho hon khoang nay thi khong ket luan duoc gi, du trung binh co khac.")
    print("  - Neu C khong con hon B, phai ghi dung nhu vay: nghia la loi ich da bao")
    print("    cao o Muc 4.2 den tu mo hinh va tham so, khong tu phan cap.")
    print("\n[i] Con phai chay them --model llama3.1 de tach anh huong cua mo hinh,")
    print("    va chay tren ground_truth_v2_nohint.csv de tranh cau ket luan ro ri nhan.")
    print(f"[+] Da luu: {args.out}")


if __name__ == "__main__":
    main()
