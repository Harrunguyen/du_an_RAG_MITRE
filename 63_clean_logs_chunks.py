# -*- coding: utf-8 -*-
"""
63_clean_logs_chunks.py   (KHONG goi LLM, khong embedding - chay vai giay)
--------------------------------------------------------------------
GD5 - Buoc 33b: XOA CAC DOCUMENT CON CHUA CAU RO RI NHAN TRONG 'logs_chunks'.

Boi canh: Buoc 33 da va ham summarize_paloalto_window trong
11_sliding_window_log_chunks.py - cau ket luan C2 gio nam trong nhanh
'if them_cau_ket_luan:' va MAC DINH TAT. Chay lai script do sinh ra cac
document sach.

Nhung collection 'logs_chunks' van con document cu mang cau do, vi hai le:
  (1) chunk_id duoc tinh tu (src_ip, source_type, scenario, window_start).
      Lan chay cu dung THAM SO KHAC (luc do chua co
      normalized_logs_benign_traffic.parquet voi 104.038 dong), nen sinh ra
      bo id khac. Upsert chi ghi de duoc id TRUNG; id khong trung thi
      document cu nam lai.
  (2) --max-chunks cat bot so chunk duoc index, nen mot phan id khong duoc
      ghi lai trong lan chay moi.
Ket qua do duoc (truy van truc tiep chroma.sqlite3): 4.189 document, trong do
53 con chua cau ro ri.

VI SAO XOA CHU KHONG DUNG LAI TOAN BO:
  Dung lai toan bo doi hoi embedding hang nghin chunk (15 den 30 phut) va VAN
  khong chac het sach, vi co the con id tu cac lan chay voi tham so khac nua.
  Xoa dung cac document nhiem thi nhanh, kiem chung duoc, va cac cua so do chi
  vang mat - collection nay von da la mau cat o 3.000 nen khong tron ven ngay
  tu dau, va pipeline KHONG truy van no (Muc 7.2 muc 14).

AN TOAN:
  - MAC DINH chi LIET KE, khong xoa gi. Phai truyen --confirm moi xoa.
  - Chi dong den collection 'logs_chunks'. Khong dong den mitre_techniques,
    mitre_techniques_v2, iocs, nist_guidance, mitre_tactics.
  - In so luong truoc va sau, de doi chieu.
  - Xoa qua API cua chromadb (collection.delete) chu KHONG sua sqlite truc
    tiep, vi sua sqlite se lam lech chi muc HNSW.

Cach chay (trong C:\\Du an\\project):
    python 63_clean_logs_chunks.py                 # chi liet ke, khong xoa
    python 63_clean_logs_chunks.py --confirm        # xoa that
--------------------------------------------------------------------
"""

import argparse
import sys

import chromadb

CAU_RO_RI = "consistent with automated command-and-control"
COLLECTION = "logs_chunks"
CHROMA_DB_DIR = "./chroma_db"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true",
                    help="Thuc su xoa. Khong co co nay thi chi liet ke.")
    ap.add_argument("--collection", default=COLLECTION)
    ap.add_argument("--db", default=CHROMA_DB_DIR)
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    client = chromadb.PersistentClient(path=args.db)
    ten_co = {c.name for c in client.list_collections()}
    if args.collection not in ten_co:
        print(f"[!] Khong co collection '{args.collection}'. Cac collection hien co: "
              f"{', '.join(sorted(ten_co))}")
        return
    # Khong dung embedding_function: chi doc va xoa theo id, khong can nhung lai.
    col = client.get_collection(args.collection)
    tong_truoc = col.count()
    print(f"[+] Collection '{args.collection}': {tong_truoc} document")

    got = col.get(where_document={"$contains": CAU_RO_RI},
                  include=["documents", "metadatas"])
    ids = got.get("ids", []) or []
    print(f"[+] So document con chua cau ro ri nhan: {len(ids)}")
    if not ids:
        print("[+] Khong con document nao nhiem. Khong co gi phai lam.")
        return

    print(f"\n{'id':>34} {'src_ip':>16} {'scenario':>22} {'cua so bat dau':>20}")
    for i, did in enumerate(ids):
        m = (got.get("metadatas") or [{}] * len(ids))[i] or {}
        print(f"{str(did):>34} {str(m.get('src_ip', '')):>16} "
              f"{str(m.get('scenario', '')):>22} {str(m.get('window_start', '')):>20}")
    print(f"\n[i] Vi du van ban (document dau tien), 150 ky tu cuoi:")
    print("    ..." + str((got.get("documents") or [""])[0])[-150:])

    if not args.confirm:
        print(f"\n[!] CHE DO LIET KE - chua xoa gi. Chay lai voi --confirm de xoa "
              f"{len(ids)} document tren.")
        print("[i] Xoa la KHONG HOAN TAC duoc. Cac cua so do se vang mat khoi")
        print("    collection cho den khi chay lai 11_sliding_window_log_chunks.py.")
        return

    col.delete(ids=ids)
    tong_sau = col.count()
    con_lai = col.get(where_document={"$contains": CAU_RO_RI})
    n_con = len(con_lai.get("ids", []) or [])
    print(f"\n[+] Da xoa {len(ids)} document.")
    print(f"[+] Tong document: {tong_truoc} -> {tong_sau} (giam {tong_truoc - tong_sau})")
    print(f"[+] Con chua cau ro ri: {n_con}")
    if n_con == 0 and tong_sau == tong_truoc - len(ids):
        print("[+] XAC NHAN: collection da sach, va so luong giam dung bang so da xoa.")
    else:
        print("[!] So lieu KHONG khop nhu mong doi - hay kiem tra lai truoc khi ghi "
              "vao bao cao.")


if __name__ == "__main__":
    main()
