# -*- coding: utf-8 -*-
"""
70_demo_truc_tiep.py  --  Demo chay truc tiep tren bo danh gia dong nhat v3.

Thay cho 19_live_demo.py va 25_streamlit_demo.py. Hai ban cu lay vi du tu bo
danh gia 72 phien, la bo da bi tuyen la do sai thu o Muc 7.1 cua bao cao, va
ban tom tat cua bo do con chua cau ro ri nhan. Dung lai hai ban cu la dang
trinh dien chinh cai loi da bi rut lai. Ban nay chi dung bo v3 da va ro ri.

Script khong viet lai logic phan tich: no goi dung cac ham trong
12_hybrid_retrieval.py va 13_grounded_prompting.py.

Cach chay (can Ollama dang bat):
    python 70_demo_truc_tiep.py                 # chon cua so tu menu
    python 70_demo_truc_tiep.py --idx 54        # chay thang mot cua so
    python 70_demo_truc_tiep.py --tep log.txt   # chay tren log cua rieng ban

CANH BAO khi demo truoc hoi dong: ket qua co the KHAC voi so tren slide. Muc
7.6 do duoc rang cung mot cau hinh tren cung 50 cua so cho 26 cua so doi du
doan giua hai lan chay, du nhiet do bang 0. Neu can mot ban chac chac khong
doi, dung ban demo phat lai dung 69_ghi_vet_demo.py.
"""
import argparse
import importlib.util
import sys
import time

CHROMA_DB_DIR = "./chroma_db"
EMBEDDING_MODEL = "nomic-embed-text"
GT = "knowledge_base/ground_truth_v3_homogeneous.csv"

# Bon cua so nay duoc chon tu ket qua da ghi, moi cua so minh hoa mot y cua
# bao cao. Khong phai cua so "dep nhat" - gom ca cac truong hop that bai.
GOI_Y = {
    4:  "Phan cap tra dung T1071.001; RAG phang do du, tra Uncertain (Muc 6.3)",
    5:  "Cung cau hinh phan cap: lan mot dung, lan hai sai thanh T1571 (Muc 7.6)",
    2:  "RAG phang doi du doan giua hai lan chay (Muc 7.6)",
    54: "Cua so LANH TINH bi gan T1071.001 - nut that bieu dien (Muc 8.2)",
}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def banner():
    print("=" * 76)
    print(" DEMO HE THONG ANH XA LOG -> MITRE ATT&CK  (bo danh gia dong nhat v3)")
    print("=" * 76)
    print(" Ba dieu phai noi truoc khi bam chay, vi chung da duoc do:")
    print("  1. Cong Triage cho qua 0/150 cua so tren bo v3. Demo nay BO QUA cong")
    print("     Triage o khau anh xa, dung quy uoc cua Muc 5.3, nhung van goi cong")
    print("     va in ra quyet dinh that cua no.")
    print("  2. Lop duong cua bo danh gia chi mang MOT ky thuat: T1071.001.")
    print("  3. Ket qua co the khac giua cac lan chay: 26/50 cua so doi du doan")
    print("     giua hai lan chay, du nhiet do bang 0 (Muc 7.6).")
    print("=" * 76)
    print()


def in_ung_vien(items, loai, n=8):
    for k, r in enumerate(items[:n], 1):
        md = r.get("metadata", {})
        ma = md.get("technique_id") or md.get("tactic_id")
        ten = md.get("technique_name") or md.get("tactic_name")
        rr = r.get("rerank_score")
        print("    %2d. %-12s %-42s diem=%.3f%s" % (
            k, ma, str(ten)[:42], r.get("score", 0),
            "  rerank=%.3f" % rr if rr is not None else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idx", type=int, default=None)
    ap.add_argument("--tep", default=None, help="Tep van ban chua log cua rieng ban")
    ap.add_argument("--gt", default=GT)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--top-techniques", type=int, default=8)
    ap.add_argument("--pool", type=int, default=15)
    args = ap.parse_args()

    banner()

    import chromadb
    import ollama
    import pandas as pd
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    MODEL, NUM_CTX = gp.LLM_MODEL, 8192
    TOP, POOL = args.top_techniques, args.pool

    if args.tep:
        text = open(args.tep, encoding="utf-8").read().strip()
        nhan_that, mo_ta = "(khong biet)", "log do nguoi dung cung cap"
    else:
        df = pd.read_csv(args.gt, encoding="utf-8-sig",
                         keep_default_na=False, na_values=[])
        i = args.idx
        if i is None:
            print(" Chon mot cua so:")
            for k, v in GOI_Y.items():
                nhan = str(df.at[k, "technique_id"]).strip() if k in df.index else "?"
                print("   [%2d] nhan that = %-10s  %s" % (k, nhan, v))
            try:
                i = int(input("\n Nhap chi so cua so (hoac Enter de lay 4): ") or "4")
            except (EOFError, KeyboardInterrupt):
                print("\n Da huy."); return
        if i not in df.index:
            sys.exit(" [!] Chi so %s khong co trong %s" % (i, args.gt))
        text = str(df.at[i, "log_excerpt"])
        nhan_that = str(df.at[i, "technique_id"]).strip()
        mo_ta = GOI_Y.get(i, "cua so trong bo danh gia v3")
        print(" Cua so idx %d | %s" % (i, df.at[i, "session_id"]))
        print(" %s" % mo_ta)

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

    print("\n" + "-" * 76)
    print(" KHAU 1 + 2 - Log dau vao sau khi chuan hoa va tom tat (%d ky tu)" % len(text))
    print("-" * 76)
    print(" " + text.replace("\n", "\n "))

    print("\n" + "-" * 76)
    print(" KHAU 3 - Cong Triage")
    print("-" * 76)
    t0 = time.time()
    try:
        susp = bool(gp.run_triage_check(text))
    except Exception as e:
        susp = None
        print(" Loi khi goi cong Triage: %s" % type(e).__name__)
    print(" Quyet dinh that cua cong: cho qua = %s   (%.1f giay)"
          % (susp, time.time() - t0))
    if susp is False:
        print(" Day dung la hanh vi da do: cong cho qua 0/150 cua so tren bo v3.")
        print(" Neu dung dung cong nay thi do phu bang 0. Demo di tiep voi cong")
        print(" duoc bo qua, de con do duoc khau anh xa.")

    for ten in ("B'", "C'"):
        print("\n" + "-" * 76)
        print(" KHAU 4 + 5 - Cau hinh %s (%s)"
              % (ten, "RAG phang, khong loc Tactic" if ten == "B'"
                 else "RAG phan cap, loc Tactic truoc"))
        print("-" * 76)
        t1 = time.time()
        if ten == "B'":
            cands = hr.hybrid_search(tec, text, top_k=POOL)
            techs = hr.rerank_candidates(text, cands, ranker, TOP)
            tactics = []
            print(" Do sau thu: 30 muc (mac dinh khi khong truyen filter_fn)")
        else:
            ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP,
                                           reranker=ranker, rerank_pool_size=POOL)
            techs, tactics = ret["techniques"], ret["tactics"]
            print(" Do sau thu: 697 muc (toan kho, vi co filter_fn)")
            print(" Tactic duoc chon truoc:")
            in_ung_vien(tactics, "tactic", 2)
        print(" Tam ung vien Technique dua vao prompt:")
        in_ung_vien(techs, "technique", TOP)

        iocs = hr.lookup_iocs_in_text(ioc, text)
        nist_r = hr.hybrid_search(nist, text, top_k=2)
        prompt = gp.build_grounded_prompt(text, tactics, techs, iocs, nist_r)
        print(" IoC khop: %d  |  Prompt: %d ky tu" % (len(iocs), len(prompt)))

        r = llm.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                     format="json", options=OPTS)
        tho = r["message"]["content"]
        doc = gp.parse_llm_json(tho)
        sau = gp.enforce_grounding(dict(doc), techs) if "error" not in doc else doc
        pred = str(sau.get("technique_id", "error")).strip()
        truoc = str(doc.get("technique_id", "")).strip()

        print("\n Mo hinh tra ve: %s" % tho.strip()[:600])
        if truoc and truoc != pred:
            print(" Tang rang buoc thu ba da ghi de '%s' thanh '%s' vi no khong"
                  " nam trong tam ung vien." % (truoc, pred))
        print(" => DU DOAN: %-14s | NHAN THAT: %-14s | %s   (%.1f giay)"
              % (pred, nhan_that, "KHOP" if pred == nhan_that else "LECH",
                 time.time() - t1))

    print("\n" + "=" * 76)
    print(" Nhac lai de khong noi qua: con so tren mot cua so khong phai ket qua")
    print(" cua he thong. Ket qua day du nam o Chuong 6, va phat bieu trung thuc")
    print(" ve kha nang van hanh nam o Muc 8.1: hien chua co diem van hanh nao")
    print(" dung duoc.")
    print("=" * 76)


if __name__ == "__main__":
    main()
