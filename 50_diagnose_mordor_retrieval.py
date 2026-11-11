# -*- coding: utf-8 -*-
"""
50_diagnose_mordor_retrieval.py   (KHONG goi LLM - chi dung embedding)
--------------------------------------------------------------------
GD5 - Buoc 16: VI SAO TRUY XUAT THAT BAI TREN LOG WINDOWS (tap Mordor)?

Ket qua Buoc 15: tren 6 phien Mordor, ung vien CUNG HO voi nhan chi xuat hien o
3/6 phien; voi T1110 va T1190 thi khong co ung vien nao cung ho. Vi dap an khong
nam trong danh sach, viec sap xep lai danh sach (sua doi Buoc 10) khong the giup
gi - khong co gi de dua len dau.

Nghi van: ham hierarchical_retrieve lay TOP-2 TACTIC truoc, roi CHI tim Technique
trong pham vi 2 Tactic do (xem 12_hybrid_retrieval.py dong 154-162). Neu Tactic
dung khong nam trong top-2 thi Technique dung bi loai ngay tu dau, du no khop den
may ve noi dung.

Script nay tra loi dut diem bang cach in ra, cho tung phien:
  1. Top-2 Tactic duoc truy xuat, kem diem.
  2. Tactic DUNG cua nhan (lay tu metadata cua chinh collection mitre_techniques).
  3. Tactic dung co nam trong top-2 khong.
  4. Hang cua Technique dung (va cac ky thuat con cung ho) khi tim KHONG LOC Tactic.

Tu do biet nut that nam o buoc loc Tactic hay o chinh phep tim Technique.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 50_diagnose_mordor_retrieval.py > step16_mordor_retrieval.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

BIG = 1500  # du lon de lay het bang Technique khi khong loc


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_mordor.csv")
    ap.add_argument("--out", default="knowledge_base/step16_mordor_retrieval.json")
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
    tec = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))

    # Ban do technique_id -> cac Tactic cua no, lay tu chinh co so tri thuc
    tid2tactics, tid2name = {}, {}
    for m in tec.metadatas:
        t = str(m.get("technique_id", "")).strip()
        if t:
            tid2tactics[t] = [s for s in str(m.get("tactics", "")).split(",") if s]
            tid2name[t] = m.get("technique_name", "")
    print(f"[+] Co so tri thuc: {len(tid2tactics)} Technique, "
          f"{len(tac.metadatas)} Tactic")

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    rows = df[df["technique_id"].str.strip().str.lower() != "none"]
    print(f"[+] {len(rows)} phien trong {args.gt}\n")

    out = []
    for i in rows.index:
        gt = df.at[i, "technique_id"].strip()
        text = df.at[i, "log_excerpt"]
        fam = gt.split(".")[0]

        tac_res = hr.hybrid_search(tac, text, top_k=2)
        top_tactics = [(r["metadata"]["shortname"], r["metadata"].get("tactic_name", ""),
                        round(r["score"], 2)) for r in tac_res]
        top_short = {s for s, _, _ in top_tactics}
        gt_tactics = tid2tactics.get(gt, [])
        tactic_ok = bool(set(gt_tactics) & top_short)

        # Tim Technique KHONG loc Tactic, xem dap an dung o hang may
        unfiltered = hr.hybrid_search(tec, text, top_k=BIG)
        ids = [r["metadata"]["technique_id"] for r in unfiltered]
        rank_exact = ids.index(gt) + 1 if gt in ids else None
        fam_hits = [(k + 1, t) for k, t in enumerate(ids) if t.split(".")[0] == fam]
        rank_fam = fam_hits[0] if fam_hits else None

        rec = {"session_id": df.at[i, "session_id"], "gt": gt,
               "gt_tactics": gt_tactics, "top2_tactics": top_tactics,
               "tactic_dung_trong_top2": tactic_ok,
               "hang_khong_loc_chinh_xac": rank_exact,
               "hang_khong_loc_cung_ho": rank_fam,
               "tong_ung_vien_khong_loc": len(ids)}
        out.append(rec)

        print("=" * 74)
        print(f"{df.at[i, 'session_id']}   nhan = {gt} ({tid2name.get(gt, '?')})")
        print("=" * 74)
        print(f"  Tactic dung cua nhan      : {gt_tactics or 'KHONG CO TRONG CSDL'}")
        print(f"  Top-2 Tactic duoc truy xuat: " +
              ", ".join(f"{s} ({n}) diem={d}" for s, n, d in top_tactics))
        print(f"  => Tactic dung nam trong top-2: "
              f"{'CO' if tactic_ok else 'KHONG  <-- day la cho dap an bi loai'}")
        print(f"  Khi KHONG loc Tactic ({len(ids)} ung vien):")
        print(f"     hang cua chinh {gt}: "
              f"{rank_exact if rank_exact else 'khong co trong CSDL'}")
        if rank_fam:
            print(f"     hang dau tien cung ho {fam}: {rank_fam[0]} ({rank_fam[1]})")
        else:
            print(f"     khong co ky thuat nao cung ho {fam}")
        print()

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    n_tac_ok = sum(1 for r in out if r["tactic_dung_trong_top2"])
    n_fam_top8 = sum(1 for r in out if r["hang_khong_loc_cung_ho"]
                     and r["hang_khong_loc_cung_ho"][0] <= 8)
    print("=" * 74)
    print("TONG KET")
    print("=" * 74)
    print(f"Tactic dung nam trong top-2          : {n_tac_ok}/{len(out)}")
    print(f"Ky thuat cung ho nam trong top-8 khi KHONG loc Tactic: {n_fam_top8}/{len(out)}")
    print()
    if n_tac_ok < len(out):
        print("CACH DOC: moi phien co 'Tactic dung nam trong top-2 = KHONG' la mot phien ma")
        print("dap an bi loai NGAY TRUOC khi tim Technique. Voi nhung phien do, moi cai tien")
        print("o khau xep hang Technique (ke ca sua doi Buoc 10) deu vo nghia.")
    if n_fam_top8 > n_tac_ok:
        print()
        print("DANG CHU Y: so phien co ky thuat dung trong top-8 KHI KHONG LOC Tactic lon hon")
        print("so phien co Tactic dung trong top-2. Nghia la buoc loc Tactic dang LAM HAI:")
        print("no vut bo nhung ung vien ma phep tim Technique le ra da tim thay.")
    print("\n[i] Day la phep do chan doan, chua phai de xuat thay doi. Moi thay doi phai")
    print("    co tieu chi nghiem thu dat ra truoc va do lai tren ca hai tap.")


if __name__ == "__main__":
    main()
