"""
Script CHAN DOAN (khong phai script chinh thuc) - dung 1 lan de xem cau truc
that cua query Mordor, vi gia dinh ten query chua san ma Technique (vd T1110)
da SAI (da xac nhan qua lan chay truoc: 0 ket qua khop).

Chay xong, gui lai TOAN BO output cho de kiem tra va sua lai script chinh
04_fetch_mordor_datasets.py cho dung.
"""

from msticpy.data import QueryProvider

print("[*] Dang ket noi Mordor...")
mdr = QueryProvider("Mordor")
mdr.connect()
print("[+] Ket noi xong.\n")

# 1. In toan bo danh sach ten query (khong loc) - xem quy uoc dat ten that
all_queries = mdr.list_queries()
print(f"[*] Tong so query: {len(all_queries)}")
print("[*] 20 ten query dau tien (de xem quy uoc dat ten):")
for q in all_queries[:20]:
    print("   -", q)

# 2. Thu tim thuoc tinh lien quan Mitre gan voi 1 query cu the
print("\n[*] Kiem tra cac thuoc tinh/metadata cua doi tuong QueryProvider:")
attrs = [a for a in dir(mdr) if not a.startswith("_")]
print(attrs)

# 3. Neu co thuoc tinh query_store, thu xem cau truc ben trong
if hasattr(mdr, "query_store"):
    print("\n[*] Co thuoc tinh 'query_store', kiem tra cau truc:")
    qs = mdr.query_store
    print(type(qs))
    print([a for a in dir(qs) if not a.startswith("_")])

# 4. Thu goi ham search_queries neu ton tai (theo tai lieu co nhac toi)
if hasattr(mdr, "search_queries"):
    print("\n[*] Co ham 'search_queries', thu goi voi 'T1110':")
    try:
        result = mdr.search_queries("T1110")
        print(result)
    except Exception as e:
        print("Loi:", e)
