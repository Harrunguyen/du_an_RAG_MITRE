# -*- coding: utf-8 -*-
"""
55_ablate_kb_v2.py   (KHONG goi LLM - chi embedding + BM25)
--------------------------------------------------------------------
GD5 - Buoc 20: SUA MOT LOI DO CUA CHINH TOI, VA KIEM CHUNG CO CHE.

== VAN DE 1: LOI DO CUA TOI O CAC BUOC 16-19 ==
Trong 12_hybrid_retrieval.py, ham hybrid_search co dong:

    n_probe = index.collection.count() if filter_fn else min(30, index.collection.count())

Khi KHONG truyen filter_fn, vector search chi xet 30 tai lieu. Moi phep do
"khong loc Tactic" cua toi o Buoc 16, 17, 18, 19 deu goi hybrid_search ma
khong co filter_fn. Vay nhung hang sau (191, 212, 225, 153, 108) KHONG phai
hang hybrid - chung gan nhu thuan BM25, vi ngoai 30 ung vien vector dau tien
thi diem vector bang 0 cho moi tai lieu con lai.

Anh huong:
  - Chi so top-8 van con y nghia: top-8 duoc lay tu (30 ung vien vector) hop
    (moi ung vien BM25 > 0), nen no van la mot phep do hybrid hop le.
  - Nhung HANG TRUNG VI va cac hang sau thi khong co y nghia nhu toi da viet.
    Con so "Mordor hang trung vi 56,5 -> 30,0" o Buoc 19 la so cua BM25,
    khong phai cua hybrid.
  - So pipeline (co loc Tactic, nen n_probe = toan bo) KHONG bi anh huong.

Cach sua, khong phai sua file goc: truyen filter_fn = lambda m: True. Dieu
kien luon dung nay khong loai bo gi, nhung buoc n_probe = toan bo bang, nen
cho ra hang hybrid THAT.

== VAN DE 2: CO CHE CAI THIEN KHONG DUNG NHU TOI DU DOAN ==
Toi da noi truoc khi do rang co che la BM25 khop ma su kien: van ban log
Mordor T1110 co "EventID 4625", khoi phat hien v2 co "EventCode=4776, 4625",
tokenizer tach ca hai thanh token '4625' nen BM25 khop duoc.

Toi da kiem tra lai bang cach dem token khop (dung chinh tokenizer do), sau
khi bo cac token pho thong xuat hien o hon 20% tai lieu:

  T1110 (purplesharp)    : khop 4625, 4776  <- DUNG nhu du doan, nhung hang
                                               chi doi 191 -> 153, va voi
                                               phat hien o Van de 1 thi con
                                               so nay khong dang tin.
  T1059 (psh_python_web) : chi khop 'exe, log, python, users' - KHONG co ma
                           su kien nao. Day lai la phien DUY NHAT vao duoc
                           top-8 (28 -> 2).

Nghia la phien duoc cai thien nhieu nhat KHONG phai nho co che toi du doan.
Kha nang cao la nho phia VECTOR: mo ta analytic cua T1059 co nhac
"powershell.exe, cmd.exe, wscript.exe" va "encoded/obfuscated arguments",
gan nghia voi van ban log hon han van phong mo ta goc cua MITRE.

Neu dung vay thi phai noi lai trong bao cao: lam giau co so tri thuc giup
duoc la nho BO SUNG NGU NGHIA VAN HANH, khong phai nho khop tu khoa ma su
kien. Hai cach giai thich nay dan den hai huong cai tien khac nhau, nen
khong duoc doan.

== PHEP DO ==
Voi tung phien, tren ca v1 va v2, do hang cua ky thuat cung ho theo 3 cach:
  hybrid  : nhu pipeline, nhung probe toan bo (sua Van de 1)
  bm25    : chi diem BM25
  vector  : chi diem vector
Cach tinh diem sao lai Y NGUYEN tu hybrid_search (chuan hoa theo diem cao
nhat cua chinh no, sap xep theo (tong, bm25)), de khong vo tinh do mot thu
khac roi quy cho ham goc.

KHONG co tieu chi nghiem thu o day: day la phep do CHAN DOAN de biet co che,
khong phai de quyet dinh nhan hay bo v2. Quyet dinh do da xong o Buoc 19.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 55_ablate_kb_v2.py > step20_ablation.txt
--------------------------------------------------------------------
"""

import argparse
import importlib.util
import json
import logging
import statistics
import sys

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

ALWAYS = (lambda m: True)   # buoc n_probe = toan bo bang, khong loai bo gi


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def scores(hr, index, query):
    """Tinh rieng diem vector va diem BM25, chuan hoa GIONG hybrid_search.
    Probe toan bo bang (khong bi gioi han 30)."""
    n = index.collection.count()
    vec = index.collection.query(query_texts=[query], n_results=n)
    vec_ids, vec_dist = vec["ids"][0], vec["distances"][0]
    cand = [(i, 1.0 - d) for i, d in zip(vec_ids, vec_dist)]
    vmax = max((s for _, s in cand), default=1.0) or 1.0
    vs = {i: s / vmax for i, s in cand}

    raw = index.bm25.get_scores(hr.tokenize(query))
    bc = [(index.ids[i], raw[i]) for i in range(len(index.ids)) if raw[i] > 0]
    bmax = max((s for _, s in bc), default=1.0) or 1.0
    bs = {i: s / bmax for i, s in bc}
    return vs, bs


def ranked(index, vs, bs, mode):
    if mode == "hybrid":
        ids = set(vs) | set(bs)
        key = lambda i: (vs.get(i, 0.0) + bs.get(i, 0.0), bs.get(i, 0.0))
    elif mode == "bm25":
        ids = set(bs)
        key = lambda i: (bs[i],)
    else:
        ids = set(vs)
        key = lambda i: (vs[i],)
    order = sorted(ids, key=key, reverse=True)
    i2m = {d: m for d, m in zip(index.ids, index.metadatas)}
    return [i2m[d]["technique_id"] for d in order]


def fam_rank(ids, gt):
    fam = gt.split(".")[0]
    return next((i + 1 for i, t in enumerate(ids) if t.split(".")[0] == fam), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", nargs="+", default=["knowledge_base/ground_truth_mordor.csv",
                                                "knowledge_base/ground_truth_v2_nohint.csv"])
    ap.add_argument("--out", default="knowledge_base/step20_ablation.json")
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
    names = {c.name for c in client.list_collections()}
    if "mitre_techniques_v2" not in names:
        print("[!] Chua co 'mitre_techniques_v2'. Chay 53_index_kb_v2.py truoc.")
        return

    v1 = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=emb))
    v2 = hr.CollectionIndex(client.get_collection("mitre_techniques_v2", embedding_function=emb))
    print(f"[+] v1 {len(v1.ids)} Technique  |  v2 {len(v2.ids)} Technique")
    print("[+] Da sua loi do: probe toan bo bang thay vi 30 tai lieu")
    print("[+] Phep do CHAN DOAN - khong co tieu chi nghiem thu\n")

    # Doi chieu truc tiep: hang hybrid THAT vs hang bi gioi han 30 (nhu cu)
    out, agg = [], {}
    for gt_file in args.gt:
        try:
            df = pd.read_csv(gt_file, encoding="utf-8-sig",
                             keep_default_na=False, na_values=[])
        except FileNotFoundError:
            print(f"[!] Khong tim thay {gt_file} - bo qua\n")
            continue
        idx = [i for i in df.index if df.at[i, "technique_id"].strip().lower() != "none"]
        print("=" * 104)
        print(f"TAP: {gt_file}   ({len(idx)} phien)")
        print("=" * 104)
        print(f"{'phien':>30} {'nhan':>10} | {'hybrid v1':>9} {'hybrid v2':>9} | "
              f"{'bm25 v1':>8} {'bm25 v2':>8} | {'vector v1':>9} {'vector v2':>9} | {'cu(30) v1':>9}")

        acc = {k: [] for k in ("h1", "h2", "b1", "b2", "x1", "x2", "old1")}
        for i in idx:
            gt = df.at[i, "technique_id"].strip()
            text = df.at[i, "log_excerpt"]
            sid = str(df.at[i, "session_id"])[:30]
            r = {}
            for lab, index in (("1", v1), ("2", v2)):
                vs, bs = scores(hr, index, text)
                r["h" + lab] = fam_rank(ranked(index, vs, bs, "hybrid"), gt)
                r["b" + lab] = fam_rank(ranked(index, vs, bs, "bm25"), gt)
                r["x" + lab] = fam_rank(ranked(index, vs, bs, "vector"), gt)
            # Cach goi cu (bi gioi han 30) de thay ro loi do anh huong the nao
            old = [q["metadata"]["technique_id"]
                   for q in hr.hybrid_search(v1, text, top_k=1500)]
            r["old1"] = fam_rank(old, gt)

            for k, v in r.items():
                if v:
                    acc[k].append(v)
            f = lambda k: str(r[k] or "-")
            print(f"{sid:>30} {gt:>10} | {f('h1'):>9} {f('h2'):>9} | "
                  f"{f('b1'):>8} {f('b2'):>8} | {f('x1'):>9} {f('x2'):>9} | {f('old1'):>9}")
            out.append(dict(gt_file=gt_file, session_id=sid, gt=gt, **r))

        med = {k: (statistics.median(v) if v else None) for k, v in acc.items()}
        in8 = {k: sum(1 for x in acc[k] if x <= 8) for k in acc}
        agg[gt_file] = {"n": len(idx), "trung_vi": med, "top8": in8}
        print(f"\n  Top-8 cung ho:")
        print(f"     hybrid (probe day du) : v1 {in8['h1']}/{len(idx)}  ->  v2 {in8['h2']}/{len(idx)}")
        print(f"     chi BM25              : v1 {in8['b1']}/{len(idx)}  ->  v2 {in8['b2']}/{len(idx)}")
        print(f"     chi vector            : v1 {in8['x1']}/{len(idx)}  ->  v2 {in8['x2']}/{len(idx)}")
        print(f"     cach goi CU (probe 30): v1 {in8['old1']}/{len(idx)}  (de doi chieu loi do)")
        print(f"  Hang trung vi:")
        print(f"     hybrid : v1 {med['h1']}  ->  v2 {med['h2']}")
        print(f"     bm25   : v1 {med['b1']}  ->  v2 {med['b2']}")
        print(f"     vector : v1 {med['x1']}  ->  v2 {med['x2']}")
        print(f"     cu(30) : v1 {med['old1']}\n")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"tong_ket": agg, "rows": out}, f, ensure_ascii=False, indent=2)

    print("=" * 104)
    print("CACH DOC KET QUA")
    print("=" * 104)
    print("  1. So sanh cot 'hybrid v1' voi cot 'cu(30) v1': chenh lech la do loi do")
    print("     cua toi o Buoc 16-19. Neu chenh lech lon thi moi hang sau toi da bao")
    print("     cao o cac buoc do deu phai doc lai la 'hang BM25', khong phai hybrid.")
    print()
    print("  2. So sanh muc cai thien v1->v2 giua 'chi BM25' va 'chi vector':")
    print("     - Neu BM25 cai thien nhieu hon -> co che la khop tu khoa (ma su kien,")
    print("       ten nguon log). Huong cai tien tiep theo: them tu vung, dong nghia.")
    print("     - Neu vector cai thien nhieu hon -> co che la ngu nghia van hanh.")
    print("       Huong cai tien tiep theo: viet lai mo ta theo ngon ngu van hanh,")
    print("       hoac doi model embedding.")
    print("     - Neu ca hai deu cai thien -> noi dung ca hai, khong chon mot.")
    print()
    print("  Du ket qua the nao, quyet dinh nhan v2 o Buoc 19 KHONG doi: tieu chi do")
    print("  dua tren top-8, va top-8 khong bi loi probe-30 lam sai lech nhu cac hang")
    print("  sau. Nhung CACH GIAI THICH trong bao cao thi phai sua theo so o day.")


if __name__ == "__main__":
    main()
