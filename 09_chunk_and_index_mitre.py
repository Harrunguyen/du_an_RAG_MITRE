"""
GD2 - Buoc 2.2 + dau Buoc 2.4: Hierarchical Parent-Child Chunking cho tri
thuc MITRE ATT&CK, va index vao ChromaDB.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Dau vao: knowledge_base/mitre_knowledge_base.json (tao o GD1, Buoc 3)

Dau ra: ChromaDB persistent tai ./chroma_db voi 2 collection:
    - mitre_tactics    (Parent - ngu canh rong, dung khi retrieval tang 1)
    - mitre_techniques (Child  - Technique + Sub-technique, dung khi
                         retrieval tang 2, da loc theo Tactic o tang 1)

Cach chay:
    pip install chromadb requests
    ollama pull nomic-embed-text        (chi can lam 1 lan)
    ollama serve                        (dam bao Ollama dang chay)
    python 09_chunk_and_index_mitre.py
"""

import json

import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

KB_FILE = "knowledge_base/mitre_knowledge_base.json"
CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"


def load_knowledge_base(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_parent_documents(kb: dict) -> tuple[list[str], list[dict], list[str]]:
    """
    Xay dung PARENT document - moi Tactic la 1 chunk, chua ngu canh rong:
    ten, mo ta, va danh sach ten cac Technique con (giup mo hinh nam duoc
    "buc tranh lon" cua Tactic truoc khi di sau vao tung Technique).
    """
    documents, metadatas, ids = [], [], []

    for tactic in kb["tactics"]:
        technique_names = ", ".join(t["name"] for t in tactic["techniques"][:15])
        text = (
            f"Tactic: {tactic['name']} ({tactic['tactic_id']})\n"
            f"Mo ta: {tactic['description']}\n"
            f"Cac Technique thuoc Tactic nay bao gom: {technique_names}"
        )
        documents.append(text)
        metadatas.append({
            "doc_type": "parent_tactic",
            "tactic_id": tactic["tactic_id"],
            "tactic_name": tactic["name"],
            "shortname": tactic["shortname"],
        })
        ids.append(f"tactic_{tactic['tactic_id']}")

    return documents, metadatas, ids


def build_child_documents(kb: dict) -> tuple[list[str], list[dict], list[str]]:
    """
    Xay dung CHILD document - moi Technique/Sub-technique la 1 chunk rieng,
    kem Mitigation lien quan. Day la don vi chinh dung de vector match khi
    retrieval tang 2 (sau khi da loc theo Tactic o tang 1).
    """
    documents, metadatas, ids = [], [], []

    for tech in kb["techniques"]:
        mitigation_text = "; ".join(
            f"{m['mitigation_id']}: {m['name']}" for m in tech.get("mitigations", [])
        ) or "Khong co Mitigation duoc ghi nhan"

        parent_note = (
            f"(Sub-technique cua {tech['parent_technique_id']})"
            if tech.get("is_subtechnique") else ""
        )

        text = (
            f"Technique: {tech['name']} ({tech['technique_id']}) {parent_note}\n"
            f"Mo ta: {tech['description']}\n"
            f"Cac nen tang anh huong: {', '.join(tech.get('platforms', []))}\n"
            f"Bien phap giam thieu (Mitigation): {mitigation_text}"
        )
        documents.append(text)
        metadatas.append({
            "doc_type": "child_technique",
            "technique_id": tech["technique_id"],
            "technique_name": tech["name"],
            "is_subtechnique": tech.get("is_subtechnique", False),
            "parent_technique_id": tech.get("parent_technique_id") or "",
            # Luu ca danh sach Tactic ma Technique nay thuoc ve, dang chuoi
            # cach nhau dau phay (ChromaDB metadata khong ho tro list truc tiep)
            "tactics": ",".join(tech.get("tactics", [])),
        })
        ids.append(f"technique_{tech['technique_id']}")

    return documents, metadatas, ids


def index_to_chromadb(
    parent_docs, parent_meta, parent_ids,
    child_docs, child_meta, child_ids,
) -> None:
    print(f"[*] Ket noi ChromaDB tai: {CHROMA_DB_DIR}")
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)

    print("[*] Tao/mo collection 'mitre_tactics' (Parent)...")
    tactics_collection = client.get_or_create_collection(
        name="mitre_tactics", embedding_function=embedding_fn
    )
    print(f"    -> dang index {len(parent_docs)} Tactic...")
    tactics_collection.upsert(documents=parent_docs, metadatas=parent_meta, ids=parent_ids)

    print("[*] Tao/mo collection 'mitre_techniques' (Child)...")
    techniques_collection = client.get_or_create_collection(
        name="mitre_techniques", embedding_function=embedding_fn
    )
    print(f"    -> dang index {len(child_docs)} Technique/Sub-technique "
          f"(co the mat vai phut vi phai goi Ollama embedding tung batch)...")
    # Chia batch de tranh 1 request qua lon toi Ollama
    BATCH_SIZE = 50
    for i in range(0, len(child_docs), BATCH_SIZE):
        techniques_collection.upsert(
            documents=child_docs[i:i + BATCH_SIZE],
            metadatas=child_meta[i:i + BATCH_SIZE],
            ids=child_ids[i:i + BATCH_SIZE],
        )
        print(f"       ... da index {min(i + BATCH_SIZE, len(child_docs))}/{len(child_docs)}")

    print(f"\n[+] Hoan tat. Tactic collection: {tactics_collection.count()} document")
    print(f"[+] Hoan tat. Technique collection: {techniques_collection.count()} document")


def sanity_check_retrieval() -> None:
    """Thu truy van mau (2 phien ban: tieng Viet va tieng Anh) de xac dinh
    xem chat luong retrieval kem co phai do bat dong ngon ngu (query tieng
    Viet vs tai lieu tieng Anh) hay khong."""
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)

    tactics_collection = client.get_collection("mitre_tactics", embedding_function=embedding_fn)
    techniques_collection = client.get_collection("mitre_techniques", embedding_function=embedding_fn)

    queries = {
        "Tieng Viet": "brute force dang nhap danh cap tai khoan",
        "Tieng Anh":  "attacker repeatedly guesses passwords to gain unauthorized access to accounts",
    }

    for label, q in queries.items():
        print(f"\n[*] Truy van ({label}): '{q}'")
        result = tactics_collection.query(query_texts=[q], n_results=3)
        print("    Tactic:")
        for meta in result["metadatas"][0]:
            print(f"      -> [{meta['tactic_id']}] {meta['tactic_name']}")

        result = techniques_collection.query(query_texts=[q], n_results=3)
        print("    Technique:")
        for meta in result["metadatas"][0]:
            print(f"      -> [{meta['technique_id']}] {meta['technique_name']}")


def main():
    print(f"[*] Doc knowledge base tu: {KB_FILE}")
    kb = load_knowledge_base(KB_FILE)
    print(f"[+] Da nap {len(kb['tactics'])} Tactic, {len(kb['techniques'])} Technique")

    parent_docs, parent_meta, parent_ids = build_parent_documents(kb)
    child_docs, child_meta, child_ids = build_child_documents(kb)

    print(f"[+] Da xay dung {len(parent_docs)} Parent document (Tactic)")
    print(f"[+] Da xay dung {len(child_docs)} Child document (Technique/Sub-technique)")

    index_to_chromadb(parent_docs, parent_meta, parent_ids, child_docs, child_meta, child_ids)
    sanity_check_retrieval()


if __name__ == "__main__":
    main()
