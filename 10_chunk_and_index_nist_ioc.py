"""
GD2 - Buoc 2.3: Chunking NIST 800-61 (da lam sach o GD1) va IoC OTX, index
vao cung ChromaDB da tao o Buoc 2.2 (./chroma_db).
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Chien luoc chunking NIST:
    - Theo doi "section" hien tai (dong dang "3.2.6 Incident Prioritization")
      va "table" hien tai (dong dang "Table 3-2. Functional Impact Categories")
      de gan metadata cho tung chunk.
    - Neu 1 khoi la danh sach bullet NAM TRONG mot Table (vd "- None: ...",
      "- Low: ..."), MOI BULLET la 1 chunk RIENG - vi day la don vi tra cuu
      nguyen tu (vd "muc do Low nghia la gi"), tach nho giup retrieval chinh
      xac hon la gop chung ca bang thanh 1 chunk lon.
    - Cac doan van thuong (khong phai bullet trong Table) giu nguyen ca doan
      lam 1 chunk, gan metadata section hien tai.

Chien luoc chunking IoC:
    - Moi dong CSV (moi indicator) la 1 chunk rieng - vi IoC thuong duoc tra
      cuu chinh xac tung gia tri, khong can gop nhieu indicator vao 1 chunk.

Dau vao:
    - knowledge_base/nist_800_61_cleaned.txt (file da lam sach o GD1)
    - knowledge_base/offline_iocs.csv (tu GD1, Buoc 3)

Cach chay:
    pip install chromadb ollama pandas
    python 10_chunk_and_index_nist_ioc.py
"""

import re

import pandas as pd
import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

NIST_FILE = "knowledge_base/nist_800_61.txt"
IOC_FILE = "knowledge_base/offline_iocs.csv"
CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"

SECTION_HEADER_RE = re.compile(r"^\d+(?:\.\d+){1,2}\s+[A-Z][A-Za-z ,\-]{2,80}$")
TABLE_HEADER_RE = re.compile(r"^Table\s+(\d+-\d+)\.\s*(.+)$")
BULLET_RE = re.compile(r"^-\s+(.+)$")


def chunk_nist_document(text: str) -> tuple[list[str], list[dict], list[str]]:
    """Chia van ban NIST 800-61 da lam sach thanh cac chunk co metadata."""
    documents, metadatas, ids = [], [], []

    current_section = "Unknown"
    current_table = None
    buffer_lines: list[str] = []
    chunk_counter = 0

    def flush_buffer():
        nonlocal chunk_counter
        text_block = "\n".join(buffer_lines).strip()
        if not text_block:
            return
        documents.append(text_block)
        metadatas.append({
            "doc_type": "nist_narrative",
            "section": current_section,
            "table": current_table or "",
        })
        ids.append(f"nist_chunk_{chunk_counter}")
        chunk_counter += 1
        buffer_lines.clear()

    lines = text.splitlines()
    for line in lines:
        stripped = line.strip()

        if SECTION_HEADER_RE.match(stripped):
            flush_buffer()
            current_section = stripped
            current_table = None
            continue

        table_match = TABLE_HEADER_RE.match(stripped)
        if table_match:
            flush_buffer()
            current_table = f"Table {table_match.group(1)}: {table_match.group(2)}"
            continue

        bullet_match = BULLET_RE.match(stripped)
        if bullet_match and current_table:
            # Dang trong 1 Table - moi bullet la 1 chunk RIENG (chi tiet o docstring)
            flush_buffer()
            category_part = bullet_match.group(1).split(":", 1)
            category_label = category_part[0].strip() if len(category_part) > 1 else ""
            documents.append(f"{current_table}\n- {bullet_match.group(1)}")
            metadatas.append({
                "doc_type": "nist_table_entry",
                "section": current_section,
                "table": current_table,
                "category": category_label,
            })
            ids.append(f"nist_chunk_{chunk_counter}")
            chunk_counter += 1
            continue

        if not stripped:
            flush_buffer()
            continue

        buffer_lines.append(line)

    flush_buffer()
    return documents, metadatas, ids


def chunk_ioc_csv(path: str) -> tuple[list[str], list[dict], list[str]]:
    """Moi dong CSV IoC la 1 chunk rieng."""
    df = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False, na_values=[])

    documents, metadatas, ids = [], [], []
    for idx, row in df.iterrows():
        text = (
            f"Indicator: {row['indicator']} (loai: {row['indicator_type']})\n"
            f"Mo ta: {row.get('description', '') or 'Khong co mo ta'}\n"
            f"Nguon Pulse: {row.get('pulse_name', '')}\n"
            f"Tags: {row.get('tags', '')}"
        )
        documents.append(text)
        metadatas.append({
            "doc_type": "ioc",
            "indicator_type": row["indicator_type"],
            "pulse_name": row.get("pulse_name", ""),
            "tags": row.get("tags", ""),
        })
        ids.append(f"ioc_chunk_{idx}")

    return documents, metadatas, ids


def index_collection(client, name: str, documents: list, metadatas: list, ids: list,
                      embedding_fn, batch_size: int = 50) -> None:
    if not documents:
        print(f"    [!] Khong co document nao cho collection '{name}', bo qua.")
        return

    collection = client.get_or_create_collection(name=name, embedding_function=embedding_fn)
    print(f"[*] Dang index {len(documents)} document vao collection '{name}'...")
    for i in range(0, len(documents), batch_size):
        collection.upsert(
            documents=documents[i:i + batch_size],
            metadatas=metadatas[i:i + batch_size],
            ids=ids[i:i + batch_size],
        )
        print(f"       ... da index {min(i + batch_size, len(documents))}/{len(documents)}")
    print(f"[+] Hoan tat '{name}': {collection.count()} document")


def sanity_check_retrieval() -> None:
    """Kiem tra nhanh chat luong retrieval cho 2 collection moi."""
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)

    print("\n[*] Kiem tra 'nist_guidance': truy van 'what does high severity impact mean'")
    nist_collection = client.get_collection("nist_guidance", embedding_function=embedding_fn)
    result = nist_collection.query(
        query_texts=["what does high severity functional impact mean for an organization"],
        n_results=3,
    )
    for doc, meta in zip(result["documents"][0], result["metadatas"][0]):
        print(f"    -> [{meta['doc_type']}] {meta.get('table', meta['section'])[:60]}")
        print(f"       {doc[:100]}...")

    print("\n[*] Kiem tra 'iocs': truy van dung dia chi IP C2 da xac nhan")
    ioc_collection = client.get_collection("iocs", embedding_function=embedding_fn)
    result = ioc_collection.query(query_texts=["45.77.65.211"], n_results=3)
    for doc, meta in zip(result["documents"][0], result["metadatas"][0]):
        print(f"    -> [{meta['indicator_type']}] {meta['pulse_name']}")
        print(f"       {doc[:100]}...")


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print(f"[*] Doc va chunking NIST tu: {NIST_FILE}")
    with open(NIST_FILE, "r", encoding="utf-8") as f:
        nist_text = f.read()
    nist_docs, nist_meta, nist_ids = chunk_nist_document(nist_text)
    print(f"[+] Da tao {len(nist_docs)} chunk NIST")
    n_table_entries = sum(1 for m in nist_meta if m["doc_type"] == "nist_table_entry")
    print(f"    (trong do {n_table_entries} chunk dang bullet-trong-Table, "
          f"{len(nist_docs) - n_table_entries} chunk van ban thuong)")

    print(f"\n[*] Doc va chunking IoC tu: {IOC_FILE}")
    ioc_docs, ioc_meta, ioc_ids = chunk_ioc_csv(IOC_FILE)
    print(f"[+] Da tao {len(ioc_docs)} chunk IoC")

    print()
    index_collection(client, "nist_guidance", nist_docs, nist_meta, nist_ids, embedding_fn)
    index_collection(client, "iocs", ioc_docs, ioc_meta, ioc_ids, embedding_fn)

    sanity_check_retrieval()


if __name__ == "__main__":
    main()
