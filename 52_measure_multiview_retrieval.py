# -*- coding: utf-8 -*-
"""
52_measure_multiview_retrieval.py   (KHONG goi LLM, KHONG sua file nao)
--------------------------------------------------------------------
GD5 - Buoc 18: DO TRUY VAN DA KHIA CANH (multi-view retrieval).

Can cu tu Buoc 17: khong co MOT cach bieu dien truy van nao tot cho moi loai log.
  - BOTS  : van ban day du cho 12/12 trong top-8; cat bot lam XAU di (0/12).
  - Mordor: van ban day du cho 0/6; chi giu dong lenh cho 3/6; chi giu phan su
            kien cuu duoc phien T1190 (hang 212 -> 17).
Tron tat ca vao mot truy van duy nhat lam loang tin hieu.

Y TUONG: thay vi chon mot lat cat, truy xuat NHIEU LAN tren nhieu lat cat roi
HOP NHAT xep hang. Dung Reciprocal Rank Fusion (RRF), ky thuat chuan trong tim
kiem thong tin:  diem(d) = tong theo tung lat cat cua  1 / (K + hang(d))
RRF khong can trong so, khong can hieu chinh theo tap du lieu, va it bi mot lat
cat nhieu lam hong ket qua.

CACH CHIA LAT CAT - CHUNG CHO MOI LOAI LOG, khong hieu chinh rieng cho tap nao:
  lat 0 = toan bo van ban
  lat i = tung CAU trong van ban (dai >= MIN_CHARS ky tu)
Khong co luat nao dac tri cho BOTS hay cho Mordor. Day la dieu kien de ket qua
co the tong quat hoa; neu phai viet luat rieng cho tung tap thi do la hieu chinh
theo tap kiem thu, khong phai cai tien.

TIEU CHI NGHIEM THU - DAT RA TRUOC KHI DO:
  Hop nhat da khia canh duoc chap nhan CHI KHI:
    (1) So phien co dap an CUNG HO trong top-8 TANG tren tap Mordor, VA
    (2) KHONG GIAM tren tap BOTS.
  Chi dat mot trong hai thi khong ap dung. Script tu in DAT / KHONG DAT.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 52_measure_multiview_retrieval.py > step18_multiview.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import re
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

DEPTH = 150        # lay bao nhieu ung vien moi lat cat de hop nhat
RRF_K = 60         # hang so chuan cua Reciprocal Rank Fusion
MIN_CHARS = 40     # cau ngan hon thi bo qua (vd "Protocol(s): tcp.")
TOP_N = 8          # so ung vien cuoi cung dua cho LLM, giong TOP_TECHNIQUES


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def split_views(text):
    """Toan bo van ban + tung cau du dai. Khong co luat rieng cho tap nao."""
    parts = re.split(r"(?<=\.)\s+", str(text).strip())
    views = [("toan_bo", text)]
    for k, p in enumerate(parts):
        p = p.strip()
        if len(p) >= MIN_CHARS:
            views.append((f"cau_{k + 1}", p))
    return views


def rank_list(hr, tec, query, depth=DEPTH):
    res = hr.hybrid_search(tec, query, top_k=depth)
    return [r["metadata"]["technique_id"] for r in res]


def rrf_fuse(rank_lists, k=RRF_K):
    """Hop nhat theo DONG THUAN: cong 1/(K+hang) qua moi lat cat."""
    score = collections.defaultdict(float)
    for ids in rank_lists:
        for pos, tid in enumerate(ids):
            score[tid] += 1.0 / (k + pos + 1)
    return [t for t, _ in sorted(score.items(), key=lambda x: -x[1])]


def best_rank_fuse(rank_lists):
    """Hop nhat theo THU HANG TOT NHAT (CombMAX): moi ky thuat duoc xep theo lan
    the hien tot nhat cua no o bat ky lat cat nao. Hoa thi uu tien ky thuat xuat
    hien o NHIEU lat cat hon. Khong can biet dap an, khong can trong so."""
    best, seen = {}, collections.Counter()
    for ids in rank_lists:
        for pos, tid in enumerate(ids):
            r = pos + 1
            seen[tid] += 1
            if tid not in best or r < best[tid]:
                best[tid] = r
    return [t for t, _ in sorted(best.items(), key=lambda x: (x[1], -seen[x[0]]))]


def fam_rank(ids, gt):
    fam = gt.split(".")[0]
    return next((i + 1 for i, t in enumerate(ids) if t.split(".")[0] == fam), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", nargs="+", default=["knowledge_base/ground_truth_mordor.csv",
                                                "knowledge_base/ground_truth_v2_nohint.csv"])
    ap.add_argument("--out", default="knowledge_base/step18_multiview.json")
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
    tec = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    print(f"[+] Co so tri thuc: {len(tec.ids)} Technique")
    print(f"[+] Lat cat: toan bo van ban + tung cau >= {MIN_CHARS} ky tu")
    print(f"[+] Hop nhat: RRF voi K={RRF_K}, do sau {DEPTH} moi lat cat")
    print(f"[+] Tieu chi dat ra TRUOC: top-8 cung ho phai TANG tren Mordor VA "
          f"KHONG GIAM tren BOTS\n")

    out, summary = [], {}
    for gt_file in args.gt:
        try:
            df = pd.read_csv(gt_file, encoding="utf-8-sig", keep_default_na=False, na_values=[])
        except FileNotFoundError:
            print(f"[!] Khong tim thay {gt_file} - bo qua\n")
            continue
        idx = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
        print("=" * 86)
        print(f"TAP: {gt_file}   ({len(idx)} phien)")
        print("=" * 86)
        print(f"{'phien':>34} {'nhan':>10} {'lat':>4} | {'hien tai':>9} {'RRF':>6} "
              f"{'hang tot nhat':>14} | {'giu lai top-8':>14}")

        n_base, n_rrf, n_max = 0, 0, 0
        for i in idx:
            gt = df.at[i, "technique_id"].strip()
            text = df.at[i, "log_excerpt"]
            sid = str(df.at[i, "session_id"])[:34]
            views = split_views(text)

            lists = [rank_list(hr, tec, q) for _, q in views]
            base = lists[0]                              # lat cat 0 = nguyen trang
            base_rank = fam_rank(base, gt)
            r_rrf = fam_rank(rrf_fuse(lists), gt)
            fused_max = best_rank_fuse(lists)
            r_max = fam_rank(fused_max, gt)

            # Bao nhieu ung vien cua top-8 hien tai con lai trong top-8 moi:
            # neu qua thap thi danh sach dua cho LLM da doi gan het, va ket qua
            # dau-cuoi co the xau di du dap an van nam trong top-8.
            overlap = len(set(base[:TOP_N]) & set(fused_max[:TOP_N]))

            in8_b = bool(base_rank and base_rank <= TOP_N)
            in8_r = bool(r_rrf and r_rrf <= TOP_N)
            in8_m = bool(r_max and r_max <= TOP_N)
            n_base += in8_b
            n_rrf += in8_r
            n_max += in8_m
            print(f"{sid:>34} {gt:>10} {len(views):>4} | "
                  f"{str(base_rank or '-'):>9} {str(r_rrf or '-'):>6} "
                  f"{str(r_max or '-'):>14} | {overlap:>11}/{TOP_N}")
            out.append({"gt_file": gt_file, "session_id": sid, "gt": gt,
                        "so_lat_cat": len(views), "hang_hien_tai": base_rank,
                        "hang_rrf": r_rrf, "hang_tot_nhat": r_max,
                        "giu_lai_top8": overlap,
                        "top8_hien_tai": in8_b, "top8_rrf": in8_r,
                        "top8_tot_nhat": in8_m})

        summary[gt_file] = (n_base, n_rrf, n_max, len(idx))
        print(f"\n  Top-8 cung ho:  hien tai {n_base}/{len(idx)}  |  "
              f"RRF {n_rrf}/{len(idx)}  |  hang tot nhat {n_max}/{len(idx)}\n")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"rrf_k": RRF_K, "depth": DEPTH, "min_chars": MIN_CHARS,
                   "top_n": TOP_N, "rows": out}, f, ensure_ascii=False, indent=2)

    # --------------------- doi chieu voi tieu chi ---------------------
    print("=" * 86)
    print("DOI CHIEU VOI TIEU CHI DAT RA TRUOC KHI DO")
    print("=" * 86)
    mordor = next((v for k, v in summary.items() if "mordor" in k), None)
    bots = next((v for k, v in summary.items() if "mordor" not in k), None)
    for k, (b, r, m, n) in summary.items():
        print(f"  {k}:  hien tai {b}/{n}  |  RRF {r}/{n}  |  hang tot nhat {m}/{n}")

    if mordor and bots:
        for ten, j in (("RRF", 1), ("hang tot nhat", 2)):
            d1 = mordor[j] > mordor[0]
            d2 = bots[j] >= bots[0]
            print(f"\n  --- Phuong phap: {ten} ---")
            print(f"  (1) Tang tren Mordor      : {'DAT' if d1 else 'KHONG DAT'} "
                  f"({mordor[0]} -> {mordor[j]})")
            print(f"  (2) Khong giam tren BOTS  : {'DAT' if d2 else 'KHONG DAT'} "
                  f"({bots[0]} -> {bots[j]})")
            print(f"  KET LUAN: "
                  f"{'DAT - nen do tiep dau-cuoi' if (d1 and d2) else 'KHONG DAT - KHONG ap dung'}")
        print("\n  Da thu DUNG HAI phuong phap hop nhat. Neu ca hai deu khong dat thi")
        print("  ket luan la truy van da khia canh khong giai quyet duoc van de nay,")
        print("  va KHONG thu them phuong phap nao nua - thu den khi nao co cai vuot")
        print("  nguong chinh la hieu chinh theo tap kiem thu.")
    else:
        print("\n  [!] Thieu mot trong hai tap, khong doi chieu duoc tieu chi.")

    print("\n[i] Day moi la phep do o khau TRUY XUAT. Neu dat, buoc sau la sua")
    print("    hierarchical_retrieve trong 12_hybrid_retrieval.py va do lai dau-cuoi.")


if __name__ == "__main__":
    main()
