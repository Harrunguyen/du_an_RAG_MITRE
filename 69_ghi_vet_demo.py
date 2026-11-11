# -*- coding: utf-8 -*-
"""
69_ghi_vet_demo.py  --  Ghi lai VET DAY DU cua pipeline tren vai cua so that,
de dung lam demo phat lai (khong phai mo phong).

Moi cua so duoc chay qua HAI cau hinh, lap nhieu lan:
    B'  RAG phang    : hybrid_search tren toan kho, rerank, KHONG loc Tactic
    C'  RAG phan cap : hierarchical_retrieve (loc Tactic truoc), rerank
Ca hai BO QUA cong Triage o khau anh xa, dung quy uoc cua Muc 5.3; quyet dinh
that cua cong Triage van duoc goi va ghi lai rieng de demo neu ra duoc.

Moi luot ghi lai: log dau vao, quyet dinh Triage, danh sach Tactic ung vien
(C'), tam ung vien Technique kem diem, prompt gui cho mo hinh, van ban mo hinh
tra ve nguyen trang, JSON sau khi phan tich, JSON sau enforce_grounding, va do
tre. Lap nhieu lan de do duoc bien dao dong giua cac lan chay (Muc 7.6).

Cach chay (can Ollama dang bat):
    python 69_ghi_vet_demo.py
    python 69_ghi_vet_demo.py --idx 2,4,5,54 --repeats 3

Ket qua: knowledge_base/step38_vet_demo.json  (ghi dan sau moi luot, nen dung
giua duong van con du lieu). KHONG ghi de tep nao khac.
"""
import argparse
import importlib.util
import json
import os
import platform
import sys
import time
import traceback

CHROMA_DB_DIR = "./chroma_db"
EMBEDDING_MODEL = "nomic-embed-text"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def goi_phien_ban():
    """Ghi lai phien ban thu vien - bao cao dang thieu phan nay o Chuong 3."""
    ra = {"python": sys.version.split()[0], "he_dieu_hanh": platform.platform(),
          "may": platform.machine(), "so_cpu": os.cpu_count()}
    for ten in ("chromadb", "ollama", "rank_bm25", "flashrank", "pandas", "numpy"):
        try:
            m = __import__(ten)
            ra[ten] = getattr(m, "__version__", "khong ro")
        except Exception:
            ra[ten] = "khong cai"
    return ra


def gon_ung_vien(items, loai):
    """Giu dung cac truong can cho demo, bo document dai."""
    ra = []
    for r in items:
        md = r.get("metadata", {})
        ra.append({
            "ma": md.get("technique_id") if loai == "technique" else md.get("tactic_id"),
            "ten": md.get("technique_name") if loai == "technique" else md.get("tactic_name"),
            "shortname": md.get("shortname"),
            "diem_tong": round(float(r.get("score", 0)), 4),
            "diem_vector": round(float(r.get("vector_score", 0)), 4),
            "diem_bm25": round(float(r.get("bm25_score", 0)), 4),
            "diem_rerank": (round(float(r["rerank_score"]), 4)
                            if "rerank_score" in r else None),
            "mo_ta_dau": str(r.get("document", ""))[:220],
        })
    return ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--out", default="knowledge_base/step38_vet_demo.json")
    ap.add_argument("--idx", default="2,4,5,54",
                    help="Chi so cua so trong tep Ground Truth, cach nhau bang dau phay. "
                         "Mac dinh: 2 va 5 (lech giua cac lan chay), 4 (phan cap dung, "
                         "phang do du), 54 (lanh tinh bi gan nhan).")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--top-techniques", type=int, default=8)
    ap.add_argument("--pool", type=int, default=15)
    args = ap.parse_args()

    import chromadb
    import ollama
    import pandas as pd
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
    gp = _load("13_grounded_prompting.py", "grounded_prompting")

    MODEL, NUM_CTX = gp.LLM_MODEL, 8192
    TOP, POOL = args.top_techniques, args.pool

    emb = OllamaEmbeddingFunction(url=f"{gp.OLLAMA_URL}/api/embeddings",
                                  model_name=EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)
    ranker = gp._get_ranker()
    OPTS = {"temperature": 0, "num_ctx": NUM_CTX}

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    chi_so = [int(x) for x in args.idx.split(",") if x.strip()]

    kq = {"ghi_luc": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
          "gt_file": args.gt, "model": MODEL, "temperature": 0, "num_ctx": NUM_CTX,
          "embedding": EMBEDDING_MODEL, "top_techniques": TOP, "pool": POOL,
          "repeats": args.repeats, "moi_truong": goi_phien_ban(),
          "ghi_chu": ("Vet that, khong phai mo phong. Moi luot la mot lan goi mo hinh "
                      "co that; cac luot lap cho thay bien dao dong giua cac lan chay."),
          "cua_so": []}

    def luu():
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=2)

    print(f"[+] Mo hinh    : {MODEL}  temperature=0  num_ctx={NUM_CTX}")
    print(f"[+] Cua so     : {chi_so}   lap {args.repeats} lan moi cau hinh")
    print(f"[+] Ghi ra     : {args.out}")
    print(f"[!] Uoc tinh   : {len(chi_so) * args.repeats * 2} luot goi anh xa "
          f"+ {len(chi_so) * args.repeats} luot goi Triage\n")

    for i in chi_so:
        if i not in df.index:
            print(f"[!] Bo qua idx {i}: khong co trong tep Ground Truth")
            continue
        text = str(df.at[i, "log_excerpt"])
        gt = str(df.at[i, "technique_id"]).strip()
        ban_ghi = {"idx": i,
                   "session_id": str(df.at[i, "session_id"]),
                   "scenario": str(df.at[i, "scenario"]),
                   "num_events": str(df.at[i, "num_events"]),
                   "src_ip": str(df.at[i, "src_ip"]),
                   "dst_ip": str(df.at[i, "dst_ip"]),
                   "tactic_that": str(df.at[i, "tactic"]),
                   "nhan_that": gt,
                   "ghi_chu_nhan": str(df.at[i, "notes"]),
                   "log": text,
                   "so_ky_tu_log": len(text),
                   "luot": []}
        kq["cua_so"].append(ban_ghi)
        print(f"[*] idx {i}  nhan that = {gt}  ({len(text)} ky tu log)")

        for rep in range(1, args.repeats + 1):
            t0 = time.time()
            try:
                triage = bool(gp.run_triage_check(text))
            except Exception as e:
                triage = None
                print(f"      Triage loi: {type(e).__name__}")
            print(f"    lan {rep}: Triage cho qua = {triage}"
                  f"  ({time.time() - t0:.1f}s)")

            for ten in ("B'", "C'"):
                t1 = time.time()
                vet = {"lan": rep, "cau_hinh": ten, "triage_cho_qua": triage}
                try:
                    if ten == "B'":
                        cands = hr.hybrid_search(tec, text, top_k=POOL)
                        techs = hr.rerank_candidates(text, cands, ranker, TOP)
                        tactics = []
                        vet["do_sau_thu"] = "30 (mac dinh khi khong co filter_fn)"
                    else:
                        ret = hr.hierarchical_retrieve(
                            tac, tec, text, top_techniques=TOP,
                            reranker=ranker, rerank_pool_size=POOL)
                        techs, tactics = ret["techniques"], ret["tactics"]
                        vet["do_sau_thu"] = "697 (toan kho, vi co filter_fn)"
                    iocs = hr.lookup_iocs_in_text(ioc, text)
                    nist_r = hr.hybrid_search(nist, text, top_k=2)
                    prompt = gp.build_grounded_prompt(text, tactics, techs, iocs, nist_r)

                    vet["tactic_ung_vien"] = gon_ung_vien(tactics, "tactic")
                    vet["technique_ung_vien"] = gon_ung_vien(techs, "technique")
                    vet["so_ioc_khop"] = len(iocs)
                    vet["prompt"] = prompt
                    vet["so_ky_tu_prompt"] = len(prompt)

                    r = llm.chat(model=MODEL,
                                 messages=[{"role": "user", "content": prompt}],
                                 format="json", options=OPTS)
                    tho = r["message"]["content"]
                    vet["mo_hinh_tra_ve_nguyen_trang"] = tho
                    doc = gp.parse_llm_json(tho)
                    vet["sau_khi_phan_tich"] = doc
                    sau = gp.enforce_grounding(dict(doc), techs) if "error" not in doc else doc
                    vet["sau_enforce_grounding"] = sau
                    vet["du_doan"] = str(sau.get("technique_id", "error")).strip()
                    vet["bi_ghi_de"] = (str(doc.get("technique_id", "")).strip()
                                        != vet["du_doan"])
                except Exception as e:
                    vet["du_doan"] = f"error: {type(e).__name__}"
                    vet["loi"] = traceback.format_exc()[-800:]
                vet["do_tre_giay"] = round(time.time() - t1, 2)
                ban_ghi["luot"].append(vet)
                print(f"        {ten:3s} -> {vet['du_doan']:<14s}"
                      f" ({vet['do_tre_giay']}s)")
                luu()

        print()

    luu()
    print(f"[+] Da ghi {args.out}")
    print("[+] Gui tep nay cho Claude de dung lam demo phat lai.")


if __name__ == "__main__":
    main()
