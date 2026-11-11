# -*- coding: utf-8 -*-
"""
64_tao_phieu_gan_nhan.py   (KHONG goi LLM - chay vai giay)
--------------------------------------------------------------------
GD5 - Buoc 34 (phan 1/2): TAO PHIEU GAN NHAN DOC LAP CHO HAI NGUOI.

== VI SAO CAN ==
Nhan cua bo v3 do MOT LUAT sinh ra: cua so la DUONG neu co >= 1 ket noi toi
45.77.65.211. Luat nay khach quan nhung CHUA AI KIEM CHUNG rang no trung voi
phan doan cua con nguoi. Cot 'annotator' cua bo GT cu trong o ca 72 dong
(Muc 7.2 muc 13), nen cau hoi "ai gan nhan, hai nguoi co gan doc lap khong"
hien khong co cau tra loi.

== CAI BAY PHAI TRANH, VA CACH TRANH ==
Van ban cua so hien thi THANG dia chi dich. Neu nguoi gan nhan biet
45.77.65.211 la IP cua C2 thi viec gan nhan chi con la tra chuoi, va kappa se
~1,0 ma khong noi len dieu gi.
Vi vay script CHE dia chi: moi cua so co bang anh xa RIENG, va thu tu bi dao
NGAU NHIEN theo tung cua so, nen khong the hoc duoc "DICH_A luon la ke tan
cong". So dem di kem van giu nguyen, nen thong tin ve MUC TAP TRUNG khong mat.
KHONG che: cong dich, ung dung, so byte, thong ke nhip - day la bang chung
hop le va la thu can phan doan.
Ma cua so cung duoc thay bang W01, W02... de khong lo src_ip va thoi diem.

== PHIEU DUOC TRON NGAU NHIEN ==
Thu tu cac cua so trong phieu KHONG theo nhan. Hai phieu A va B co noi dung
Y HET NHAU va cung thu tu, de hai nguoi gan tren cung mot de.

== DAP AN ==
Ghi ra knowledge_base/KHONG_MO_dap_an_phieu.csv. HAI BAN KHONG DUOC MO FILE NAY
truoc khi gan xong. Script 65 doc no de tinh ket qua.

Cach chay (trong C:\\Du an\\project):
    python 64_tao_phieu_gan_nhan.py
    python 64_tao_phieu_gan_nhan.py --n 30 --seed 7      (doi co mau / hat giong)
--------------------------------------------------------------------
"""

import argparse
import random
import re
import sys

import pandas as pd

RE_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
TEN_GIA = ["DICH_A", "DICH_B", "DICH_C", "DICH_D", "DICH_E",
           "DICH_F", "DICH_G", "DICH_H", "DICH_I", "DICH_K"]

HUONG_DAN = """# Huong dan gan nhan doc lap

## Nhiem vu
Voi moi cua so log mang duoi day, hay tra loi MOT cau hoi:

> Cua so nay co dau hieu cua **luu luong dieu khien tu xa (C2 beaconing)** hay khong?

Dien vao cot `nhan_cua_ban` MOT trong ba gia tri:

| Gia tri | Nghia |
|---|---|
| `co_c2` | Co dau hieu C2 beaconing |
| `khong_c2` | Khong co dau hieu |
| `khong_chac` | Khong du thong tin de ket luan |

Va dien cot `ly_do` bang mot cau ngan: ban dua vao dac diem nao.

## QUY TAC QUAN TRONG

1. **Dia chi dich da bi che** thanh DICH_A, DICH_B... Thu tu bi dao ngau
   nhien theo tung cua so, nen DICH_A o cua so nay KHONG lien quan gi den
   DICH_A o cua so khac. **Dung co doan theo ten dich.** Hay phan doan tu
   HANH VI.
2. **Hai ban gan nhan RIENG, khong trao doi, khong xem phieu cua nhau** cho
   den khi ca hai gan xong. Day la dieu kien de con so dong thuan co y nghia.
3. **KHONG mo file `knowledge_base/KHONG_MO_dap_an_phieu.csv`** truoc khi gan
   xong.
4. Khong co ty le dung/sai duoc cong bo truoc. Cu gan theo phan doan that.
   Neu that su khong doan duoc thi chon `khong_chac` - do cung la mot ket qua
   co gia tri, khong phai cau tra loi sai.

## Dac diem thuong duoc dung de nhan biet C2 beaconing

Day la goi y, KHONG phai luat cung. Ban tu quyet dinh trong so.

- **Nhip deu**: khoang thoi gian giua cac ket noi it bien dong - do lech chuan
  NHO so voi trung vi. Nguoi dung thuc thi truy cap that thuong hon.
- **Tap trung ve mot dich**: phan lon ket noi di ve CUNG mot dia chi, thay vi
  rai ra nhieu dich nhu duyet web binh thuong.
- **So ket noi lon** trong mot cua so 10 phut.
- **Kich thuoc goi tin deu nhau**: trung vi gan min va gan max.
- **Cong va ung dung trong binh thuong** (vi du 443/ssl) nhung hanh vi thi
  khong giong nguoi dung - day la dac diem cua C2 co y nup.

Nguoc lai, dau hieu nghieng ve luu luong binh thuong: it ket noi, rai ra nhieu
dich khac nhau, nhip khong deu, kich thuoc goi tin bien dong manh, nhieu loai
ung dung khac nhau trong cung cua so.

## Sau khi gan xong
Luu file va chay:

    python 65_tinh_kappa.py

Script se tinh he so dong thuan Cohen's kappa giua hai ban, va muc trung khop
giua phan doan cua nguoi voi nhan do luat sinh ra.
"""


def che_dia_chi(text, seed):
    """Thay moi dia chi IP bang ten gia. Thu tu dao ngau nhien theo tung cua so
    nen khong the hoc duoc 'DICH_A luon la ke tan cong'. So dem giu nguyen."""
    ips = list(dict.fromkeys(RE_IP.findall(str(text))))
    if not ips:
        return str(text)
    r = random.Random(seed)
    ten = TEN_GIA[:len(ips)] if len(ips) <= len(TEN_GIA) else \
        [f"DICH_{i + 1}" for i in range(len(ips))]
    ten = list(ten)
    r.shuffle(ten)
    out = str(text)
    # thay chuoi dai truoc de tranh thay nham mot phan cua IP khac
    for ip, nh in sorted(zip(ips, ten), key=lambda x: -len(x[0])):
        out = out.replace(ip, nh)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--n", type=int, default=30, help="so cua so dua vao phieu")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--thu-muc", default=".")
    ap.add_argument("--lan", type=int, default=1,
                    help="So lan gan. CUNG --seed thi CUNG bo cua so, nhung thu tu "
                         "va ten gia duoc dao lai theo --lan. Dung cho phuong an "
                         "MOT nguoi gan HAI lan cach nhau mot ngay (do tin cay noi "
                         "tai): lan 1 dung --lan 1, lan 2 dung --lan 2.")
    ap.add_argument("--txt", action="store_true",
                    help="Ghi them ban .md doc duoc tren dien thoai, kem o tra loi "
                         "de go lai thanh mot tin nhan. Dung khi nguoi gan nhan "
                         "khong co may tinh.")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False, na_values=[])
    is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
    k = max(1, round(args.n * is_atk.mean()))
    chon = pd.concat([
        df[is_atk].sample(n=min(k, int(is_atk.sum())), random_state=args.seed),
        df[~is_atk].sample(n=min(args.n - k, int((~is_atk).sum())),
                           random_state=args.seed),
    ])
    # TRON thu tu de thu tu khong he lo nhan. Hat giong phu thuoc --lan, nen
    # lan 2 co CUNG bo cua so nhung thu tu KHAC - nguoi gan khong nho duoc
    # theo vi tri.
    tron = args.seed + 1 + 977 * args.lan
    chon = chon.sample(frac=1.0, random_state=tron).reset_index(drop=True)

    phieu, dap_an = [], []
    for j, row in chon.iterrows():
        ma = f"W{j + 1:02d}"
        # ten gia cung doi theo --lan, nen khong nho duoc theo ten dich
        van_ban = che_dia_chi(row["log_excerpt"], args.seed * 1000 + j + 7919 * args.lan)
        van_ban = re.sub(r"\s+", " ", van_ban).strip()
        phieu.append({"ma_cua_so": ma, "van_ban_cua_so": van_ban,
                      "nhan_cua_ban": "", "ly_do": ""})
        dap_an.append({"ma_cua_so": ma,
                       "nhan_do_luat": ("co_c2" if str(row["technique_id"]).strip().lower()
                                        != "none" else "khong_c2"),
                       "session_id_that": row["session_id"],
                       "technique_id": row["technique_id"]})

    hau = "" if args.lan == 1 else f"_lan{args.lan}"
    pf = pd.DataFrame(phieu)
    ten_phieu = ("A", "B") if args.lan == 1 else ("lan%d" % args.lan,)
    for ai in ten_phieu:
        p = f"{args.thu_muc}/phieu_gan_nhan_{ai}.csv"
        pf.to_csv(p, index=False, encoding="utf-8-sig")
        print(f"[+] Da tao phieu: {p}")
    pdap = f"knowledge_base/KHONG_MO_dap_an_phieu{hau}.csv"
    pd.DataFrame(dap_an).to_csv(pdap, index=False, encoding="utf-8-sig")
    hd = f"{args.thu_muc}/huong_dan_gan_nhan.md"
    with open(hd, "w", encoding="utf-8") as f:
        f.write(HUONG_DAN)

    if args.txt:
        # Ban doc duoc tren dien thoai: khong can mo CSV, chi can go lai 1 dong
        p = f"{args.thu_muc}/phieu_gan_nhan{hau}_dien_thoai.md"
        with open(p, "w", encoding="utf-8") as f:
            f.write("# Phieu gan nhan (ban doc tren dien thoai)\n\n")
            f.write("Voi moi cua so, chon MOT: **C** = co C2, **K** = khong C2, "
                    "**?** = khong chac.\n\n")
            f.write("Doc het roi go lai MOT dong theo mau o cuoi file, "
                    "roi gui lai.\n\n---\n\n")
            for r in phieu:
                f.write(f"### {r['ma_cua_so']}\n\n{r['van_ban_cua_so']}\n\n")
                f.write("Tra loi: ___\n\n---\n\n")
            f.write("## O tra loi - go lai dong nay roi gui\n\n```\n")
            f.write(" ".join(f"{r['ma_cua_so']}=" for r in phieu))
            f.write("\n```\n\nVi du: `W01=K W02=C W03=? ...`\n")
        print(f"[+] Ban doc tren dien thoai: {p}")
        print(f"    (nguoi gan nhan chi can doc va go lai mot dong, khong can "
              f"may tinh hay Excel)")

    n_pos = sum(1 for d in dap_an if d["nhan_do_luat"] == "co_c2")
    print(f"[+] Dap an (KHONG MO TRUOC KHI GAN XONG): {pdap}")
    print(f"[+] Huong dan: {hd}")
    print(f"\n[+] Phieu co {len(pf)} cua so. Ty le hai lop KHONG duoc in ra o day "
          f"de khong he lo cho nguoi gan nhan.")
    print(f"[i] (Thong tin nay nam trong file dap an, danh cho script 65.)")
    print(f"\nCAC BUOC TIEP THEO:")
    print(f"  1. Doc {hd}")
    print(f"  2. Nguoi A dien cot 'nhan_cua_ban' va 'ly_do' trong phieu_gan_nhan_A.csv")
    print(f"  3. Nguoi B dien trong phieu_gan_nhan_B.csv - RIENG, KHONG trao doi")
    print(f"  4. Chay: python 65_tinh_kappa.py")
    print(f"\n[!] Dieu kien de con so dong thuan co y nghia: hai nguoi KHONG xem")
    print(f"    phieu cua nhau va KHONG trao doi trong luc gan. Neu da trao doi thi")
    print(f"    phai ghi ro trong bao cao, vi kappa luc do khong con la do doc lap.")
    _ = n_pos  # khong in ra, chi giu de tranh canh bao bien khong dung


if __name__ == "__main__":
    main()
