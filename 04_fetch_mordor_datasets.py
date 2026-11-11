"""
GD1 - Buoc 4: Tai du lieu Mordor (OTRF Security Datasets) qua msticpy
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

VAI TRO CUA MORDOR TRONG DE TAI (nhac lai de tranh nham lan):
    Day la TAP KIEM DINH DOC LAP (validation set), KHONG phai du lieu chinh.
    - Mordor da co san nhan Tactic/Technique MITRE ATT&CK cho tung dataset.
    - Chi dung de danh gia RQ2 (Hierarchical Retrieval co chinh xac khong)
      bang cach doi chieu ket qua he thong voi nhan co san.
    - KHONG di qua buoc Sliding-Window Chunking (GD2) - vi ban chat du lieu
      da duoc cat san theo tung ky thuat rieng le, khac BOTS v2 (mot kill
      chain lien tuc).

Cach chay:
    pip install msticpy
    python 04_fetch_mordor_datasets.py

Dau ra: knowledge_base/mordor_validation_set.json
    Danh sach cac dataset, moi dataset kem: tactic, technique_id (nhan co
    san tu Mordor), va du lieu log (neu chuyen duoc sang DataFrame).
"""

import json
import os

import pandas as pd
from msticpy.data import QueryProvider

OUTPUT_DIR = "knowledge_base"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "mordor_validation_set.json")

# Chi lay dataset lien quan toi cac Technique/Tactic da chon trong de tai
# (khop voi 2-3 giai doan kill chain BOTS v2 va cac Pulse OTX da chon o Buoc 3)
# Sua danh sach nay cho dung pham vi ban da xac dinh.
TARGET_TECHNIQUES = [
    "T1110",  # Brute Force - khop voi Pulse OTX "TSEC Honeypot: Brute Force"
    "T1190",  # Exploit Public-Facing Application - khop voi Pulse Suricata CVE-2024-20439
    "T1059",  # Command and Scripting Interpreter - khop giai doan Execution/PowerShell
]

MAX_DATASETS_PER_TECHNIQUE = 5  # gioi han so dataset/technique, tranh qua tai


def connect_mordor() -> QueryProvider:
    """Ket noi toi Mordor, tai metadata (danh sach dataset + nhan ATT&CK)."""
    print("[*] Dang ket noi va tai metadata Mordor (co the mat vai phut lan dau)...")
    mdr = QueryProvider("Mordor")
    mdr.connect()
    print("[+] Ket noi thanh cong, metadata da duoc tai.")
    return mdr


def find_matching_queries(mdr: QueryProvider, technique_id: str) -> list[str]:
    """
    Tim cac query (dataset) co METADATA (khong phai ten hien thi) khop voi
    ma Technique can tim. Da xac nhan qua kiem tra thuc te: ten query Mordor
    KHONG chua ma Technique (vd "atomic.windows.credential_access.host....",
    chi co ten Tactic dang chu). Phai dung search_queries() - ham nay tim
    theo metadata MITRE ATT&CK thuc su gan voi tung dataset, khong phai
    chuoi ky tu trong ten.
    """
    raw_matches = mdr.search_queries(technique_id)
    # Ket qua search_queries() co dang "ten.query.day.du (Mo ta hien thi)"
    # -> can tach lay phan ten query truoc dau "(" de dung cho fetch_dataset
    query_names = [m.split(" (")[0].strip() for m in raw_matches]
    return query_names[:MAX_DATASETS_PER_TECHNIQUE]


def fetch_dataset(mdr: QueryProvider, query_name: str) -> pd.DataFrame | None:
    """
    Goi 1 query cu the de tai du lieu ve dang DataFrame.
    LUU Y: mot so dataset la file .cap (network capture) - msticpy KHONG
    raise loi ma chi in canh bao va tra ve mot chuoi string thay vi
    DataFrame. Phai kiem tra ro kieu du lieu tra ve, khong chi dua vao
    try/except.
    """
    try:
        parts = query_name.split(".")
        obj = mdr
        for p in parts:
            obj = getattr(obj, p)
        result = obj()
    except Exception as e:
        print(f"    [!] Khong tai duoc dataset '{query_name}': {e}")
        return None

    if not isinstance(result, pd.DataFrame):
        print(f"    [!] Dataset '{query_name}' khong phai dang bang du lieu "
              f"(co the la file .cap network capture, msticpy khong tu chuyen "
              f"duoc sang DataFrame) - bo qua.")
        return None

    return result


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    mdr = connect_mordor()

    validation_set = []

    for technique_id in TARGET_TECHNIQUES:
        print(f"\n[*] Tim dataset cho Technique: {technique_id}")
        query_names = find_matching_queries(mdr, technique_id)
        print(f"    -> tim thay {len(query_names)} dataset khop")

        for qname in query_names:
            print(f"    [*] Dang tai: {qname}")
            df = fetch_dataset(mdr, qname)
            if df is None or df.empty:
                print(f"        [!] Dataset rong hoac loi, bo qua.")
                continue

            # Luu mot mau nho (toi da 50 dong) lam du lieu kiem dinh,
            # khong can toan bo dataset (co the rat lon)
            sample = df.head(50).to_dict(orient="records")
            validation_set.append({
                "query_name": qname,
                "technique_id": technique_id,   # nhan co san - dung lam Ground Truth
                "num_events_total": len(df),
                "sample_events": sample,
            })
            print(f"        -> {len(df)} dong, da luu mau 50 dong dau")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(validation_set, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n[+] Da luu {len(validation_set)} dataset kiem dinh vao: {OUTPUT_FILE}")
    print("[+] Nhac lai: du lieu nay dung de danh gia RQ2 (Hierarchical Retrieval),")
    print("    KHONG dua qua buoc Sliding-Window Chunking o Giai doan 2.")


if __name__ == "__main__":
    main()