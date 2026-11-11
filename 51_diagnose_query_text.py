# -*- coding: utf-8 -*-
"""
51_diagnose_query_text.py   (KHONG goi LLM - chi dung embedding)
--------------------------------------------------------------------
GD5 - Buoc 17: NGHEN O CO SO TRI THUC, HAY O VAN BAN TRUY VAN?

Buoc 16 cho thay tren 6 phien Mordor, ky thuat dung xep hang 11 den 225 tren 696,
ngay ca khi BO bo loc Tactic. Trong khi do tren log mang BOTS, T1071.001 luon xep
hang 1 voi diem tuyet doi 2,00. Co hai cach giai thich, va chua co bang chung de
chon cai nao:

  (a) CO SO TRI THUC / EMBEDDING khong bac duoc cau noi giua tu vung cua log
      Windows ("failed logon EventID 4625 x7") va van phong mo ta cua MITRE
      ("adversaries may use brute force techniques to gain access to accounts").

  (b) VAN BAN TRUY VAN do chinh toi dung o Buoc 15 qua loang: no bi chi phoi boi
      danh sach EventID va cac tien trinh Windows thong thuong (wmiprvse.exe,
      DllHost.exe, conhost.exe), lam chim phan mang y nghia la dong lenh.

Phan biet duoc bang cach do hang cua ky thuat dung voi NHIEU bien the truy van
khac nhau tren cung mot co so tri thuc:

  1. toan_bo      - van ban nhu o Buoc 15
  2. chi_dong_lenh- chi cau "Command lines and script content observed: ..."
  3. chi_su_kien  - chi cau "Event types observed: ..."
  4. DOI CHUNG    - lay chinh TEN ky thuat trong co so tri thuc lam truy van

Bien the 4 la phep kiem tra tinh tinh tao: neu tra ve hang 1 thi chi muc hoat dong
binh thuong, va moi hang te o cac bien the kia la do khoang cach ngu nghia giua
van ban log va mo ta MITRE, chu khong phai do chi muc hong.

Doc ket qua:
  - Neu 'chi_dong_lenh' tot hon han 'toan_bo'  -> nguyen nhan (b), sua cach sinh
    van ban la cai thien duoc.
  - Neu moi bien the deu te trong khi DOI CHUNG = 1 -> nguyen nhan (a), phai sua
    co so tri thuc hoac cach nhung, khong phai sua van ban.

Script cung chay tren tap BOTS de doi chieu truc tiep hai loai log.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 51_diagnose_query_text.py > step17_query_text.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import re
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

BIG = 1500


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sentence_with(text, prefix):
    """Lay dung mot cau bat dau bang 'prefix' trong van ban tom tat."""
    i = text.find(prefix)
    if i < 0:
        return ""
    j = text.find(". ", i)
    return text[i:j + 1] if j > 0 else text[i:]


def variants_of(text):
    v = {"toan_bo": text}
    cmds = sentence_with(text, "Command lines and script content observed:")
    evs = sentence_with(text, "Event types observed:")
    # Van ban BOTS khong co hai cau tren; dung cac cau tuong duong
    if not cmds:
        cmds = " ".join(filter(None, [
            sentence_with(text, "Destination addresses"),
            sentence_with(text, "Destination ports"),
            sentence_with(text, "Applications"),
        ]))
    if not evs:
        evs = sentence_with(text, "Time between consecutive connections:")
    v["chi_dong_lenh"] = cmds or "(khong co)"
    v["chi_su_kien"] = evs or "(khong co)"
    return v


def rank_of(hr, tec, query, gt):
    """Hang cua ky thuat dung (chinh xac va cung ho) khi KHONG loc Tactic."""
    if not query or query == "(khong co)":
        return None, None
    res = hr.hybrid_search(tec, query, top_k=BIG)
    ids = [r["metadata"]["technique_id"] for r in res]
    fam = gt.split(".")[0]
    r_exact = ids.index(gt) + 1 if gt in ids else None
    r_fam = next((k + 1 for k, t in enumerate(ids) if t.split(".")[0] == fam), None)
    return r_exact, r_fam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", nargs="+", default=["knowledge_base/ground_truth_mordor.csv",
                                                "knowledge_base/ground_truth_v2_nohint.csv"])
    ap.add_argument("--out", default="knowledge_base/step17_query_text.json")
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

    tid2name = {str(m.get("technique_id", "")).strip(): m.get("technique_name", "")
                for m in tec.metadatas}
    print(f"[+] Co so tri thuc: {len(tid2name)} Technique\n")

    out = []
    for gt_file in args.gt:
        try:
            df = pd.read_csv(gt_file, encoding="utf-8-sig", keep_default_na=False, na_values=[])
        except FileNotFoundError:
            print(f"[!] Khong tim thay {gt_file} - bo qua\n")
            continue
        idx = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
        print("=" * 90)
        print(f"TAP: {gt_file}   ({len(idx)} phien)")
        print("=" * 90)
        print(f"{'phien':>34} {'nhan':>10} | {'toan bo':>14} {'chi dong lenh':>14} "
              f"{'chi su kien':>13} {'DOI CHUNG':>10}")
        print(f"{'':>34} {'':>10} | {'(ho/chinh xac)':>14} {'(ho/chinh xac)':>14} "
              f"{'(ho/chinh xac)':>13} {'ten ky thuat':>10}")

        for i in idx:
            gt = df.at[i, "technique_id"].strip()
            text = df.at[i, "log_excerpt"]
            sid = str(df.at[i, "session_id"])[:34]
            vs = variants_of(text)
            rec = {"gt_file": gt_file, "session_id": sid, "gt": gt}
            cells = []
            for key in ("toan_bo", "chi_dong_lenh", "chi_su_kien"):
                re_, rf = rank_of(hr, tec, vs[key], gt)
                rec[key] = {"hang_chinh_xac": re_, "hang_cung_ho": rf}
                cells.append(f"{rf if rf else '-'}/{re_ if re_ else '-'}")
            # DOI CHUNG: dung chinh ten ky thuat lam truy van
            ctrl_q = tid2name.get(gt, gt)
            c_e, c_f = rank_of(hr, tec, ctrl_q, gt)
            rec["doi_chung"] = {"truy_van": ctrl_q, "hang_chinh_xac": c_e, "hang_cung_ho": c_f}
            out.append(rec)
            print(f"{sid:>34} {gt:>10} | {cells[0]:>14} {cells[1]:>14} {cells[2]:>13} "
                  f"{(c_f if c_f else '-'):>10}")
        print()

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # ---------------- tong ket ----------------
    print("=" * 90)
    print("TONG KET")
    print("=" * 90)
    for gt_file in args.gt:
        sub = [r for r in out if r["gt_file"] == gt_file]
        if not sub:
            continue
        print(f"\n{gt_file}  ({len(sub)} phien)")
        for key in ("toan_bo", "chi_dong_lenh", "chi_su_kien"):
            tops = [r[key]["hang_cung_ho"] for r in sub if r[key]["hang_cung_ho"]]
            in8 = sum(1 for t in tops if t <= 8)
            med = sorted(tops)[len(tops) // 2] if tops else None
            print(f"   {key:>14}: cung ho trong top-8 {in8}/{len(sub)}, "
                  f"hang trung vi {med if med else '-'}")
        ctrl = [r["doi_chung"]["hang_cung_ho"] for r in sub if r["doi_chung"]["hang_cung_ho"]]
        ctrl8 = sum(1 for t in ctrl if t <= 8)
        print(f"   {'DOI CHUNG':>14}: cung ho trong top-8 {ctrl8}/{len(sub)} "
              f"(truy van bang chinh ten ky thuat)")

    print("\nCACH DOC KET QUA")
    print("  - DOI CHUNG gan 100% trong top-8  -> chi muc va embedding hoat dong binh thuong.")
    print("  - 'chi dong lenh' tot hon han 'toan bo' -> van ban truy van la nguyen nhan,")
    print("    sua cach sinh van ban se cai thien duoc.")
    print("  - Moi bien the deu te trong khi DOI CHUNG tot -> khoang cach ngu nghia giua")
    print("    tu vung log va van phong mo ta MITRE moi la nguyen nhan; phai sua co so tri")
    print("    thuc (vd them truong 'data sources' / 'detection' cua MITRE vao van ban duoc")
    print("    nhung), chu khong phai sua van ban truy van.")
    print("\n[i] Day van la phep do chan doan. Moi thay doi sau do phai co tieu chi nghiem")
    print("    thu dat ra truoc va do lai tren CA HAI tap (BOTS va Mordor).")


if __name__ == "__main__":
    main()
