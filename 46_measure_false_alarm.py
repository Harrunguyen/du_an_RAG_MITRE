# -*- coding: utf-8 -*-
"""
46_measure_false_alarm.py
--------------------------------------------------------------------
GD5 - Buoc 11: DO TY LE BAO DONG GIA tren luu luong mang KHONG chua dau hieu C2.

Day la phep do tra loi cau hoi quan trong nhat con lai: he thong phan biet duoc
HANH VI, hay chi phan biet duoc LOAI LOG?

Cach lam:
  - Lay cac cua so 10 phut tu normalized_logs_benign_traffic.parquet (du lieu
    pan:traffic KHONG di den IP C2 45.77.65.211), dung dung cach nhom session_id
    ma 02_normalize_bots_v2.py da tao - giong het cach 12 phien tan cong duoc tao.
  - Sinh van ban tom tat bang DUNG ham build_summary cua 41_rebuild_attack_excerpts.py,
    nen hai lop co \u0111inh dang y het nhau. Khong con khac biet ve loai log, do dai
    hay cach dien dat.
  - Chay cau hinh C tren ca hai nhom trong CUNG mot lan chay.

KHONG GAN NHAN: BOTS v2 con cac kich ban tan cong khac, nen goi cac cua so nay la
"benign" se la bia nhan. Script khong ghi nhan nao vao chung. Ket qua duoc bao cao
dung nhu no la: "he thong bao co tan cong o X% so cua so luu luong KHONG chua dau
hieu C2 da biet, chua duoc kiem chung thu cong".

Cach doc ket qua:
  - Neu ty le bao dong o nhom chua kiem chung THAP va ty le phat hien o 12 phien
    tan cong CAO  -> he thong that su phan biet duoc hanh vi.
  - Neu ca hai deu CAO -> he thong chi dang noi "luu luong mang = dang ngo".
  - Neu ca hai deu THAP -> he thong khong phat hien duoc gi (trang thai hien nay,
    vi prompt Triage khong co tieu chi nao ve luu luong mang).

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 46_measure_false_alarm.py --n 100 > step11_false_alarm.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import glob
import importlib.util
import json
import logging
import time

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

GT_V2 = "knowledge_base/ground_truth_v2_nohint.csv"
BENIGN_PARQUET = "normalized_logs_benign_traffic.parquet"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bucket(n):
    if n < 10:
        return "1-9"
    if n < 50:
        return "10-49"
    if n < 120:
        return "50-119"
    if n < 400:
        return "120-399"
    return "400+"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100, help="so cua so chua kiem chung lay mau")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="knowledge_base/step11_false_alarm.json")
    ap.add_argument("--windows-csv", default="knowledge_base/unverified_traffic_windows.csv")
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)

    rb = _load("41_rebuild_attack_excerpts.py", "rebuild41")
    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = gp.hr

    print("=" * 70)
    print("CAU HINH")
    print("=" * 70)
    print(f"LLM={gp.LLM_MODEL}  num_ctx={gp.LLM_NUM_CTX}  TOP_TECHNIQUES={gp.TOP_TECHNIQUES}  "
          f"RERANK_POOL_SIZE={gp.RERANK_POOL_SIZE}")
    src = open("13_grounded_prompting.py", encoding="utf-8").read(200)
    print(f"Patch sap xep ung vien (Buoc 10): "
          f"{'DA ap dung' if 'STEP10_SORT_CANDIDATES_APPLIED' in src else 'CHUA ap dung'}")

    # ---------- 1. Cac cua so luu luong chua kiem chung ----------
    if BENIGN_PARQUET not in glob.glob("*.parquet"):
        print(f"\n[!] Khong tim thay {BENIGN_PARQUET} trong thu muc hien tai.")
        return
    df = pd.read_parquet(BENIGN_PARQUET)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    print(f"\n[+] {len(df)} dong pan:traffic khong chua IP C2")

    groups = [(sid, g.sort_values("timestamp")) for sid, g in df.groupby("session_id")]
    sizes = pd.Series([len(g) for _, g in groups])
    print(f"[+] {len(groups)} cua so 10 phut")
    print("    Phan bo so su kien moi cua so:")
    print(sizes.describe().to_string())
    print("    Theo nhom kich thuoc:")
    print(pd.Series([bucket(n) for n in sizes]).value_counts().to_string())

    rng = pd.Series(range(len(groups))).sample(n=min(args.n, len(groups)),
                                                random_state=args.seed).tolist()
    sample = [groups[i] for i in sorted(rng)]
    print(f"\n[+] Lay mau ngau nhien {len(sample)} cua so (seed={args.seed})")

    items = []
    for sid, g in sample:
        items.append({"id": sid, "nhom": "chua_kiem_chung", "n_events": len(g),
                      "text": rb.build_summary(g)})

    pd.DataFrame([{k: v for k, v in it.items()} for it in items]).to_csv(
        args.windows_csv, index=False, encoding="utf-8-sig")
    print(f"[+] Da luu danh sach cua so da lay mau: {args.windows_csv}")

    # ---------- 2. 12 phien tan cong, cung dinh dang van ban ----------
    gt = pd.read_csv(GT_V2, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    for i in gt.index:
        if gt.at[i, "technique_id"].strip().lower() != "none":
            items.append({"id": gt.at[i, "session_id"], "nhom": "tan_cong_da_biet",
                          "n_events": int(gt.at[i, "num_events"]),
                          "text": gt.at[i, "log_excerpt"]})
    n_atk = sum(1 for it in items if it["nhom"] == "tan_cong_da_biet")
    print(f"[+] Them {n_atk} phien tan cong da biet (van ban cung dinh dang)\n")

    print("Vi du van ban cua so chua kiem chung:")
    print("  " + items[0]["text"][:300])

    # ---------- 3. Chay cau hinh C ----------
    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    idx = {k: hr.CollectionIndex(client.get_collection(v, embedding_function=emb))
           for k, v in {"tac": "mitre_tactics", "tec": "mitre_techniques",
                        "ioc": "iocs", "nist": "nist_guidance"}.items()}

    print(f"\n[*] Dang chay cau hinh C tren {len(items)} cua so ", end="", flush=True)
    t0 = time.time()
    for it in items:
        try:
            res = gp.analyze_log(it["text"], idx["tac"], idx["tec"], idx["ioc"], idx["nist"])
            it["pred"] = str(res.get("technique_id", "error")).strip()
            it["triage_passed"] = len(res.get("_retrieved_techniques", []) or []) > 0
        except Exception as e:
            it["pred"] = f"error: {e}"
            it["triage_passed"] = None
        print(".", end="", flush=True)
    print(f" xong {(time.time() - t0) / 60:.1f} phut")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"seed": args.seed, "items": items}, f, ensure_ascii=False, indent=2)

    # ---------- 4. Bao cao ----------
    def is_err(p):
        return str(p).lower().startswith("error")

    def is_alarm(p):
        return not is_err(p) and str(p).strip().lower() not in ("none", "uncertain", "")

    print("\n" + "=" * 70)
    print("KET QUA")
    print("=" * 70)
    print(f"{'Nhom':>18} {'So cua so':>10} {'Bao tan cong':>13} {'Ty le':>8} "
          f"{'Triage cho qua':>15} {'Loi':>5}")
    for nhom in ("chua_kiem_chung", "tan_cong_da_biet"):
        sub = [it for it in items if it["nhom"] == nhom]
        ok = [it for it in sub if not is_err(it["pred"])]
        alarm = [it for it in ok if is_alarm(it["pred"])]
        tri = sum(1 for it in ok if it["triage_passed"])
        rate = f"{100 * len(alarm) / len(ok):.1f}%" if ok else "-"
        print(f"{nhom:>18} {len(sub):>10} {len(alarm):>13} {rate:>8} "
              f"{tri:>15} {len(sub) - len(ok):>5}")

    print("\nTy le bao tan cong o nhom chua kiem chung, theo kich thuoc cua so:")
    sub = [it for it in items if it["nhom"] == "chua_kiem_chung" and not is_err(it["pred"])]
    for b in ("1-9", "10-49", "50-119", "120-399", "400+"):
        g = [it for it in sub if bucket(it["n_events"]) == b]
        if g:
            a = sum(1 for it in g if is_alarm(it["pred"]))
            print(f"  {b:>8}: {a}/{len(g)} ({100 * a / len(g):.0f}%)")

    print("\nTechnique duoc chon o nhom chua kiem chung:")
    print("  " + str(dict(collections.Counter(
        it["pred"] for it in sub if is_alarm(it["pred"])))))
    print("Technique duoc chon o nhom tan cong da biet:")
    print("  " + str(dict(collections.Counter(
        it["pred"] for it in items if it["nhom"] == "tan_cong_da_biet"))))

    print("\nNam cua so chua kiem chung BI BAO tan cong (de ban tu doc va danh gia):")
    k = 0
    for it in sub:
        if is_alarm(it["pred"]) and k < 5:
            print(f"\n  [{it['pred']}] {it['id']}  ({it['n_events']} su kien)")
            print(f"  {it['text'][:400]}")
            k += 1
    if k == 0:
        print("  (khong co cua so nao bi bao tan cong)")

    print(f"\n[+] Da luu chi tiet: {args.out}")
    print("[!] LUU Y: cac cua so o nhom 'chua_kiem_chung' KHONG duoc gan nhan. Chung chi")
    print("    la luu luong khong di den IP C2 da biet; BOTS v2 con cac kich ban tan cong")
    print("    khac, nen mot so cua so o day co the thuc su chua hanh vi doc hai.")
    print("[i] Hay gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
