# -*- coding: utf-8 -*-
"""
62_measure_rq1_per_event.py   (CO goi LLM - khoang 4 den 5 gio)
--------------------------------------------------------------------
GD5 - Buoc 32: TRA LOI NUA DO CHINH XAC CUA RQ1.

RQ1 trong de cuong: "Phan doan log theo cua so thoi gian (sliding-window
chunking) co cai thien do chinh xac anh xa MITRE ATT&CK so voi xu ly tung dong
log rieng le khong? Tiet kiem duoc bao nhieu chi phi / do tre?"

Nua chi phi da tra loi (Buoc 28): 145.727 luot goi so voi 300, ti le 486 lan.
Nua do chinh xac CHUA TUNG duoc do, vi cau hinh mang ten "baseline_per_event"
trong 14_run_baseline_comparison.py KHONG he xu ly tung su kien - no nhan cot
log_excerpt, tuc ban tom tat cua so (Buoc 28). File nay do that.

== BA QUYET DINH THIET KE, PHAT BIEU TRUOC KHI DO ==

(1) SO SANH CAI GI VOI CAI GI. Neu dung baseline KHONG RAG cho ca hai phia thi
    phep so vo nghia: cau hinh A tren bo v3 cho Family 0% (Buoc 26), nen
    per-event cung se ~0% va khong noi len dieu gi ve chunking. Do do phia
    per-event dung CUNG pipeline phan cap nhu C' (hierarchical_retrieve +
    rerank + grounded prompt + enforce_grounding), chi khac DON VI DAU VAO:
      - phia chunking : mot ban tom tat cua so 10 phut   (= C' o Buoc 26)
      - phia per-event: tung dong log rieng le
    Moi thu khac giu co dinh. Day la cach duy nhat de khac biet quy cho chunking.

(2) CAT BAO NHIEU SU KIEN MOI CUA SO. Cua so duong co trung vi 676 su kien
    (Buoc 28), chay du la ~12,3 gio. Lay EVENTS_PER_WINDOW = 10 su kien moi
    cua so, chon NGAU NHIEN voi hat giong 0 (khong lay 10 dong dau, vi dau cua
    so co the khong dai dien).
    HE QUA BAT BUOC GHI RO: per-event chi co 10 co hoi "no" thay vi 676, nen
    RECALL do duoc la CHAN DUOI, khong phai gia tri that. Script bao cao them
    ty le no tren tung su kien de nguoi doc tu ngoai suy: neu p la ty le mot
    su kien don le cho ra nhan khong-Uncertain, thi voi n su kien xac suat
    cua so no it nhat mot lan la 1-(1-p)^n, tang rat nhanh theo n.
    Ngoai suy do cung cho thay PRECISION cua per-event se SUP DO khi n lon,
    vi cua so am cung co nhieu co hoi no hon.

(3) LUAT TONG HOP tu nhan cua tung su kien len nhan cua cua so:
      - Bo cac su kien tra ve Uncertain / None.
      - Neu khong con su kien nao -> cua so la Uncertain.
      - Nguoc lai, cua so nhan NHAN XUAT HIEN NHIEU NHAT; hoa thi lay nhan
        xuat hien SOM NHAT theo thu tu thoi gian.
    Luat nay UU AI Recall cua per-event (chi can 1 trong 10 su kien no) va LAM
    HAI Precision cua no (cua so am cung chi can 1 su kien no la thanh bao dong
    sai). Day la lua chon co y: no cho per-event co hoi tot nhat o phia Recall,
    nen neu per-event VAN kem hon thi ket luan vung hon.

== TAP DANH GIA ==
90 cua so (30 duong / 60 am, giu ti le 1:2 cua bo v3) la TAP CON cua 150 cua so
da do o cac Buoc 26, 27, 29, 30 - lay mau phan tang hat giong 0 hai lan lien
tiep. Nho vay phia chunking KHONG phai chay lai: lay truc tiep tu
knowledge_base/step26_thu.json (cau hinh C'), va script tu kiem tra rang 90 chi
so phien deu co trong file do.

== TIEU CHI ==
RQ1 la cau hoi SO SANH, khong phai gia thuyet can bac bo. Phat bieu truoc:
  "Chunking duoc coi la cai thien do chinh xac neu Family Accuracy cap cua so
   cua phia chunking CAO HON phia per-event."
Bao cao ca hai chieu, ke ca khi per-event cao hon.

Cach chay (trong C:\\Du an\\project, Ollama dang chay). Chay lau, nen chay qua dem:
    python 62_measure_rq1_per_event.py > step32_rq1_per_event.txt
Thu truoc cho nhanh (9 cua so, ~25 phut):
    python 62_measure_rq1_per_event.py --windows 9 --out knowledge_base/step32_thu.json > step32_thu.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import random
import statistics
import sys
import time

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
import ollama

# Phai GIONG HOAN TOAN 59_build_homogeneous_eval.py, neu khong thi session_id
# se khong khop va script se dung lai.
C2_IP = "45.77.65.211"
WINDOW_MIN, STEP_MIN = 10, 10
MIN_EVENTS, MIN_SESSIONS = 5, 3
F_DST, F_SESS = 8, 22

EVENTS_PER_WINDOW = 10      # quyet dinh (2), dat ra truoc khi do
SEED = 0


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def du_sessions(rows):
    """Dem session rieng biet - de loc cua so giong script 59."""
    s = set()
    for raw in rows["raw_text"].astype(str):
        f = raw.split(",")
        if len(f) > F_SESS:
            s.add(f[F_SESS])
    return len(s)


def cat_cua_so(M):
    """Cat cua so KHONG chong lap theo src_ip, giong script 59."""
    W = pd.Timedelta(minutes=WINDOW_MIN)
    S = pd.Timedelta(minutes=STEP_MIN)
    out = {}
    for ip, g in M.groupby("src_ip"):
        g = g.sort_values("timestamp")
        t0, t1 = g["timestamp"].min(), g["timestamp"].max()
        w = t0
        while w <= t1:
            r = g[(g["timestamp"] >= w) & (g["timestamp"] < w + W)]
            if len(r) >= MIN_EVENTS and du_sessions(r) >= MIN_SESSIONS:
                out[f"{ip}_pan:traffic_w{w:%Y-%m-%d %H:%M}"] = r
            w += S
    return out


def tong_hop(preds):
    """Quyet dinh (3): bo Uncertain, lay nhan nhieu nhat, hoa thi lay som nhat."""
    co = [p for p in preds if p and p.strip().lower() not in ("uncertain", "none", "")
          and not p.lower().startswith("error")]
    if not co:
        return "Uncertain"
    c = collections.Counter(co)
    cao = max(c.values())
    for p in co:                      # thu tu thoi gian -> hoa thi som nhat
        if c[p] == cao:
            return p
    return co[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--benign", default="normalized_logs_benign_traffic.parquet")
    ap.add_argument("--c2", default="normalized_logs_c2_traffic.parquet")
    ap.add_argument("--chunked", default="knowledge_base/step26_thu.json")
    ap.add_argument("--sample", type=int, default=150, help="mau goc cua Buoc 26")
    ap.add_argument("--windows", type=int, default=90, help="tap con de do per-event")
    ap.add_argument("--events", type=int, default=EVENTS_PER_WINDOW)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step32_rq1_per_event.json")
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
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    ranker = gp._get_ranker()
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)

    # ---- lay mau: 150 (giong Buoc 26) roi lay tiep tap con args.windows ----
    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    def phan_tang(d, n):
        is_atk = d["technique_id"].astype(str).str.strip().str.lower() != "none"
        k = max(1, round(n * is_atk.mean()))
        return pd.concat([
            d[is_atk].sample(n=min(k, int(is_atk.sum())), random_state=SEED),
            d[~is_atk].sample(n=min(n - k, int((~is_atk).sum())), random_state=SEED),
        ]).sort_index()
    df150 = phan_tang(df, args.sample) if args.sample < len(df) else df
    sub = phan_tang(df150, args.windows) if args.windows < len(df150) else df150
    n_pos = sum(1 for i in sub.index
                if str(sub.at[i, "technique_id"]).strip().lower() != "none")
    print(f"[+] Tap con: {len(sub)} cua so ({n_pos} duong / {len(sub) - n_pos} am), "
          f"la TAP CON cua {len(df150)} cua so o Buoc 26")

    # ---- phia chunking: lay tu ket qua da co, khong chay lai ----
    with open(args.chunked, encoding="utf-8") as f:
        dc = json.load(f)
    rc = next((r for r in dc["runs"] if r["cau_hinh"] == "C'"), None)
    if rc is None:
        print(f"[!] DUNG LAI: khong tim thay cau hinh C' trong {args.chunked}.")
        return
    chunk = {r["idx"]: r for r in rc["rows"]}
    thieu = [int(i) for i in sub.index if int(i) not in chunk]
    if thieu:
        print(f"[!] DUNG LAI: {len(thieu)} chi so phien khong co trong {args.chunked} "
              f"(vi du {thieu[:5]}). Tap con khong phai tap con cua Buoc 26, nen "
              f"KHONG so sanh truc tiep duoc. Hay kiem tra lai --sample va --windows.")
        return
    print(f"[+] Phia chunking lay tu {args.chunked} (cau hinh C'), "
          f"da kiem tra du {len(sub)}/{len(sub)} chi so phien")

    # ---- dung lai cac dong log that cho tung cua so ----
    B = pd.read_parquet(args.benign)
    C = pd.read_parquet(args.c2)
    M = pd.concat([B, C], ignore_index=True).sort_values("timestamp")
    cua_so = cat_cua_so(M)
    print(f"[+] Da cat lai {len(cua_so)} cua so tu du lieu hop nhat")
    sid_thieu = [str(sub.at[i, "session_id"]) for i in sub.index
                 if str(sub.at[i, "session_id"]) not in cua_so]
    if sid_thieu:
        print(f"[!] DUNG LAI: {len(sid_thieu)} session_id khong dung lai duoc "
              f"(vi du {sid_thieu[:3]}). Hang so cat cua so da lech so voi script 59.")
        return
    print(f"[+] Da kiem tra: {len(sub)}/{len(sub)} session_id dung lai dung\n")

    print(f"[+] model={gp.LLM_MODEL}  temperature=0  num_ctx={gp.LLM_NUM_CTX}")
    print(f"[+] Per-event: {args.events} su kien moi cua so, chon ngau nhien hat "
          f"giong {SEED}, CUNG pipeline phan cap nhu C'")
    print(f"[+] Tong luot goi LLM du kien: {len(sub) * args.events}")
    print(f"[+] TIEU CHI: chunking cai thien neu Family cap CUA SO cao hon per-event\n")

    def mot_su_kien(text):
        ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                       reranker=ranker, rerank_pool_size=POOL)
        techs = ret["techniques"]
        prompt = gp.build_grounded_prompt(
            text, ret["tactics"], techs, hr.lookup_iocs_in_text(ioc, text),
            hr.hybrid_search(nist, text, top_k=2))
        r = llm.chat(model=gp.LLM_MODEL,
                     messages=[{"role": "user", "content": prompt}],
                     format="json",
                     options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
        res = gp.parse_llm_json(r["message"]["content"])
        if "error" not in res:
            res = gp.enforce_grounding(res, techs)
        return str(res.get("technique_id", "error")).strip()

    rows, t0, n_goi = [], time.time(), 0
    rnd = random.Random(SEED)
    for k, i in enumerate(sub.index, 1):
        sid = str(sub.at[i, "session_id"])
        gt = str(sub.at[i, "technique_id"]).strip()
        ev = cua_so[sid].sort_values("timestamp")
        lines = [str(x) for x in ev["raw_text"].astype(str)]
        chon = sorted(rnd.sample(range(len(lines)), min(args.events, len(lines))))
        preds = []
        for j in chon:
            try:
                preds.append(mot_su_kien(lines[j]))
            except Exception as e:
                preds.append(f"error: {type(e).__name__}")
            n_goi += 1
        pe = tong_hop(preds)
        rows.append({"idx": int(i), "session_id": sid, "gt": gt,
                     "n_su_kien_cua_so": len(lines), "n_lay": len(chon),
                     "pred_per_event": pe, "pred_tung_su_kien": preds,
                     "pred_chunking": chunk[int(i)]["pred"]})
        tb = (time.time() - t0) / n_goi
        print(f"[{k:>3}/{len(sub)}] {sid[:34]:<34} nhan={gt:<10} "
              f"per-event={pe:<12} chunking={chunk[int(i)]['pred']:<12} "
              f"({tb:.1f} s/luot, con ~{(len(sub) - k) * args.events * tb / 60:.0f} phut)",
              flush=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"gt_file": args.gt, "chunked_file": args.chunked,
                       "events_per_window": args.events, "seed": SEED,
                       "n_cua_so": len(sub), "rows": rows}, f,
                      ensure_ascii=False, indent=2)

    # --------------------------- tong ket ---------------------------
    def ho(p, g):
        return p.split(".")[0] == g.split(".")[0]

    def danh_gia(key):
        pos = [r for r in rows if r["gt"].lower() != "none"]
        neg = [r for r in rows if r["gt"].lower() == "none"]
        unc = lambda p: p.strip().lower() in ("uncertain", "none", "") or \
                        p.lower().startswith("error")
        tp = sum(1 for r in pos if not unc(r[key]))
        fn = len(pos) - tp
        fp = sum(1 for r in neg if not unc(r[key]))
        tn = len(neg) - fp
        ex = sum(1 for r in pos if r[key] == r["gt"])
        fam = sum(1 for r in pos if not unc(r[key]) and ho(r[key], r["gt"]))
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        return {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "n_pos": len(pos),
                "n_neg": len(neg), "exact": ex, "family": fam,
                "precision": pr, "recall": rc,
                "f1": (2 * pr * rc / (pr + rc)) if pr + rc else 0.0}

    A = danh_gia("pred_per_event")
    Bk = danh_gia("pred_chunking")
    print("\n" + "=" * 92)
    print(f"RQ1 - NUA DO CHINH XAC  ({len(rows)} cua so, {args.events} su kien/cua so)")
    print("=" * 92)
    print(f"{'don vi dau vao':>18} {'Exact':>12} {'Family':>12} {'Precision':>10} "
          f"{'Recall':>8} {'F1':>7} {'TP/FP/TN/FN':>14}")
    for ten, t in (("tung su kien", A), ("cua so (chunking)", Bk)):
        cm = "{}/{}/{}/{}".format(t["tp"], t["fp"], t["tn"], t["fn"])
        print(f"{ten:>18} {t['exact']:>4}/{t['n_pos']:<3} "
              f"{t['exact'] / max(t['n_pos'], 1):>5.1%} "
              f"{t['family']:>4}/{t['n_pos']:<3} "
              f"{t['family'] / max(t['n_pos'], 1):>5.1%} "
              f"{t['precision']:>10.3f} {t['recall']:>8.3f} {t['f1']:>7.3f} {cm:>14}")

    # ty le no tren tung su kien, de ngoai suy
    print("\n" + "=" * 92)
    print("TY LE 'NO' TREN TUNG SU KIEN - de ngoai suy khi khong cat bot")
    print("=" * 92)
    for ten, loc in (("cua so duong", lambda r: r["gt"].lower() != "none"),
                     ("cua so am", lambda r: r["gt"].lower() == "none")):
        sel = [r for r in rows if loc(r)]
        tong = sum(len(r["pred_tung_su_kien"]) for r in sel)
        no = sum(1 for r in sel for p in r["pred_tung_su_kien"]
                 if p.strip().lower() not in ("uncertain", "none", "")
                 and not p.lower().startswith("error"))
        p1 = no / tong if tong else 0
        print(f"  {ten:>14}: {no}/{tong} su kien cho nhan khong-Uncertain = {p1:.1%}")
        for n in (10, 100, 676):
            print(f"      neu lay {n:>3} su kien: xac suat cua so no it nhat 1 lan "
                  f"= {1 - (1 - p1) ** n:.1%}")

    print("\n" + "=" * 92)
    print("DOI CHIEU TIEU CHI")
    print("=" * 92)
    d = Bk["family"] > A["family"]
    print(f"  Family cap cua so: per-event {A['family']}/{A['n_pos']} so voi "
          f"chunking {Bk['family']}/{Bk['n_pos']}")
    print(f"  => Chunking cai thien do chinh xac: {'CO' if d else 'KHONG'}")
    print()
    print("  GIOI HAN BAT BUOC GHI KEM:")
    print(f"  (a) Chi lay {args.events} tren trung vi 676 su kien moi cua so duong, nen")
    print("      RECALL cua per-event la CHAN DUOI. Bang ty le no o tren cho thay neu")
    print("      lay du su kien thi ca cua so duong VA cua so am deu gan nhu chac chan")
    print("      se no, nen Recall tien ve 1 va Precision tien ve ty le lop duong.")
    print("  (b) Luat tong hop da chon theo huong UU AI per-event o phia Recall.")
    print("  (c) Chi phi: per-event ton gap "
          f"{args.events} lan so luot goi cho cung so cua so, va gap ~486 lan neu")
    print("      xu ly du moi su kien (Buoc 28).")
    print(f"\n[+] Da luu: {args.out}")


if __name__ == "__main__":
    main()
