"""
GD2 - Buoc 2.1 (cuoi cung cua Giai doan 2): Sliding-Window Chunking cho
toan bo log da chuan hoa (co OVERLAP - khac voi cua so co dinh khong chong
lap dung de lay mau Ground Truth o GD1), va index vao ChromaDB.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Vi sao can OVERLAP (khac GD1):
    Cua so co dinh (non-overlapping) co rui ro cat dut mot chuoi hanh vi
    tan cong vat qua dung ranh gioi cua so. Sliding-window co overlap
    (vd window 10 phut, truot moi 5 phut) dam bao moi khoang thoi gian
    deu duoc "nhin thay" tu it nhat 2 goc do cua so khac nhau.

CANH BAO VE KHOI LUONG: vi co overlap, so luong chunk se LON HON dang ke
so voi cach chia co dinh khong chong lap o GD1 (co the gap 1.5-2 lan).
Script se IN RA SO LUONG CHUNK DU KIEN TRUOC khi bat dau embedding, va co
tham so --max-chunks de gioi han an toan neu qua nhieu.

Cach chay:
    pip install chromadb ollama pandas
    python 11_sliding_window_log_chunks.py --window-minutes 10 --step-minutes 5 --max-chunks 3000
"""

import argparse
import glob
import hashlib

import pandas as pd
import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
MAX_CHUNK_CHARS = 2500  # gioi han do dai text/chunk, tranh qua tai embedding


def load_all_normalized_logs(pattern: str = "normalized_logs_*.parquet") -> pd.DataFrame:
    files = glob.glob(pattern)
    if not files:
        raise FileNotFoundError(f"Khong tim thay file khop '{pattern}'.")
    print(f"[*] Tim thay {len(files)} file: {files}")
    dfs = [pd.read_parquet(f) for f in files]
    combined = pd.concat(dfs, ignore_index=True)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"], errors="coerce", utc=True)
    print(f"[+] Tong so dong log: {len(combined)}")
    return combined


import re

PALOALTO_SUMMARY_REGEX = re.compile(
    r"TRAFFIC,\w+,\d+,[\d/]+\s[\d:]+,"
    r"(?P<src>[\d.]+),(?P<dst>[\d.]+),"
)
# Regex PHU (best-effort) de rieng tim cong dich va giao thuc - KHONG bat
# buoc phai khop, vi da xac nhan qua thuc te: neu ghep chung 1 regex lon
# doi hoi ca 5 truong cung luc, chi can 1 bien the nho ve so luong cot
# (vd su kien "start" it truong hon "end") la THAT BAI TOAN BO, khien
# ca dong bi fallback ve CSV tho (da xac nhan: 7/12 phien That thuc te
# bi loi nay khi chay tren du lieu that o Buoc 3.5).
PORT_PROTO_REGEX = re.compile(r",(\d{1,5}),\d{1,5},\w+,(tcp|udp|icmp),(\w+)")


def summarize_paloalto_window(raw_lines: list[str],
                              them_cau_ket_luan: bool = False) -> str:
    """
    Tom tat cac dong CSV Palo Alto trong 1 cua so thanh CAU VAN TU NHIEN.
    CHIEN LUOC MOI (sua loi da phat hien): chi BAT BUOC trich src/dst bang
    regex DON GIAN da xac nhan khop 100% du lieu that (script 02, GD1).
    Cong/giao thuc/action la THONG TIN BO SUNG (best-effort) - neu khong
    trich duoc cung KHONG lam that bai toan bo dong, chi bo qua chi tiet do.
    """
    dsts, ports, protos, actions = [], [], [], []
    for line in raw_lines:
        m = PALOALTO_SUMMARY_REGEX.search(line)
        if m:
            dsts.append(m.group("dst"))
        pm = PORT_PROTO_REGEX.search(line)
        if pm:
            ports.append(pm.group(1))
            protos.append(pm.group(2))
            actions.append(pm.group(3))

    if not dsts:
        # Khong parse duoc CA src/dst (that su hiem, vi regex don gian
        # nay da xac nhan khop 100% du lieu that o script 02) - fallback
        return "\n".join(raw_lines)

    from collections import Counter
    dst_counts = Counter(dsts)
    top_dst = dst_counts.most_common(3)

    # Cong/giao thuc/action la BEST-EFFORT - neu khong trich duoc, ghi ro
    # "khong xac dinh" thay vi lam hong ca cau tom tat
    port_part = (
        ", ".join(f"{p} ({c} times)" for p, c in Counter(ports).most_common(3))
        if ports else "khong xac dinh duoc tu du lieu"
    )
    proto_part = ", ".join(set(protos)) if protos else "khong xac dinh"
    action_part = ", ".join(set(actions)) if actions else "khong xac dinh"

    summary = (
        f"Network traffic summary: {len(raw_lines)} outbound connections observed "
        f"in this time window. "
        f"Destination addresses: {', '.join(f'{ip} ({c} connections)' for ip, c in top_dst)}. "
        f"Destination ports: {port_part}. "
        f"Protocol(s): {proto_part}. Action(s): {action_part}."
    )
    # ---- GD5 Buoc 33: SUA RO RI NHAN ----
    # Truoc day cau ket luan C2 duoi day duoc noi vao MOI ban tom tat
    # pan:traffic, bat ke noi dung cua so, ke ca cua so hoan toan lanh tinh.
    # Do la ro ri nhan: he thong tu viet ra cau tra loi roi tu doc lai.
    # Da do o Buoc 5: bo cau nay thi Recall tut tu 12/12 xuong 0/12, nghia la
    # con so 12/12 do CHINH CAU NAY ganh, khong phai do pipeline.
    # Mac dinh nay la TAT. Chi bat lai khi can tai lap so lieu cu.
    if them_cau_ket_luan:
        summary += (
            " This pattern of repeated, regularly-spaced connections to the same "
            "external address is consistent with automated command-and-control "
            "(C2) beaconing behavior."
        )
    return summary


def build_sliding_window_chunks(
    df: pd.DataFrame, window_minutes: int, step_minutes: int,
    them_cau_ket_luan: bool = False
) -> list[dict]:
    """
    Voi moi nhom (src_ip, source_type, scenario), truot 1 cua so co do dai
    'window_minutes', moi lan truot 'step_minutes' - tao ra cac chunk CO
    CHONG LAP, dam bao khong bo lot chuoi hanh vi vat qua ranh gioi.
    """
    chunks = []
    window_delta = pd.Timedelta(minutes=window_minutes)
    step_delta = pd.Timedelta(minutes=step_minutes)

    group_cols = ["src_ip", "source_type", "scenario"]
    for group_key, group in df.groupby(group_cols):
        group = group.sort_values("timestamp")
        t_min, t_max = group["timestamp"].min(), group["timestamp"].max()
        if pd.isna(t_min) or pd.isna(t_max):
            continue

        window_start = t_min
        while window_start <= t_max:
            window_end = window_start + window_delta
            window_rows = group[
                (group["timestamp"] >= window_start) & (group["timestamp"] < window_end)
            ]
            if len(window_rows) > 0:
                raw_lines = window_rows["raw_text"].astype(str).tolist()
                if group_key[1] == "pan:traffic":
                    text = summarize_paloalto_window(raw_lines, them_cau_ket_luan)
                else:
                    text = "\n".join(raw_lines)
                if len(text) > MAX_CHUNK_CHARS:
                    text = text[:MAX_CHUNK_CHARS] + "\n...[da cat bot]"

                chunk_id_source = f"{group_key}_{window_start.isoformat()}"
                chunk_id = "logchunk_" + hashlib.md5(chunk_id_source.encode()).hexdigest()[:16]

                chunks.append({
                    "id": chunk_id,
                    "text": text,
                    "src_ip": group_key[0],
                    "source_type": group_key[1],
                    "scenario": group_key[2],
                    "window_start": str(window_start),
                    "window_end": str(window_end),
                    "num_events": len(window_rows),
                })

            window_start += step_delta

    return chunks


def index_log_chunks(chunks: list[dict], embedding_fn, batch_size: int = 50) -> None:
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    collection = client.get_or_create_collection(name="logs_chunks", embedding_function=embedding_fn)

    print(f"[*] Dang index {len(chunks)} log chunk vao collection 'logs_chunks'...")
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        collection.upsert(
            documents=[c["text"] for c in batch],
            metadatas=[{
                "src_ip": c["src_ip"], "source_type": c["source_type"],
                "scenario": c["scenario"], "window_start": c["window_start"],
                "window_end": c["window_end"], "num_events": c["num_events"],
            } for c in batch],
            ids=[c["id"] for c in batch],
        )
        print(f"       ... da index {min(i + batch_size, len(chunks))}/{len(chunks)}")

    print(f"[+] Hoan tat. Collection 'logs_chunks': {collection.count()} document")


def sanity_check_retrieval() -> None:
    """Kiem tra nhanh chat luong retrieval cho collection logs_chunks."""
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    collection = client.get_collection("logs_chunks", embedding_function=embedding_fn)

    print("\n[*] Kiem tra: truy van 'repeated outbound SSL connection to external server'")
    result = collection.query(
        query_texts=["repeated outbound SSL network connection beaconing to external server"],
        n_results=3,
    )
    for meta in result["metadatas"][0]:
        print(f"    -> src_ip={meta['src_ip']} source_type={meta['source_type']} "
              f"window={meta['window_start']} num_events={meta['num_events']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--window-minutes", type=int, default=10)
    parser.add_argument("--step-minutes", type=int, default=5)
    parser.add_argument("--max-chunks", type=int, default=3000,
                         help="Gioi han an toan so chunk toi da se index (tranh cho qua lau). "
                              "Neu vuot qua, chi lay ngau nhien du so luong nay va CANH BAO ro.")
    parser.add_argument("--pattern", default="normalized_logs_*.parquet")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--legacy-c2-sentence", action="store_true",
                         help="Bat lai cau ket luan C2 o cuoi moi ban tom tat "
                              "pan:traffic. MAC DINH TAT vi day la ro ri nhan "
                              "(GD5 Buoc 33). Chi dung khi can tai lap so lieu cu.")
    args = parser.parse_args()
    if args.legacy_c2_sentence:
        print("[!] CANH BAO: dang BAT lai cau ket luan C2. Moi ban tom tat "
              "pan:traffic se chua cau nay, ke ca cua so lanh tinh. Day la RO RI "
              "NHAN - chi dung de tai lap so lieu cu, KHONG dung cho do luong moi.")
    else:
        print("[+] Cau ket luan C2 da TAT (mac dinh tu GD5 Buoc 33) - khong ro ri nhan.")

    df = load_all_normalized_logs(args.pattern)

    print(f"\n[*] Dang tao sliding-window chunk (window={args.window_minutes} phut, "
          f"step={args.step_minutes} phut)...")
    chunks = build_sliding_window_chunks(df, args.window_minutes, args.step_minutes,
                                         args.legacy_c2_sentence)
    print(f"[+] Da tao duoc {len(chunks)} chunk (co overlap)")

    if len(chunks) > args.max_chunks:
        print(f"\n[!] CANH BAO: {len(chunks)} chunk vuot qua gioi han an toan "
              f"{args.max_chunks}. Se lay MAU NGAU NHIEN {args.max_chunks} chunk "
              f"de index (tranh cho qua lau). Dung --max-chunks de tang gioi han "
              f"neu muon index toan bo.")
        import random
        random.seed(args.seed)
        chunks = random.sample(chunks, args.max_chunks)

    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    index_log_chunks(chunks, embedding_fn)

    sanity_check_retrieval()


if __name__ == "__main__":
    main()
