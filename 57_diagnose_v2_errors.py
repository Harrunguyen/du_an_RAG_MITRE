# -*- coding: utf-8 -*-
"""
57_diagnose_v2_errors.py
--------------------------------------------------------------------
GD5 - Buoc 22: 3 LOI ResponseError O BUOC 21 LA SU CO KY THUAT HAY LA
KET QUA THAT?

Ket qua Buoc 21: tren tap Mordor, co so tri thuc v2 TRUY XUAT TOT HON v1
(co dap an trong danh sach 3/6 -> 4/6), nhung Family Accuracy lai GIAM
(16,7% -> 8,3%), va toan bo muc giam den tu 3 luot goi LLM bi
ResponseError. v1 khong loi luot nao.

Toi khong nhan mot ket qua that bai do loi cua chinh phep do, cung nhu
khong nhan mot ket qua thanh cong do loi cua phep do. Phai biet nguyen nhan.

THIEU SOT CUA SCRIPT 56 (loi cua toi): no chi luu type(e).__name__ nen mat
noi dung loi. File nay bu lai: bat va in TOAN VAN loi.

GIA THUYET: van ban v2 dai hon (them khoang 942 ky tu moi Technique) lam
prompt vuot LLM_NUM_CTX = 8192. Day la GIA THUYET, khong phai ket luan.
File nay do do dai prompt thuc te cua ca v1 va v2 de xac nhan hoac loai bo.

LUU Y: format_technique_candidates cat moi ung vien con DESC_SNIPPET_CHARS
= 400 ky tu, nen ve ly thuyet v2 khong lam prompt phong len nhieu. Neu do ra
dung nhu vay thi gia thuyet SAI va nguyen nhan nam o cho khac.

KHONG co tieu chi nghiem thu: day la phep do chan doan. Tieu chi quyet dinh
nhan/bo v2 da tuyen bo o Buoc 21 va KHONG duoc sua.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 57_diagnose_v2_errors.py > step22_v2_errors.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import sys
import traceback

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
    ap.add_argument("--gt", default="knowledge_base/ground_truth_mordor.csv")
    ap.add_argument("--pool", type=int, default=15)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step22_v2_errors.json")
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
    tac = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=emb))
    ioc = hr.CollectionIndex(client.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=emb))
    KB = {
        "v1": hr.CollectionIndex(client.get_collection("mitre_techniques",
                                                       embedding_function=emb)),
        "v2": hr.CollectionIndex(client.get_collection("mitre_techniques_v2",
                                                       embedding_function=emb)),
    }

    print(f"[+] LLM={gp.LLM_MODEL}  LLM_NUM_CTX={gp.LLM_NUM_CTX}  "
          f"DESC_SNIPPET_CHARS={gp.DESC_SNIPPET_CHARS}")
    print("[+] Phep do CHAN DOAN - khong co tieu chi nghiem thu\n")

    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)
    ranker = gp._get_ranker()
    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    atk = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]

    out = []
    for i in atk:
        text = df.at[i, "log_excerpt"]
        gt = df.at[i, "technique_id"].strip()
        sid = str(df.at[i, "session_id"])
        print("=" * 84)
        print(f"idx {i}  {sid}   nhan = {gt}")
        print(f"  do dai van ban log: {len(str(text))} ky tu")
        print("=" * 84)
        rec = {"idx": int(i), "session_id": sid, "gt": gt, "len_log": len(str(text))}

        for ver, tec in KB.items():
            ret = hr.hierarchical_retrieve(
                tac, tec, text, top_techniques=gp.TOP_TECHNIQUES,
                reranker=ranker, rerank_pool_size=args.pool)
            prompt = gp.build_grounded_prompt(
                text, ret["tactics"], ret["techniques"],
                hr.lookup_iocs_in_text(ioc, text),
                hr.hybrid_search(nist, text, top_k=2))
            # Uoc luong token: tieng Anh ~4 ky tu/token. Chi de so sanh
            # tuong doi giua v1 va v2, khong phai con so chinh xac.
            uoc_token = len(prompt) // 4
            print(f"  --- {ver} ---")
            print(f"    prompt: {len(prompt)} ky tu  (~{uoc_token} token, "
                  f"num_ctx = {gp.LLM_NUM_CTX})"
                  f"{'   <-- VUOT num_ctx' if uoc_token > gp.LLM_NUM_CTX else ''}")

            loi_text, pred = None, None
            try:
                resp = llm.chat(model=gp.LLM_MODEL,
                                messages=[{"role": "user", "content": prompt}],
                                format="json",
                                options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
                res = gp.parse_llm_json(resp["message"]["content"])
                if "error" not in res:
                    res = gp.enforce_grounding(res, ret["techniques"])
                pred = str(res.get("technique_id", "?")).strip()
                print(f"    LLM tra ve: {pred}")
            except Exception as e:
                loi_text = f"{type(e).__name__}: {e}"
                print(f"    LOI (toan van): {loi_text}")
                tb = traceback.format_exc().strip().splitlines()
                print(f"    dong cuoi traceback: {tb[-1] if tb else '-'}")

            # Thu lai voi num_ctx lon hon CHI DE CHAN DOAN nguyen nhan.
            # Day KHONG phai de xuat thay doi cau hinh - neu muon doi num_ctx
            # thi phai do rieng tren ca hai tap voi tieu chi dat ra truoc.
            loi_ctx = None
            if loi_text:
                try:
                    resp = llm.chat(model=gp.LLM_MODEL,
                                    messages=[{"role": "user", "content": prompt}],
                                    format="json",
                                    options={"temperature": 0, "num_ctx": 16384})
                    r2 = gp.parse_llm_json(resp["message"]["content"])
                    print(f"    thu lai voi num_ctx=16384: THANH CONG -> "
                          f"{str(r2.get('technique_id', '?')).strip()}")
                    loi_ctx = "het loi khi num_ctx=16384"
                except Exception as e2:
                    print(f"    thu lai voi num_ctx=16384: VAN LOI -> "
                          f"{type(e2).__name__}: {e2}")
                    loi_ctx = f"van loi: {type(e2).__name__}"

            rec[ver] = {"len_prompt": len(prompt), "uoc_token": uoc_token,
                        "pred": pred, "loi": loi_text, "thu_num_ctx_lon": loi_ctx}
        out.append(rec)
        print()

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("=" * 84)
    print("TONG KET")
    print("=" * 84)
    print(f"{'idx':>4} {'len log':>8} | {'prompt v1':>10} {'prompt v2':>10} {'chenh':>7} | "
          f"{'loi v1':>7} {'loi v2':>7}")
    for r in out:
        ch = r["v2"]["len_prompt"] - r["v1"]["len_prompt"]
        print(f"{r['idx']:>4} {r['len_log']:>8} | {r['v1']['len_prompt']:>10} "
              f"{r['v2']['len_prompt']:>10} {ch:>+7} | "
              f"{'CO' if r['v1']['loi'] else '-':>7} {'CO' if r['v2']['loi'] else '-':>7}")

    n_v2 = sum(1 for r in out if r["v2"]["loi"])
    n_fix = sum(1 for r in out if r["v2"].get("thu_num_ctx_lon") == "het loi khi num_ctx=16384")
    print(f"\n  Loi o v2: {n_v2}/{len(out)}   trong do het loi khi tang num_ctx: {n_fix}")
    print("\nCACH DOC KET QUA")
    print("  - Neu prompt v2 dai hon han va vuot num_ctx, va tang num_ctx thi het loi")
    print("    -> loi la SU CO KY THUAT cua phep do. Ket luan 'KHONG DAT' o Buoc 21")
    print("       bi nhiem ban, phai do lai voi cung tieu chi (KHONG doi tieu chi).")
    print("  - Neu prompt v2 khong dai hon dang ke, hoac tang num_ctx van loi")
    print("    -> gia thuyet cua toi SAI, nguyen nhan nam o cho khac, va ket luan")
    print("       'KHONG DAT' o Buoc 21 duoc giu nguyen cho den khi tim ra nguyen nhan.")
    print("\n[i] Du ket qua the nao, tieu chi o Buoc 21 KHONG doi: Family Accuracy phai")
    print("    TANG tren Mordor VA KHONG GIAM tren BOTS.")


if __name__ == "__main__":
    main()
