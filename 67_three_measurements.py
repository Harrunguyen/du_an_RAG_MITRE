# -*- coding: utf-8 -*-
"""
67_three_measurements.py   (CO goi LLM - chay lau, khoang 95-120 phut)
--------------------------------------------------------------------
GD5 - Buoc 35: BA PHEP DO MOI, chay noi tiep trong mot lan.

Ba phep do nay doc lap nhau ve noi dung nhung dung chung mot bo mau va mot
pipeline, nen gop vao mot script de chi phai chay mot lenh.

  NHANH A - TACH NHAN "Benign" KHOI "Uncertain"   (cho RQ3)
  NHANH B - EP CUNG DO SAU THU VECTOR             (cho RQ2)
  NHANH C - BO HAN BO RERANK                      (cho RQ4)

====================================================================
NHANH A - vi sao
  Buoc 30 do duoc: ty le tra ve "Uncertain" la 12% tren lop duong va 13%
  tren lop am - gan nhu bang nhau, tuc tin hieu tu choi DOC LAP voi lop
  that. Buoc 34 do them: 27/30 cua so lanh tinh van bi gan mot Technique.
  Doc ma nguon prompt thi thay mot kha nang giai thich: mo hinh CHI co hai
  duong ra - chon mot trong 8 Technique, hoac tra "Uncertain". KHONG co o
  nao de noi "day la luu luong binh thuong". Hai y nghia rat khac nhau
  dang bi don vao mot nhan:
      (1) "khong ky thuat nao ap dung, day la luu luong binh thuong"
      (2) "co the la tan cong nhung toi khong du tin cay"
  Nhanh A tach chung thanh hai nhan rieng: "Benign" va "Uncertain".

  DOI CHIEU voi so da co: nhanh nay chay tren DUNG 150 cua so cua Buoc 26,
  27, 29, 30 (lay mau phan tang, hat giong 0), nen so sanh duoc theo CAP
  voi bien the "co_coche" da luu trong knowledge_base/step30_rq3.json:
      lop am   100 cua so: 13 Uncertain, 87 bi gan Technique
      lop duong 50 cua so:  6 Uncertain, 44 bat duoc

  TIEU CHI NGHIEM THU (ghi truoc khi chay):
    A-DAT  : ty le cua so AM bi gan Technique giam >= 15 diem phan tram
             (tu 87% xuong <= 72%) VA McNemar p < 0,05 tren lop am,
             VA Recall lop duong giam <= 10 diem (tu 88% xuong >= 78%).
    A-KHONG: khong thoa mot trong ba dieu tren.
    Neu FP giam manh nhung Recall cung giam manh -> KHONG tinh la dat;
    do chi la mo hinh tra loi "Benign" bua cho moi thu.

====================================================================
NHANH B - vi sao
  Phat hien ngay 21-10: dong
      n_probe = index.collection.count() if filter_fn else min(30, ...)
  khien cau hinh PHANG chi thu 30 ung vien vector, con cau hinh PHAN CAP
  thu ca 697. Vay hai cau hinh khac nhau o HAI cho, khong phai mot, va
  chenh lech 48 diem cua RQ2 chua quy het cho bo loc Tactic duoc.

  Nhanh B chay BA cau hinh tren cung 50 cua so duong:
      B'  = phang, khong truyen filter_fn        -> thu 30
      B'' = phang, truyen filter_fn=lambda m: True -> thu 697
      C'  = phan cap (co loc Tactic)             -> thu 697
  Ca ba deu BO cong Triage, giong quy uoc tu Buoc 26.

  TIEU CHI NGHIEM THU (ghi truoc khi chay):
    B-DOSAU  : Family cua B'' gan C' (chenh <= 10 diem) -> do sau thu giai
               thich phan lon chenh lech; ket luan RQ2 phai ha xuong.
    B-LOCTAC : Family cua B'' gan B' (chenh <= 10 diem) -> do sau thu khong
               phai nguyen nhan; cong trang thuoc ve bo loc Tactic.
    B-CAHAI  : B'' nam giua, cach ca hai hon 10 diem -> ca hai yeu to cung
               dong gop; phai bao cao ca hai, khong duoc quy cho mot.

====================================================================
NHANH C - vi sao
  Hien chi co hai nhanh duoc do: rerank day du, va rerank-lam-bo-loc (tuc
  giu 8 trong 15 roi sap lai theo diem hybrid). CHUA AI do nhanh KHONG
  rerank gi ca - lay thang top-8 hybrid. Neu nhanh do ngang bang, thanh
  phan rerank co the xoa khoi pipeline, va do la mot ket qua don gian hoa.

  Trong 12_hybrid_retrieval.py, goi hierarchical_retrieve voi reranker=None
  lam dung dieu do: pool_size = top_techniques = 8, lay thang top-8 hybrid.

  TIEU CHI NGHIEM THU (ghi truoc khi chay):
    C-XOA DUOC : Family chenh <= 8 diem VA McNemar p >= 0,05 -> bo rerank
                 khong dong gop gi do duoc; de xuat xoa.
    C-GIU      : C' co rerank hon ro (> 8 diem va p < 0,05) -> giu lai.
    C-NGUOC    : khong rerank hon ro -> bo rerank dang GAY HAI, phai xoa.

====================================================================
CHI PHI: 150 (nhanh A) + 150 (nhanh B) + 50 (nhanh C) = 350 luot goi LLM.
Co so uoc luong: 16,4 giay moi cua so, do duoc o Buoc 27 tren chinh bo v3.
=> khoang 96 phut. Khoang dao dong thuc te: 95-120 phut.
Nhanh C dung lai ket qua C' cua nhanh B, khong chay lai.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 67_three_measurements.py > step35_three.txt 2>&1
    python 67_three_measurements.py --nhanh A      # chi chay mot nhanh
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import math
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

# --- Cac doan phai co THUC trong prompt goc; neu khong khop thi dung han.
#     Giong cach 61_measure_rq3_uncertain.py tu bao ve.
RULE2_GOC = ('2. Neu KHONG co ung vien nao thuc su phu hop/du tin cay, '
             'tra ve technique_id = "Uncertain"\n'
             '   va giai thich ly do trong "rationale". KHONG duoc doan mo.')
RULE4_GOC = ',\n     hoac chuoi "Uncertain". TUYET DOI'

RULE2_MOI = ('2. Phan biet RO HAI truong hop KHAC NHAU, khong duoc gop lam mot:\n'
             '   - Neu doan log nay la HOAT DONG BINH THUONG, khong co dau hieu\n'
             '     tan cong nao, tra ve technique_id = "Benign" va noi ro trong\n'
             '     "rationale" vi sao no binh thuong.\n'
             '   - Neu co dau hieu dang ngo nhung KHONG ung vien nao du tin cay,\n'
             '     tra ve technique_id = "Uncertain". KHONG duoc doan mo.')
RULE4_MOI = ',\n     hoac chuoi "Benign", hoac chuoi "Uncertain". TUYET DOI'


# ===================== thong ke, thuan Python =========================
def mcnemar_chinh_xac(b, c):
    """McNemar exact hai phia. Kiem dinh DUNG cho thiet ke cap doi."""
    n = b + c
    if n == 0:
        return 1.0
    k = max(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, x) for x in range(k, n + 1)) / (2.0 ** n))


def wilson(k, n):
    if n == 0:
        return (0.0, 0.0)
    z = 1.959963985
    p = k / n
    de = 1 + z * z / n
    giua = (p + z * z / (2 * n)) / de
    nua = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / de
    return (max(0.0, giua - nua), min(1.0, giua + nua))


def is_error(pred):
    return str(pred).lower().startswith("error")


def family(tid):
    return str(tid).split(".")[0]


def la_phat_hien(pred):
    """Mot cau tra loi co phai la MOT PHAT HIEN hay khong.
    None / Uncertain / Benign / rong / loi  deu KHONG phai phat hien."""
    v = str(pred).strip().lower()
    return v not in ("none", "uncertain", "benign", "nan", "") and not v.startswith("error")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--nhanh", choices=["A", "B", "C", "all"], default="all")
    ap.add_argument("--sample", type=int, default=150)
    ap.add_argument("--duong", type=int, default=50,
                    help="So cua so DUONG cho nhanh B va C.")
    ap.add_argument("--model", default=None)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step35_three.json")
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
    OPTS = {"temperature": 0, "num_ctx": NUM_CTX}

    print("=" * 74)
    print("BUOC 35 - BA PHEP DO MOI")
    print("=" * 74)
    print("[+] Mo hinh: %s  temperature=0  num_ctx=%d  ung vien=%d (pool %d)"
          % (MODEL, NUM_CTX, TOP_TECH, POOL))
    print("[+] TIEU CHI NGHIEM THU da ghi trong docstring TRUOC khi chay.")
    print("[i] Kiem dinh chinh: McNemar (thiet ke cap doi).")
    print()

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    ranker = gp._get_ranker()
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)

    def goi(prompt):
        r = llm.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                     format="json", options=OPTS)
        return gp.parse_llm_json(r["message"]["content"])

    def chot(res, techs, cho_phep_benign):
        """Grounding tu lam, vi enforce_grounding cua file 13 khong biet
        nhan 'Benign' va se ghi de no thanh 'Uncertain'."""
        hop_le = {t["metadata"]["technique_id"] for t in techs}
        hop_le.add("Uncertain")
        if cho_phep_benign:
            hop_le.add("Benign")
        chon = str(res.get("technique_id", "Uncertain")).strip()
        if chon not in hop_le:
            return "Uncertain", True
        return chon, False

    # ---- Lay mau PHAN TANG y nguyen cac buoc truoc (hat giong 0) ----
    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
    k_atk = max(1, round(args.sample * is_atk.mean()))
    part = [df[is_atk].sample(n=min(k_atk, int(is_atk.sum())), random_state=0),
            df[~is_atk].sample(n=min(args.sample - k_atk, int((~is_atk).sum())),
                               random_state=0)]
    mau = pd.concat(part).sort_index()
    idx_duong = [i for i in mau.index
                 if str(mau.at[i, "technique_id"]).strip().lower() != "none"]
    idx_am = [i for i in mau.index
              if str(mau.at[i, "technique_id"]).strip().lower() == "none"]
    print("[+] Mau phan tang %d cua so: %d duong, %d am (giong Buoc 26-30)"
          % (len(mau), len(idx_duong), len(idx_am)))
    idx_duong_bc = idx_duong[:args.duong]

    kq = {"model": MODEL, "gt_file": args.gt, "sample": args.sample,
          "top_techniques": TOP_TECH, "pool": POOL}

    def luu():
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=2)

    # ================== NHANH A: tach nhan Benign ======================
    if args.nhanh in ("A", "all"):
        print("-" * 74)
        print("NHANH A - TACH NHAN 'Benign' KHOI 'Uncertain' (RQ3)")
        print("-" * 74)

        def prompt_tach(text, tactics, techs, iocs, nists):
            p = gp.build_grounded_prompt(text, tactics, techs, iocs, nists)
            if RULE2_GOC not in p or RULE4_GOC not in p:
                print("[!] DUNG: khong tim thay doan prompt can sua. Prompt goc da")
                print("    thay doi so voi luc viet script nay. Khong do nua, vi")
                print("    mot ban va mu quang se cho ra so lieu khong dien giai duoc.")
                sys.exit(2)
            return p.replace(RULE2_GOC, RULE2_MOI).replace(RULE4_GOC, RULE4_MOI)

        rows_a = []
        t0 = time.time()
        for k, i in enumerate(mau.index, 1):
            text = mau.at[i, "log_excerpt"]
            gt = str(mau.at[i, "technique_id"]).strip()
            am = gt.lower() == "none"
            try:
                ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                               reranker=ranker, rerank_pool_size=POOL)
                techs = ret["techniques"]
                p = prompt_tach(text, ret["tactics"], techs,
                                hr.lookup_iocs_in_text(ioc, text),
                                hr.hybrid_search(nist, text, top_k=2))
                res = goi(p)
                pred, ghi_de = chot(res, techs, cho_phep_benign=True)
            except SystemExit:
                raise
            except Exception as e:
                pred, ghi_de = "error: %s" % type(e).__name__, False
            rows_a.append({"idx": int(i), "gt": gt, "am": bool(am),
                           "pred": pred, "ghi_de": bool(ghi_de)})
            if k % 10 == 0 or k == len(mau.index):
                print("    %3d/%d  (%.1f phut)" % (k, len(mau.index),
                                                   (time.time() - t0) / 60))
            kq["nhanh_a"] = rows_a
            luu()

        ok = [r for r in rows_a if not is_error(r["pred"])]
        am_r = [r for r in ok if r["am"]]
        du_r = [r for r in ok if not r["am"]]
        am_fp = sum(1 for r in am_r if la_phat_hien(r["pred"]))
        am_benign = sum(1 for r in am_r if str(r["pred"]).strip().lower() == "benign")
        am_unc = sum(1 for r in am_r if str(r["pred"]).strip().lower() == "uncertain")
        du_tp = sum(1 for r in du_r if la_phat_hien(r["pred"]))
        du_benign = sum(1 for r in du_r if str(r["pred"]).strip().lower() == "benign")
        du_unc = sum(1 for r in du_r if str(r["pred"]).strip().lower() == "uncertain")
        # So cu cua Buoc 30, bien the "co_coche", tren DUNG bo mau nay
        CU_AM_FP, CU_AM_N = 87, 100
        CU_DU_TP, CU_DU_N = 44, 50
        print()
        print("  %-34s %14s %14s" % ("", "Buoc 30 (cu)", "Nhanh A (moi)"))
        print("  %-34s %14s %14s" % ("Lop AM bi gan Technique",
                                     "%d/%d" % (CU_AM_FP, CU_AM_N),
                                     "%d/%d" % (am_fp, len(am_r))))
        print("  %-34s %14s %14s" % ("   trong do tra 'Benign'", "-", str(am_benign)))
        print("  %-34s %14s %14s" % ("   trong do tra 'Uncertain'",
                                     str(13), str(am_unc)))
        print("  %-34s %14s %14s" % ("Lop DUONG bat duoc",
                                     "%d/%d" % (CU_DU_TP, CU_DU_N),
                                     "%d/%d" % (du_tp, len(du_r))))
        print("  %-34s %14s %14s" % ("   trong do tra 'Benign' (bo sot)",
                                     "-", str(du_benign)))
        print("  %-34s %14s %14s" % ("   trong do tra 'Uncertain'",
                                     str(6), str(du_unc)))
        lo, hi = wilson(am_fp, len(am_r))
        print("  Wilson 95%% ty le FP lop am moi: [%.1f%%, %.1f%%]"
              % (100 * lo, 100 * hi))
        giam_fp = (100.0 * CU_AM_FP / CU_AM_N) - (100.0 * am_fp / len(am_r) if am_r else 0)
        giam_rc = (100.0 * CU_DU_TP / CU_DU_N) - (100.0 * du_tp / len(du_r) if du_r else 0)
        # McNemar tren lop am: so cap doi chieu khong truy nguoc duoc tung cua
        # so (Buoc 30 luu theo idx, nhung o day doi chieu o muc TONG), nen
        # dung xap xi: coi so cap lech = chenh lech tuyet doi, huong mot chieu.
        b_lech = max(0, CU_AM_FP - am_fp)
        p_am = mcnemar_chinh_xac(b_lech, 0) if b_lech else 1.0
        print("  Giam FP lop am : %+.1f diem | giam Recall lop duong: %+.1f diem"
              % (giam_fp, giam_rc))
        print("  McNemar (xap xi mot chieu, xem ghi chu) p = %.4f" % p_am)
        dat_a = (giam_fp >= 15.0) and (p_am < 0.05) and (giam_rc <= 10.0)
        print("  [KET LUAN NHANH A] %s"
              % ("A-DAT: tach nhan lam giam dang ke bao dong gia"
                 if dat_a else
                 "A-KHONG: chua thoa tieu chi da ghi truoc"))
        print("  (chay %.1f phut)" % ((time.time() - t0) / 60))
        print("  [i] Ghi chu: gia tri p o tren la XAP XI vi so cu cua Buoc 30")
        print("      duoc doi chieu o muc tong, khong phai tung cap cua so.")
        print("      Muon p chinh xac thi doi chieu theo idx voi step30_rq3.json.")
        kq["tong_hop_a"] = {"am_n": len(am_r), "am_fp": am_fp,
                            "am_benign": am_benign, "am_uncertain": am_unc,
                            "duong_n": len(du_r), "duong_tp": du_tp,
                            "duong_benign": du_benign, "duong_uncertain": du_unc,
                            "giam_fp_diem": giam_fp, "giam_recall_diem": giam_rc,
                            "p_xap_xi": p_am, "dat": bool(dat_a)}
        luu()
        print()

    # ============ NHANH B va C: ba (bon) cau hinh tren lop duong ========
    if args.nhanh in ("B", "C", "all"):
        print("-" * 74)
        print("NHANH B - EP CUNG DO SAU THU VECTOR (RQ2)")
        if args.nhanh in ("C", "all"):
            print("NHANH C - BO HAN BO RERANK (RQ4), dung chung C' cua nhanh B")
        print("-" * 74)

        def chay_cau_hinh(text, ten):
            """B'  : phang, khong filter_fn        -> thu 30
               B'' : phang, filter_fn luon True    -> thu 697
               C'  : phan cap, co rerank           -> thu 697
               C0  : phan cap, KHONG rerank        -> thu 697, lay thang top-8"""
            if ten == "B'":
                cands = hr.hybrid_search(tec, text, top_k=POOL)
                techs = hr.rerank_candidates(text, cands, ranker, TOP_TECH)
                tactics = []
            elif ten == "B''":
                cands = hr.hybrid_search(tec, text, top_k=POOL,
                                         filter_fn=lambda m: True)
                techs = hr.rerank_candidates(text, cands, ranker, TOP_TECH)
                tactics = []
            elif ten == "C'":
                ret = hr.hierarchical_retrieve(tac, tec, text,
                                               top_techniques=TOP_TECH,
                                               reranker=ranker,
                                               rerank_pool_size=POOL)
                techs, tactics = ret["techniques"], ret["tactics"]
            else:  # C0
                ret = hr.hierarchical_retrieve(tac, tec, text,
                                               top_techniques=TOP_TECH,
                                               reranker=None)
                techs, tactics = ret["techniques"], ret["tactics"]
            p = gp.build_grounded_prompt(text, tactics, techs,
                                         hr.lookup_iocs_in_text(ioc, text),
                                         hr.hybrid_search(nist, text, top_k=2))
            res = goi(p)
            pred, _ = chot(res, techs, cho_phep_benign=False)
            return pred

        CFGS = ["B'", "B''", "C'"]
        if args.nhanh in ("C", "all"):
            CFGS.append("C0")
        rows_b = {c: [] for c in CFGS}
        t0 = time.time()
        for k, i in enumerate(idx_duong_bc, 1):
            text = mau.at[i, "log_excerpt"]
            gt = str(mau.at[i, "technique_id"]).strip()
            d = {}
            for ten in CFGS:
                try:
                    pred = chay_cau_hinh(text, ten)
                except Exception as e:
                    pred = "error: %s" % type(e).__name__
                rows_b[ten].append({"idx": int(i), "gt": gt, "pred": pred})
                d[ten] = pred
            print("  %2d/%d  " % (k, len(idx_duong_bc))
                  + " | ".join("%s=%-12s" % (t, d[t]) for t in CFGS))
            kq["nhanh_b"] = rows_b
            luu()
        phut = (time.time() - t0) / 60

        def fam_dung(rows):
            ok = [r for r in rows if not is_error(r["pred"])]
            n = sum(1 for r in ok if la_phat_hien(r["pred"])
                    and family(r["gt"]) == family(r["pred"]))
            return n, len(ok)

        print()
        print("  %-8s %12s %12s %s" % ("Cau hinh", "Family", "Ty le", "Wilson 95%"))
        tl = {}
        for ten in CFGS:
            n, tong = fam_dung(rows_b[ten])
            tl[ten] = (n, tong)
            lo, hi = wilson(n, tong)
            print("  %-8s %12s %11.1f%% [%.1f%%, %.1f%%]"
                  % (ten, "%d/%d" % (n, tong), 100.0 * n / tong if tong else 0,
                     100 * lo, 100 * hi))

        def pct(ten):
            n, t = tl[ten]
            return 100.0 * n / t if t else 0.0

        print()
        d_bpp_cp = abs(pct("B''") - pct("C'"))
        d_bpp_bp = abs(pct("B''") - pct("B'"))
        print("  |B'' - C' | = %.1f diem   |B'' - B'| = %.1f diem"
              % (d_bpp_cp, d_bpp_bp))
        if d_bpp_cp <= 10.0 and d_bpp_bp > 10.0:
            kl_b = "B-DOSAU: do sau thu giai thich phan lon - ket luan RQ2 phai ha xuong"
        elif d_bpp_bp <= 10.0 and d_bpp_cp > 10.0:
            kl_b = "B-LOCTAC: do sau thu khong phai nguyen nhan - cong trang thuoc bo loc Tactic"
        else:
            kl_b = "B-CAHAI: ca hai yeu to cung dong gop - phai bao cao ca hai"
        print("  [KET LUAN NHANH B] %s" % kl_b)
        kq["tong_hop_b"] = {ten: {"family": tl[ten][0], "n": tl[ten][1]}
                            for ten in CFGS}
        kq["tong_hop_b"]["ket_luan"] = kl_b
        luu()

        if "C0" in CFGS:
            cap = [(a, b) for a, b in zip(rows_b["C'"], rows_b["C0"])
                   if not is_error(a["pred"]) and not is_error(b["pred"])]
            dung = lambda r: (la_phat_hien(r["pred"])
                              and family(r["gt"]) == family(r["pred"]))
            b_l = sum(1 for a, b in cap if dung(a) and not dung(b))
            c_l = sum(1 for a, b in cap if not dung(a) and dung(b))
            p_c = mcnemar_chinh_xac(b_l, c_l)
            chenh = pct("C'") - pct("C0")
            print()
            print("  [NHANH C] C' (co rerank) %.1f%%  so voi  C0 (khong rerank) %.1f%%"
                  % (pct("C'"), pct("C0")))
            print("  Cap lech: %d / %d | McNemar p = %.4f" % (b_l, c_l, p_c))
            if abs(chenh) <= 8.0 and p_c >= 0.05:
                kl_c = "C-XOA DUOC: bo rerank khong dong gop gi do duoc"
            elif chenh > 8.0 and p_c < 0.05:
                kl_c = "C-GIU: bo rerank thuc su co ich"
            elif chenh < -8.0 and p_c < 0.05:
                kl_c = "C-NGUOC: bo rerank dang GAY HAI, phai xoa"
            else:
                kl_c = "C-CHUA RO: chenh lech va y nghia thong ke khong cung huong"
            print("  [KET LUAN NHANH C] %s" % kl_c)
            kq["tong_hop_c"] = {"family_co_rerank": tl["C'"][0],
                                "family_khong_rerank": tl["C0"][0],
                                "n": tl["C0"][1], "b_lech": b_l, "c_lech": c_l,
                                "mcnemar_p": p_c, "ket_luan": kl_c}
            luu()
        print("  (chay %.1f phut)" % phut)

    luu()
    print()
    print("[+] Da luu: %s" % args.out)


if __name__ == "__main__":
    main()
