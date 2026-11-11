# -*- coding: utf-8 -*-
"""
53_index_kb_v2.py
--------------------------------------------------------------------
GD5 - Buoc 19 (phan 1/2): LAM GIAU CO SO TRI THUC bang TU VUNG PHAT HIEN
cua MITRE, roi index vao MOT COLLECTION MOI.

VI SAO: Buoc 17 da chung minh chi muc va embedding hoat dong binh thuong
(truy van bang chinh ten ky thuat -> hang 1 cho ca 18/18 phien), nhung van
ban log Windows ("failed logon EventID 4625 x7") khong bac duoc cau noi sang
van phong mo ta cua MITRE ("adversaries may use brute force techniques...").
Nguyen nhan la KHOANG CACH TU VUNG, khong phai chi muc hong. Cach xu ly dung
huong la dua tu vung cua log VAO co so tri thuc.

MOT DIEU PHAI NOI RO - GIA DINH BAN DAU CUA TOI DA SAI:
Ke hoach ban dau cua toi la lay hai truong 'x_mitre_data_sources' va
'x_mitre_detection' cua doi tuong attack-pattern trong bo STIX. Khi tai bo
STIX hien hanh ve va dem, hai truong nay con 0/697 doi tuong - MITRE DA BO
chung trong lan tai co cau nam 2025. Neu toi cu viet script theo ke hoach cu
thi no se chay xong ma khong them duoc gi, va con so "khong cai thien" se la
do script sai, khong phai do y tuong sai.

Cau truc hien hanh la mot do thi:
    x-mitre-analytic  --(thuoc)-->  x-mitre-detection-strategy
    x-mitre-detection-strategy  --(detects)-->  attack-pattern
Trong do doi tuong 'analytic' chua dung thu toi can:
  - 'description': mo ta hanh vi can phat hien, bang ngon ngu van hanh
  - 'x_mitre_log_source_references': ten nguon log + channel cu the, vi du
       {'name': 'WinEventLog:Security', 'channel': 'EventCode=4776, 4625'}
Do la dung tu vung xuat hien trong log. Vi du T1110 (Brute Force) co
'EventCode=4776, 4625' - trong khi van ban phien Mordor T1110 ghi "failed
logon (EventID 4625) x7". Tokenizer o 12_hybrid_retrieval.py tach theo
[a-z0-9]+ nen ca hai deu sinh ra token '4625', va BM25 khop duoc.

Do vay file nay dung detection-strategy + analytic thay cho hai truong cu.
Do lieu da duoc rut trich san ra knowledge_base/mitre_detection_v2.json
(697/697 Technique co mo ta phat hien, 652/697 co ten nguon log).

AN TOAN:
  - KHONG ghi de mitre_knowledge_base.json.
  - KHONG ghi de collection 'mitre_techniques'. Tao collection MOI
    'mitre_techniques_v2'. Neu phep do o Buoc 19 that bai thi chi can xoa
    collection moi, khong co gi phai hoan tac.

GIOI HAN DAT RA TRUOC KHI DO (de khong bi coi la hieu chinh theo tap kiem thu):
  DETECT_DESC_MAXLEN = 600 ky tu cho phan mo ta phat hien. Con so nay chon
  mot lan truoc khi do, bang khoang 3/4 do dai mo ta goc (800), va KHONG
  duoc chinh lai sau khi nhin ket qua. Neu toi chinh no de so dep hon thi
  do la hieu chinh theo tap kiem thu, khong phai cai tien.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 53_index_kb_v2.py > step19_index_v2.txt
--------------------------------------------------------------------
"""

import json
import sys

import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

KB_FILE = "knowledge_base/mitre_knowledge_base.json"
DETECT_FILE = "knowledge_base/mitre_detection_v2.json"
CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
NEW_COLLECTION = "mitre_techniques_v2"
OLD_COLLECTION = "mitre_techniques"

DETECT_DESC_MAXLEN = 600     # dat ra truoc khi do, khong chinh lai
LOG_SOURCE_MAX = 8           # so nguon log toi da ghi vao van ban
BATCH_SIZE = 50


def build_detect_block(entry):
    """Sinh phan van ban phat hien cho mot Technique. Tra ve chuoi rong neu
    khong co du lieu (45/697 Technique khong co nguon log)."""
    if not entry:
        return ""
    parts = []
    strat = "; ".join(entry.get("chien_luoc", [])[:3])
    if strat:
        parts.append(f"Chien luoc phat hien (Detection strategy): {strat}")

    logs = entry.get("nguon_log", [])[:LOG_SOURCE_MAX]
    if logs:
        parts.append(f"Nguon log va ma su kien (Log sources): {'; '.join(logs)}")

    desc = " ".join(entry.get("phan_tich", []))
    if desc:
        parts.append(f"Dau hieu can tim trong log (Detection analytics): "
                     f"{desc[:DETECT_DESC_MAXLEN]}")
    return "\n".join(parts)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    with open(KB_FILE, "r", encoding="utf-8") as f:
        kb = json.load(f)
    with open(DETECT_FILE, "r", encoding="utf-8") as f:
        detect = json.load(f)
    print(f"[+] Co so tri thuc goc: {len(kb['techniques'])} Technique")
    print(f"[+] Du lieu phat hien  : {len(detect)} Technique")
    print(f"[+] Gioi han dat ra truoc: mo ta phat hien <= {DETECT_DESC_MAXLEN} ky tu, "
          f"<= {LOG_SOURCE_MAX} nguon log\n")

    documents, metadatas, ids = [], [], []
    n_enriched, n_missing, extra_chars = 0, [], 0

    for tech in kb["techniques"]:
        tid = tech["technique_id"]
        mitigation_text = "; ".join(
            f"{m['mitigation_id']}: {m['name']}" for m in tech.get("mitigations", [])
        ) or "Khong co Mitigation duoc ghi nhan"
        parent_note = (f"(Sub-technique cua {tech['parent_technique_id']})"
                       if tech.get("is_subtechnique") else "")

        # Giong HOAN TOAN van ban cua 09_chunk_and_index_mitre.py, chi THEM
        # mot khoi phat hien o cuoi. Giu nguyen phan dau de so sanh v1/v2 chi
        # khac nhau o DUNG mot thu: co tu vung phat hien hay khong.
        text = (
            f"Technique: {tech['name']} ({tid}) {parent_note}\n"
            f"Mo ta: {tech['description']}\n"
            f"Cac nen tang anh huong: {', '.join(tech.get('platforms', []))}\n"
            f"Bien phap giam thieu (Mitigation): {mitigation_text}"
        )
        block = build_detect_block(detect.get(tid))
        if block:
            text += "\n" + block
            n_enriched += 1
            extra_chars += len(block)
        else:
            n_missing.append(tid)

        documents.append(text)
        metadatas.append({
            "doc_type": "child_technique",
            "technique_id": tid,
            "technique_name": tech["name"],
            "is_subtechnique": tech.get("is_subtechnique", False),
            "parent_technique_id": tech.get("parent_technique_id") or "",
            "tactics": ",".join(tech.get("tactics", [])),
            "co_tu_vung_phat_hien": bool(block),
        })
        ids.append(f"technique_{tid}")

    print(f"[+] Da lam giau {n_enriched}/{len(documents)} Technique")
    print(f"    trung binh them {extra_chars / max(n_enriched, 1):.0f} ky tu moi Technique")
    if n_missing:
        print(f"[!] {len(n_missing)} Technique KHONG co du lieu phat hien, giu nguyen "
              f"van ban v1: {', '.join(n_missing[:12])}"
              f"{' ...' if len(n_missing) > 12 else ''}")

    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    old = {c.name for c in client.list_collections()}
    if OLD_COLLECTION not in old:
        print(f"\n[!] Khong thay collection '{OLD_COLLECTION}'. Dung lai - "
              f"phai co ban v1 de so sanh.")
        return
    if NEW_COLLECTION in old:
        print(f"\n[*] Collection '{NEW_COLLECTION}' da ton tai - xoa de index lai "
              f"tu dau (collection v1 KHONG bi anh huong).")
        client.delete_collection(NEW_COLLECTION)

    emb = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    col = client.create_collection(name=NEW_COLLECTION, embedding_function=emb)
    print(f"\n[*] Index {len(documents)} Technique vao '{NEW_COLLECTION}' "
          f"(goi Ollama embedding tung lo {BATCH_SIZE}, co the mat vai phut)...")
    for i in range(0, len(documents), BATCH_SIZE):
        col.upsert(documents=documents[i:i + BATCH_SIZE],
                   metadatas=metadatas[i:i + BATCH_SIZE],
                   ids=ids[i:i + BATCH_SIZE])
        print(f"    ... {min(i + BATCH_SIZE, len(documents))}/{len(documents)}")

    print(f"\n[+] Xong. '{NEW_COLLECTION}': {col.count()} document")
    print(f"[+] '{OLD_COLLECTION}' van con: "
          f"{client.get_collection(OLD_COLLECTION, embedding_function=emb).count()} document "
          f"(khong bi sua)")

    # In ra mot vi du de kiem tra bang mat, khong phai de do
    for tid in ("T1110", "T1071.001"):
        k = next((j for j, m in enumerate(metadatas) if m["technique_id"] == tid), None)
        if k is not None:
            print("\n" + "=" * 74)
            print(f"VAN BAN v2 CUA {tid} (de kiem tra bang mat)")
            print("=" * 74)
            print(documents[k][:1400])

    print("\n[i] Buoc tiep theo: chay 54_measure_kb_v2.py de do v1 va v2 tren CA HAI")
    print("    tap. CHUA sua gi trong pipeline cho den khi co so do.")


if __name__ == "__main__":
    main()
