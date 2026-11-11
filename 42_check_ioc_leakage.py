# -*- coding: utf-8 -*-
"""
42_check_ioc_leakage.py   (CHI DOC - khong ghi/sua file nao)
--------------------------------------------------------------------
Kiem tra 3 nghi van ve ro ri thong tin trong co so tri thuc RAG:

  (1) Dia chi IP C2 (45.77.65.211) co nam san trong knowledge_base/offline_iocs.csv
      hay khong. Neu co, he thong co the "phat hien" chi bang tra cuu IP, khong can
      hieu hanh vi -> phai noi dung nhu vay trong bao cao.

  (2) Truy van collection 'iocs' bang chinh IP do VA in ra KHOANG CACH (distance).
      Luu y quan trong: ChromaDB LUON tra ve k lang gieng gan nhat, ke ca khi IP
      khong he co trong du lieu. Vi vay ham sanity_check o script 10 (dong 171-176)
      KHONG the ket luan duoc gi neu khong nhin khoang cach. Script nay in khoang
      cach de phan biet "khop that" voi "chi la lang gieng gan nhat".

  (3) Collection 'logs_chunks' (tri thuc RAG tu log) co bao nhieu chunk chua cau
      ket luan C2 da bi chung minh la ro ri nhan o Buoc 5.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 42_check_ioc_leakage.py > step7_ioc_check.txt
--------------------------------------------------------------------
"""

import os

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
IOC_FILE = "knowledge_base/offline_iocs.csv"
GT_V2 = "knowledge_base/ground_truth_v2_nohint.csv"

C2_IP = "45.77.65.211"
HOST_IPS = ["10.0.1.100", "10.0.1.101", "10.0.2.107", "10.0.2.109"]
SENT_KEY = "command-and-control (C2) beaconing behavior"


def show(res, n=5):
    docs = res["documents"][0][:n]
    dists = (res.get("distances") or [[None] * len(docs)])[0][:n]
    metas = res["metadatas"][0][:n]
    for d, dist, m in zip(docs, dists, metas):
        dtxt = f"{dist:.4f}" if isinstance(dist, (int, float)) else "?"
        print(f"    [kc={dtxt}] {str(d)[:150].replace(chr(10), ' | ')}")
        print(f"              meta={ {k: str(v)[:40] for k, v in m.items()} }")


def main():
    print("=" * 70)
    print("(1) TIM IP TRUC TIEP TRONG FILE IOC")
    print("=" * 70)
    if not os.path.exists(IOC_FILE):
        print(f"[!] Khong tim thay {IOC_FILE}")
    else:
        ioc = pd.read_csv(IOC_FILE, encoding="utf-8-sig", keep_default_na=False, na_values=[])
        print(f"[+] {len(ioc)} dong IOC, cot: {list(ioc.columns)}")
        print(ioc["indicator_type"].value_counts().to_string())
        blob = ioc.astype(str).agg(" ".join, axis=1)
        for ip in [C2_IP] + HOST_IPS:
            hit = ioc[blob.str.contains(ip, regex=False)]
            print(f"\n  {ip}: {len(hit)} dong khop")
            for _, r in hit.head(5).iterrows():
                print(f"      type={r['indicator_type']} indicator={r['indicator']} "
                      f"pulse={str(r.get('pulse_name', ''))[:50]}")
        exact = ioc[ioc["indicator"].astype(str).str.strip() == C2_IP]
        print(f"\n[KET LUAN (1)] IP C2 {C2_IP} "
              f"{'CO' if len(exact) else 'KHONG'} nam trong danh sach indicator.")

    print("\n" + "=" * 70)
    print("(2) TRUY VAN COLLECTION 'iocs' - CO IN KHOANG CACH")
    print("=" * 70)
    emb = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    print("Cac collection hien co:", [c.name for c in client.list_collections()])

    try:
        iocs = client.get_collection("iocs", embedding_function=emb)
        print(f"\n'iocs': {iocs.count()} document")
        print(f"\n  Truy van bang chinh IP C2 ('{C2_IP}'):")
        show(iocs.query(query_texts=[C2_IP], n_results=5))
        print(f"\n  Truy van bang mot IP KHONG LIEN QUAN ('203.0.113.77' - dia chi tai lieu, "
              f"chac chan khong co that):")
        show(iocs.query(query_texts=["203.0.113.77"], n_results=5))
        print("\n  [Cach doc] Neu khoang cach cua 2 truy van tren XAP XI NHAU thi ket qua")
        print("  cua truy van IP C2 chi la lang gieng gan nhat, KHONG phai khop that.")

        if os.path.exists(GT_V2):
            gt = pd.read_csv(GT_V2, encoding="utf-8-sig", keep_default_na=False, na_values=[])
            atk = gt[gt["technique_id"].str.strip().str.lower() != "none"]
            if len(atk):
                text = atk.iloc[0]["log_excerpt"]
                print(f"\n  Truy van bang van ban phien tan cong dau tien (v2, khong co cau ket luan):")
                show(iocs.query(query_texts=[text], n_results=5))
    except Exception as e:
        print("[!] Loi khi truy van 'iocs':", e)

    print("\n" + "=" * 70)
    print("(3) COLLECTION 'logs_chunks': BAO NHIEU CHUNK CHUA CAU KET LUAN C2")
    print("=" * 70)
    try:
        lc = client.get_collection("logs_chunks", embedding_function=emb)
        total = lc.count()
        got = lc.get(include=["documents", "metadatas"])
        docs, metas = got["documents"], got["metadatas"]
        n_sent = sum(1 for d in docs if SENT_KEY in str(d))
        n_sum = sum(1 for d in docs if str(d).startswith("Network traffic summary"))
        print(f"'logs_chunks': {total} document")
        print(f"  chunk la ban tom tat luu luong mang : {n_sum}")
        print(f"  chunk chua cau ket luan C2          : {n_sent}")
        st = {}
        for d, m in zip(docs, metas):
            k = str(m.get("source_type", "?"))
            st.setdefault(k, [0, 0])
            st[k][0] += 1
            if SENT_KEY in str(d):
                st[k][1] += 1
        print("  theo source_type (tong / co cau ket luan):")
        for k, (a, b) in sorted(st.items()):
            print(f"    {k:>55s}: {a:>5} / {b}")
    except Exception as e:
        print("[!] Loi khi doc 'logs_chunks':", e)

    print("\n[+] Xong (chi doc). Gui toan bo output vao chat.")


if __name__ == "__main__":
    main()
