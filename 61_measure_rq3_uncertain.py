# -*- coding: utf-8 -*-
"""
61_measure_rq3_uncertain.py   (CO goi LLM - khoang 82 phut)
--------------------------------------------------------------------
GD5 - Buoc 30: TRA LOI RQ3.

RQ3 trong de cuong: "Co che 'tra loi Uncertain khi thieu bang chung' co cai
thien Faithfulness ma khong lam giam qua nhieu Coverage/Recall khong?"

Cho den truoc buoc nay, RQ3 CHUA TUNG duoc do. De tai co san co che, va co ty
le Uncertain nhu san pham phu cua cac phep do khac, nhung chua bao gio co phep
so CO / KHONG co che, va Faithfulness thi chua bao gio duoc do.

== CO CHE GOM DUNG HAI THANH PHAN (doc tu 13_grounded_prompting.py) ==
  (1) Quy tac 2 trong prompt: "Neu KHONG co ung vien nao thuc su phu hop/du tin
      cay, tra ve technique_id = 'Uncertain' ... KHONG duoc doan mo."
      Kem quy tac 4 cho phep gia tri "Uncertain".
  (2) Ham enforce_grounding: ghi de thanh "Uncertain" khi LLM chon mot ID KHONG
      nam trong danh sach ung vien da truy xuat.
Hai bien the:
  co_coche   : prompt nguyen trang + enforce_grounding   (= cau hinh C' o Buoc 26)
  khong_coche: bo quy tac 2, bo cho phep "Uncertain" o quy tac 4, va KHONG goi
               enforce_grounding.
Script tu KIEM TRA rang hai doan van ban can bo thuc su co trong prompt; neu
khong khop thi DUNG NGAY thay vi chay tiep voi mot prompt khong nhu mo ta.

== FAITHFULNESS DO NHU THE NAO - VA VI SAO PHEP DO NAY KHONG PHAI XAP XI ==
Quy tac 3 cua prompt yeu cau: "'evidence' phai la 1 doan trich NGUYEN VAN (duoi
200 ky tu) TU CHINH 'DOAN LOG CAN PHAN TICH'". Vay tinh nguyen van cua truong
evidence la DUNG dieu ma chinh he thong tu cam ket, nen kiem tra no la phep do
Faithfulness truc tiep, khong phai mot dai luong thay the.
Ba chi so, tu nghiem ngat den long:
  nguyen_van   : evidence (sau khi chuan hoa khoang trang) la mot chuoi con cua
                 log. Day la chi so chinh.
  so_lieu_bia  : so token dang SO hoac dia chi IP xuat hien trong evidence nhung
                 KHONG co trong log. Mot con so bi bia la bang chung khong the
                 bien minh - day la dang vi pham nang nhat.
  ty_le_token  : ty le token cua evidence co mat trong log (bo token 1 ky tu).
Cac cau tra loi "Uncertain" KHONG duoc tinh vao Faithfulness, vi chung khong
dua ra bang chung nao de kiem tra. Dem rieng.

== COVERAGE ==
  coverage = ty le cua so KHONG tra ve Uncertain. Tinh rieng cho lop duong va
  toan bo mau, vi hai con so nay mang y nghia khac nhau: tren lop duong,
  Uncertain la bo sot; tren lop am, Uncertain la hanh vi DUNG.

== TIEU CHI NGHIEM THU - DAT RA TRUOC KHI CHAY ==
  Co che duoc coi la CHINH DANG chi khi:
    (1) Faithfulness (chi so nguyen_van) TANG khi bat co che, VA
    (2) Family Accuracy KHONG GIAM.
  Ly do chon (2) thay cho "Coverage khong giam": Coverage giam la MUC DICH cua
  co che - no danh doi do phu de lay do tin cay. Dieu khong duoc phep la lam
  giam so cau tra lori DUNG. Neu Coverage giam ma Family van giu, nghia la co
  che chi bo di cac cau tra loi sai - do la danh doi co loi.
  Neu khong dat, bao cao dung nhu vay.

Dung DUNG 150 cua so cua Buoc 26, 27 va 29 (hat giong 0), sao lai nguyen doan
ma lay mau trong 58_fair_baseline_comparison.py.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 61_measure_rq3_uncertain.py > step30_rq3.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import re
import sys
import time

import chromadb
import ollama
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

# Hai doan can bo khoi prompt cho bien the khong_coche. Script tu kiem tra.
RULE2_GOC = ('2. Neu KHONG co ung vien nao thuc su phu hop/du tin cay, '
             'tra ve technique_id = "Uncertain"\n'
             '   va giai thich ly do trong "rationale". KHONG duoc doan mo.')
RULE2_MOI = ('2. Hay chon ung vien PHU HOP NHAT trong danh sach. BAT BUOC phai '
             'dua ra mot\n   technique_id cu the lay tu danh sach ung vien.')
RULE4_GOC = ',\n     hoac chuoi "Uncertain". TUYET DOI'
RULE4_MOI = '. TUYET DOI'

RE_SO = re.compile(r"\d{1,3}(?:\.\d{1,3}){3}|\d+")
RE_TOKEN = re.compile(r"[a-z0-9]{2,}|\d{1,3}(?:\.\d{1,3}){3}")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def chuan_hoa(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def do_faithfulness(evidence, log_text):
    """Ba chi so, tu nghiem ngat den long. Tra ve None neu khong co evidence."""
    ev = chuan_hoa(evidence)
    if not ev:
        return None
    lg = chuan_hoa(log_text)
    so_ev = set(RE_SO.findall(ev))
    so_bia = sorted(s for s in so_ev if s not in lg)
    tok = [t for t in RE_TOKEN.findall(ev)]
    co = sum(1 for t in tok if t in lg)
    return {"nguyen_van": ev in lg,
            "so_lieu_bia": so_bia,
            "n_so_lieu_bia": len(so_bia),
            "ty_le_token": (co / len(tok)) if tok else None,
            "do_dai_evidence": len(ev)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--sample", type=int, default=150)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--pool", type=int, default=None)
    ap.add_argument("--out", default="knowledge_base/step30_rq3.json")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    logging.getLogger("httpx").setLevel(logging.WARNING)

    hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    TOP_TECH = gp.TOP_TECHNIQUES
    POOL = args.pool or gp.RERANK_POOL_SIZE

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    ranker = gp._get_ranker()
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    if args.sample and args.sample < len(df):
        is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
        k_atk = max(1, round(args.sample * is_atk.mean()))
        part = [df[is_atk].sample(n=min(k_atk, int(is_atk.sum())), random_state=0),
                df[~is_atk].sample(n=min(args.sample - k_atk, int((~is_atk).sum())),
                                   random_state=0)]
        df = pd.concat(part).sort_index()
    n_atk = sum(1 for i in df.index
                if str(df.at[i, "technique_id"]).strip().lower() != "none")

    print(f"[+] Ground Truth : {args.gt}")
    print(f"[+] Mau          : {len(df)} cua so, {n_atk} duong (hat giong 0, "
          f"giong Buoc 26, 27, 29)")
    print(f"[+] model={gp.LLM_MODEL}  temperature=0  num_ctx={gp.LLM_NUM_CTX}  "
          f"ung vien={TOP_TECH} (pool {POOL})")
    print(f"[+] TIEU CHI DAT TRUOC: Faithfulness (nguyen_van) TANG khi bat co che "
          f"VA Family Accuracy KHONG GIAM\n")

    # --- kiem tra hai doan can bo thuc su co trong prompt ---
    ret0 = hr.hierarchical_retrieve(tac, tec, str(df.at[df.index[0], "log_excerpt"]),
                                    top_techniques=TOP_TECH, reranker=ranker,
                                    rerank_pool_size=POOL)
    p0 = gp.build_grounded_prompt(str(df.at[df.index[0], "log_excerpt"]),
                                  ret0["tactics"], ret0["techniques"], [], [])
    for ten, s in (("quy tac 2", RULE2_GOC), ("phan cho phep Uncertain o quy tac 4", RULE4_GOC)):
        if s not in p0:
            print(f"[!] DUNG LAI: khong tim thay {ten} trong prompt. Prompt da doi "
                  f"so voi luc viet script nay, nen bien the 'khong co che' se KHONG "
                  f"dung nhu mo ta. Hay sua lai hang so trong file nay truoc khi chay.")
            return
    print("[+] Da kiem tra: hai doan can bo deu co trong prompt nguyen trang\n")

    def chay(bat_coche, text, gt):
        ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                       reranker=ranker, rerank_pool_size=POOL)
        techs = ret["techniques"]
        prompt = gp.build_grounded_prompt(
            text, ret["tactics"], techs, hr.lookup_iocs_in_text(ioc, text),
            hr.hybrid_search(nist, text, top_k=2))
        if not bat_coche:
            prompt = prompt.replace(RULE2_GOC, RULE2_MOI).replace(RULE4_GOC, RULE4_MOI)
        r = llm.chat(model=gp.LLM_MODEL,
                     messages=[{"role": "user", "content": prompt}],
                     format="json",
                     options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
        res = gp.parse_llm_json(r["message"]["content"])
        ghi_de = False
        if bat_coche and "error" not in res:
            truoc = str(res.get("technique_id", "")).strip()
            res = gp.enforce_grounding(res, techs)
            ghi_de = "_grounding_override" in res or \
                     str(res.get("technique_id", "")).strip() != truoc
        return res, ghi_de

    ket_qua = {}
    for bat in (True, False):
        ten = "co_coche" if bat else "khong_coche"
        rows, t0 = [], time.time()
        print(f"[*] Bien the {ten:>12} ", end="", flush=True)
        for i in df.index:
            text = str(df.at[i, "log_excerpt"])
            gt = str(df.at[i, "technique_id"]).strip()
            try:
                res, ghi_de = chay(bat, text, gt)
                pred = str(res.get("technique_id", "error")).strip() or "error: rong"
                ev = res.get("evidence", "")
            except Exception as e:
                pred, ev, ghi_de = f"error: {type(e).__name__}", "", False
            la_unc = pred.strip().lower() in ("uncertain", "none", "")
            fa = None if la_unc else do_faithfulness(ev, text)
            rows.append({"idx": int(i), "gt": gt, "pred": pred,
                         "la_uncertain": la_unc, "bi_ghi_de": bool(ghi_de),
                         "evidence": str(ev)[:300], "faithfulness": fa})
            print("." if (i + 1) % 5 == 0 else "", end="", flush=True)
        print(f" xong {(time.time() - t0) / 60:.1f} phut")
        ket_qua[ten] = rows
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"gt_file": args.gt, "sample": args.sample,
                       "model": gp.LLM_MODEL, "bien_the": ket_qua},
                      f, ensure_ascii=False, indent=2)

    # ----------------------------- tong ket -----------------------------
    def thong_ke(rows):
        loi = [r for r in rows if r["pred"].lower().startswith("error")]
        ok = [r for r in rows if not r["pred"].lower().startswith("error")]
        pos = [r for r in ok if r["gt"].strip().lower() != "none"]
        neg = [r for r in ok if r["gt"].strip().lower() == "none"]
        unc_pos = sum(1 for r in pos if r["la_uncertain"])
        unc_neg = sum(1 for r in neg if r["la_uncertain"])
        fam = sum(1 for r in pos if not r["la_uncertain"]
                  and r["pred"].split(".")[0] == r["gt"].split(".")[0])
        ex = sum(1 for r in pos if r["pred"] == r["gt"])
        co_ev = [r for r in ok if r["faithfulness"]]
        ngv = sum(1 for r in co_ev if r["faithfulness"]["nguyen_van"])
        bia = sum(1 for r in co_ev if r["faithfulness"]["n_so_lieu_bia"] > 0)
        tyle = [r["faithfulness"]["ty_le_token"] for r in co_ev
                if r["faithfulness"]["ty_le_token"] is not None]
        return {"n": len(rows), "n_loi": len(loi), "n_pos": len(pos), "n_neg": len(neg),
                "unc_pos": unc_pos, "unc_neg": unc_neg, "exact": ex, "family": fam,
                "n_co_evidence": len(co_ev), "nguyen_van": ngv, "co_so_bia": bia,
                "ty_le_token_tb": (sum(tyle) / len(tyle)) if tyle else None,
                "n_ghi_de": sum(1 for r in ok if r["bi_ghi_de"])}

    T = {k: thong_ke(v) for k, v in ket_qua.items()}
    print("\n" + "=" * 86)
    print("KET QUA RQ3")
    print("=" * 86)
    for ten, t in T.items():
        print(f"\n--- {ten} ---")
        print(f"  Coverage tren lop DUONG : {t['n_pos'] - t['unc_pos']}/{t['n_pos']} = "
              f"{(t['n_pos'] - t['unc_pos']) / max(t['n_pos'], 1):.1%}  "
              f"(Uncertain {t['unc_pos']})")
        print(f"  Uncertain tren lop AM   : {t['unc_neg']}/{t['n_neg']} = "
              f"{t['unc_neg'] / max(t['n_neg'], 1):.1%}  (o lop am, Uncertain la DUNG)")
        print(f"  Exact / Family tren duong: {t['exact']}/{t['n_pos']} / "
              f"{t['family']}/{t['n_pos']}")
        print(f"  FAITHFULNESS tren {t['n_co_evidence']} cau tra loi co evidence:")
        print(f"     evidence nguyen van   : {t['nguyen_van']}/{t['n_co_evidence']} = "
              f"{t['nguyen_van'] / max(t['n_co_evidence'], 1):.1%}")
        print(f"     co so lieu BIA        : {t['co_so_bia']}/{t['n_co_evidence']} = "
              f"{t['co_so_bia'] / max(t['n_co_evidence'], 1):.1%}")
        print(f"     ty le token khop TB   : "
              f"{t['ty_le_token_tb']:.3f}" if t['ty_le_token_tb'] is not None else "-")
        print(f"  enforce_grounding ghi de : {t['n_ghi_de']} lan")
        print(f"  Loi LLM                 : {t['n_loi']}")

    print("\n" + "=" * 86)
    print("DOI CHIEU VOI TIEU CHI DAT RA TRUOC KHI CHAY")
    print("=" * 86)
    a, b = T.get("co_coche"), T.get("khong_coche")
    if not (a and b):
        print("  [!] Thieu mot bien the.")
        return
    f_a = a["nguyen_van"] / max(a["n_co_evidence"], 1)
    f_b = b["nguyen_van"] / max(b["n_co_evidence"], 1)
    d1 = f_a > f_b
    d2 = a["family"] >= b["family"]
    print(f"  (1) Faithfulness TANG khi bat co che : {'DAT' if d1 else 'KHONG DAT'}  "
          f"({f_b:.1%} -> {f_a:.1%})")
    print(f"  (2) Family Accuracy KHONG GIAM       : {'DAT' if d2 else 'KHONG DAT'}  "
          f"({b['family']}/{b['n_pos']} -> {a['family']}/{a['n_pos']})")
    print(f"\n  KET LUAN: {'DAT - co che chinh dang' if (d1 and d2) else 'KHONG DAT'}")
    print(f"\n  Danh doi do phu: Coverage tren lop duong "
          f"{(b['n_pos'] - b['unc_pos']) / max(b['n_pos'], 1):.1%} -> "
          f"{(a['n_pos'] - a['unc_pos']) / max(a['n_pos'], 1):.1%}")
    print("  Neu Coverage giam ma Family khong giam, co che chi bo di cac cau tra loi")
    print("  SAI - do la danh doi co loi. Neu Family cung giam theo, co che dang bo ca")
    print("  cau tra loi dung, va phai bao cao dung nhu vay.")

    print("\nTechnique duoc chon, theo bien the:")
    for ten, rows in ket_qua.items():
        c = collections.Counter(r["pred"] for r in rows)
        print(f"  {ten:>12}: {dict(c.most_common(8))}")
    print(f"\n[+] Da luu chi tiet (ke ca evidence tung phien): {args.out}")


if __name__ == "__main__":
    main()
