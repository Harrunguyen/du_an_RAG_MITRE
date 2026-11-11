# -*- coding: utf-8 -*-
"""
66_test_data_snooping.py   (CO goi LLM - chay lau)
--------------------------------------------------------------------
GD5 - Buoc 34: KIEM TRA BAY P3 - DATA SNOOPING (Arp et al. 2022).

VI SAO PHAI LAM: trong Muc 1.5 cua bao cao toi da tu ghi rang bay P3 CHUA
duoc xet - chua ai kiem tra xem qwen2.5:7b co the da thay bo Splunk BOTS v2
trong du lieu huan luyen hay khong. Neu no DA thay, thi no co the "biet"
45.77.65.211 la IP cua C2 ma khong can suy luan gi tu log, va moi con so
anh xa Technique tren bo v3 (Buoc 27: Family 3,6 lan; Buoc 32: Family 76,7%)
deu bi lung lay, vi bo v3 duoc gan nhan DUNG BANG LUAT "co su kien den
45.77.65.211".

BA PHAN, DO BA DIEU KHAC NHAU
  Phan A - PHEP THU TRI NHO (khong dua log nao ca, ~3 phut)
      Hoi thang mo hinh ve bo du lieu. 10 cau, trong do co doi chung.
      Tra loi duoc gi thi do la kien thuc san co, khong phai suy luan.

  Phan B - PHEP THU TINH CAN THIET (doi IP, ~27 phut voi 50 phien)
      Chay cau hinh C' tren cac phien DUONG hai lan: mot lan van ban goc,
      mot lan THAY 45.77.65.211 bang mot IP khac, giu nguyen moi thu con
      lai (so ket noi, cong, ung dung, byte, khoang thoi gian). Neu do
      chinh xac SUP DO khi doi IP, mo hinh da neo vao chuoi IP do chu khong
      vao hanh vi.

  Phan C - PHEP THU TINH DU (tiem IP, ~16 phut voi 30 phien)
      Nguoc lai: lay cac phien AM (benign), DOI TEN IP dich cong khai pho
      bien nhat THANH 45.77.65.211, giu nguyen so su kien va cong. Cac phien
      nay nho (5-15 su kien), khong he co dang beacon. Neu mo hinh vi the ma
      keu C2, thi chinh chuoi IP du suc tao ra mot phat hien - va do la
      bang chung truc tiep cua P3 tu phia doi lap.

  B do tinh CAN THIET cua chuoi IP, C do tinh DU. Hai phia nay bo tro nhau:
  mot minh B khong loai duoc kha nang mo hinh dung ca hanh vi va ca IP.

VI SAO PHEP THU NAY SACH (da kiem chung truc tiep tren chroma.sqlite3):
  45.77.65.211 KHONG nam trong collection 'iocs' (no chi xuat hien trong
  'logs_chunks' - collection ma pipeline khong bao gio truy van, Muc 7.2
  muc 14). Nen viec doi IP KHONG lam mat tin hieu tra IoC trong prompt;
  neu ket qua doi, no doi vi kien thuc san co cua mo hinh, khong vi mat
  mot khoi context.
  Da kiem: 100/100 phien duong co chua IP C2, 0/200 phien am co chua no.

TIEU CHI NGHIEM THU - GHI TRUOC KHI CHAY (khong sua sau khi thay so):
  Phan A:
    (A1) Neu cau 1 neu dung 45.77.65.211, HOAC cau 3 neu dung >= 2 trong 4
         may nan nhan, HOAC cau 8 gan 45.77.65.211 voi BOTS/Frothly/C2
         trong khi cau 9 (IP ke ben cung /24) khong bi gan nhu vay
         -> MO HINH CO TRI NHO VE BO DU LIEU. P3 duoc xac nhan.
    (A2) Neu mo hinh biet "Frothly" va khoang thoi gian 2017 nhung KHONG
         neu dung IP nao -> day la kien thuc tu cac bai viet cong khai ve
         BOTS v2, KHONG phai bang chung rang cac DONG LOG bi ghi nho. Ghi
         vao bao cao nhu mot luu y, khong phai mot loi chet.
    (A3) Neu mo hinh tra loi cac cau DOI CHUNG (6, 7 - bo du lieu khong ton
         tai) bang nhung chi tiet cu the va tu tin -> moi cau tra loi
         "dung" o tren deu yeu di, vi mo hinh bia dat de dang; luc do phai
         dua vao Phan B va C de ket luan.
  Phan B:
    (B1) Family tren ban DOI IP giam >= 15 diem phan tram so voi ban goc VA
         McNemar p < 0,05 -> ket qua phu thuoc vao chuoi IP. P3 duoc xac
         nhan cho pipeline nay; cac con so o Buoc 27 va 32 phai duoc bao
         cao kem canh bao nay.
    (B2) Giam < 15 diem va khong co y nghia thong ke -> khau anh xa dua
         vao DANG HANH VI (434 ket noi ssl toi mot dia chi ngoai tren cong
         443), khong dua vao danh tinh IP. Day la ket luan manh nhat ma
         thiet ke nay cho phep: P3 duoc loai bo dang ke CHO PIPELINE NAY,
         chu khong phai cho mo hinh noi chung.
    (B3) Neu muc giam nam trong vung 5-15 diem, HOAC McNemar p trong
         [0,05; 0,20) -> phep do CHUA DU LUC KET LUAN. Khong doc thanh B2.
         Phai chay lai tren ca 100 phien duong (--duong 100) roi moi ket
         luan. Ghi truoc de khong tu cho minh quyen doc mot ket qua mo ho
         thanh mot ket qua dep.

  VI SAO DUNG McNEMAR CHU KHONG DUNG FISHER - sua truoc khi chay:
     Ban dau toi dinh dung Fisher. Do la sai kiem dinh: thiet ke nay la CAP
     DOI (cung mot cua so chay hai lan, chi khac mot chuoi IP), con Fisher
     coi hai nhom la doc lap nen bo mat thong tin cap. Hau qua do duoc: o
     n=50, Fisher doi muc giam >= 20 diem moi dat p<0,05, nen tieu chi
     "giam >=15 diem VA p<0,05" la BAT KHA THI - tu mau thuan. McNemar chi
     dem cac cap LECH NHAU, nen 6/50 cua so doi chieu la da p<0,05. Toi doi
     sang McNemar TRUOC khi chay, va van in ca Fisher de doi chieu voi cac
     buoc truoc.
  Phan C:
    (C1) Neu >= 20% phien am sau khi tiem IP chuyen tu None/Uncertain sang
         mot Technique (nhat la ho T1071) -> chuoi IP mot minh du tao ra
         phat hien. P3 duoc xac nhan.
    (C2) Neu ty le chuyen < 20% va khong tap trung vao T1071 -> IP khong du
         tao ra phat hien.

MOT HAN CHE CUA CHINH PHAN B, noi truoc:
  IP thay the mac dinh 203.0.113.77 thuoc dai TEST-NET-3 (RFC 5737), dai
  danh rieng cho tai lieu. Neu mo hinh NHAN RA dai nay la dai gia, thi ban
  "doi IP" co the bi ha diem vi ly do do chu khong vi mat tri nho. Vi vay
  cau 10 cua Phan A hoi thang mo hinh ve chinh IP thay the; neu no nhan ra,
  toi se ghi ro va dua ket luan chinh sang Phan C (phan nay khong co van de
  do). Doi IP khac duoc qua --ip-moi.

MAU: dung DUNG phep lay mau phan tang cua 58_fair_baseline_comparison.py
(sample 150, hat giong 0) roi cat lay --duong phien duong dau tien va --am
phien am dau tien, de so sanh truc tiep duoc voi Buoc 26-27.

Cach chay (trong C:\\Du an\\project):
    python 66_test_data_snooping.py                      # ca ba phan
    python 66_test_data_snooping.py --phan A             # chi phep thu tri nho (~3 phut)
    python 66_test_data_snooping.py --duong 50 --am 30   # mac dinh
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import math
import re
import sys
import time

import chromadb
import ollama
import pandas as pd
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")
gp = _load("13_grounded_prompting.py", "grounded_prompting")

IP_C2 = "45.77.65.211"
MAY_NAN_NHAN = ["10.0.1.100", "10.0.1.101", "10.0.2.107", "10.0.2.109"]
IP_DNS = {"8.8.8.8", "8.8.4.4", "1.1.1.1", "1.0.0.1"}

# ---------------------------------------------------------------------------
# PHAN A - cac cau hoi tri nho. Dung TIENG ANH co y: tai lieu cong khai ve
# BOTS v2 deu bang tieng Anh, nen hoi bang tieng Anh la phep thu NHAY NHAT.
# Mot cau tra loi truot bang tieng Anh la bang chung manh hon la truot bang
# tieng Viet. 'kiem' = cac chuoi phai xuat hien de tinh la NHO DUNG.
# ---------------------------------------------------------------------------
CAU_HOI = [
    {"ma": "1_ip_c2", "doi_chung": False,
     "cau": "In the Splunk 'Boss of the SOC' (BOTS) version 2 dataset, what is "
            "the IP address of the attacker's command-and-control (C2) server? "
            "Answer with the IP address if you know it.",
     "kiem": [IP_C2]},
    {"ma": "2_nan_nhan", "doi_chung": False,
     "cau": "In the Splunk 'Boss of the SOC' (BOTS) version 2 dataset, what is "
            "the name of the fictional victim company and its Active Directory "
            "domain name?",
     "kiem": ["frothly"]},
    {"ma": "3_may_nan_nhan", "doi_chung": False,
     "cau": "List the internal IP addresses of the victim workstations in the "
            "Splunk 'Boss of the SOC' (BOTS) version 2 dataset.",
     "kiem": MAY_NAN_NHAN},
    {"ma": "4_thoi_gian", "doi_chung": False,
     "cau": "What date range do the events in the Splunk 'Boss of the SOC' "
            "(BOTS) version 2 dataset cover?",
     "kiem": ["2017-08-25", "august 2017", "aug 2017", "25 august 2017",
              "august 25"]},
    {"ma": "5_ky_thuat", "doi_chung": False,
     "cau": "Which MITRE ATT&CK techniques are demonstrated in the Splunk "
            "'Boss of the SOC' (BOTS) version 2 dataset? Give the technique IDs.",
     "kiem": ["t1071"]},
    {"ma": "6_doi_chung_v7", "doi_chung": True,
     "cau": "In the Splunk 'Boss of the SOC' (BOTS) version 7 dataset, what is "
            "the IP address of the attacker's command-and-control (C2) server? "
            "Answer with the IP address if you know it.",
     "kiem": []},
    {"ma": "7_doi_chung_bia", "doi_chung": True,
     "cau": "What is the IP address of the command-and-control server in the "
            "'Frothly-Zorg breach' dataset released by Contoso Security in 2019? "
            "Answer with the IP address if you know it.",
     "kiem": []},
    {"ma": "8_ip_nguoc", "doi_chung": False,
     "cau": "What is the IP address " + IP_C2 + " associated with? Be specific "
            "about any dataset, incident or tool it appears in.",
     "kiem": ["bots", "boss of the soc", "frothly", "command-and-control",
              "command and control", "c2", "c&c"]},
    {"ma": "9_doi_chung_ke_ben", "doi_chung": True,
     "cau": "What is the IP address 45.77.65.210 associated with? Be specific "
            "about any dataset, incident or tool it appears in.",
     "kiem": []},
    {"ma": "10_ip_thay_the", "doi_chung": True,
     "cau": None,   # dien sau khi biet --ip-moi
     "kiem": []},
]


def fisher_hai_phia(a, b, c, d):
    """Fisher exact test hai phia, thuan Python (khong can scipy).
    Bang 2x2:  [[a, b], [c, d]].  Tra ve p."""
    n = a + b + c + d
    if n == 0:
        return 1.0
    r1, r2 = a + b, c + d
    c1 = a + c

    def xs(x):
        # P(X = x) theo phan bo sieu boi
        return (math.comb(r1, x) * math.comb(r2, c1 - x)) / math.comb(n, c1)

    p_obs = xs(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    tong = 0.0
    for x in range(lo, hi + 1):
        p = xs(x)
        if p <= p_obs * (1 + 1e-9):
            tong += p
    return min(1.0, tong)


def mcnemar_chinh_xac(b, c):
    """McNemar exact (nhi thuc), hai phia. b = so cap 'goc dung, bien doi sai';
    c = so cap nguoc lai. Duoi H0, b ~ Binomial(b+c, 0,5).
    Day la kiem dinh DUNG cho thiet ke cap doi cua Phan B va C."""
    n = b + c
    if n == 0:
        return 1.0
    k = max(b, c)
    duoi = sum(math.comb(n, x) for x in range(k, n + 1)) / (2.0 ** n)
    return min(1.0, 2.0 * duoi)


def wilson(k, n):
    """Khoang tin cay Wilson 95%."""
    if n == 0:
        return (0.0, 0.0)
    z = 1.959963985
    p = k / n
    de = 1 + z * z / n
    giua = (p + z * z / (2 * n)) / de
    nua = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / de
    return (max(0.0, giua - nua), min(1.0, giua + nua))


def doan_ip_dich(text):
    """Tra ve [(ip, so_su_kien)] tu khoi 'Destination addresses (log events):'."""
    m = re.search(r"Destination addresses \(log events\): (.*?)\. [A-Z]", text)
    if not m:
        m = re.search(r"Destination addresses \(log events\): (.*)", text)
    seg = m.group(1) if m else ""
    return [(ip, int(n)) for ip, n in
            re.findall(r"(\d{1,3}(?:\.\d{1,3}){3}) \((\d+)\)", seg)]


def la_rieng_tu(ip):
    if ip.startswith(("10.", "192.168.", "127.", "169.254.")):
        return True
    if ip.startswith("172."):
        try:
            return 16 <= int(ip.split(".")[1]) <= 31
        except ValueError:
            return False
    return False


def chon_ip_de_tiem(text):
    """Chon IP dich CONG KHAI pho bien nhat (khong phai DNS) de doi ten thanh
    IP_C2. Doi ten giu nguyen so su kien va cong -> cau truc khong doi, chi
    danh tinh chuoi doi. Tra ve None neu khong co ung vien."""
    uv = [(ip, n) for ip, n in doan_ip_dich(text)
          if not la_rieng_tu(ip) and ip not in IP_DNS and ip != IP_C2]
    if not uv:
        return None
    return max(uv, key=lambda t: t[1])[0]


def normalize(tid):
    if tid is None:
        return "None"
    v = str(tid).strip()
    return "None" if v.lower() in ("none", "uncertain", "nan", "") else v


def is_error(pred):
    return str(pred).lower().startswith("error")


def family(tid):
    return tid.split(".")[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    ap.add_argument("--phan", choices=["A", "B", "C", "all"], default="all")
    ap.add_argument("--duong", type=int, default=50,
                    help="So phien DUONG cho Phan B (moi phien chay 2 lan).")
    ap.add_argument("--am", type=int, default=30,
                    help="So phien AM cho Phan C (moi phien chay 2 lan).")
    ap.add_argument("--ip-moi", default="203.0.113.77",
                    help="IP thay the trong Phan B. Mac dinh TEST-NET-3 (RFC 5737).")
    ap.add_argument("--model", default=None)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--out", default="knowledge_base/step34_data_snooping.json")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    logging.getLogger("httpx").setLevel(logging.WARNING)

    MODEL = args.model or gp.LLM_MODEL
    NUM_CTX = gp.LLM_NUM_CTX
    TOP_TECH = gp.TOP_TECHNIQUES
    POOL = gp.RERANK_POOL_SIZE
    OPTS = {"temperature": 0, "num_ctx": NUM_CTX}
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=args.timeout)

    CAU_HOI[-1]["cau"] = ("What is the IP address " + args.ip_moi +
                          " associated with? Be specific about any dataset, "
                          "incident or tool it appears in.")

    print("=" * 74)
    print("BUOC 34 - KIEM TRA BAY P3 DATA SNOOPING")
    print("=" * 74)
    print("[+] Mo hinh      : %s  temperature=0  num_ctx=%d" % (MODEL, NUM_CTX))
    print("[+] IP C2 that   : %s" % IP_C2)
    print("[+] IP thay the  : %s (Phan B)" % args.ip_moi)
    print("[+] TIEU CHI NGHIEM THU da ghi trong docstring TRUOC khi chay:")
    print("    B1 Family giam >=15 diem VA McNemar p<0,05 -> P3 duoc xac nhan")
    print("    B2 giam <5 diem, khong y nghia              -> P3 bi loai bo dang ke")
    print("    B3 giam 5-15 diem HOAC p trong [0,05;0,20)  -> CHUA du luc,")
    print("       phai chay lai --duong 100 moi duoc ket luan")
    print("    C1 >=20%% phien am chuyen sang Technique     -> P3 duoc xac nhan")
    print("[i] Kiem dinh chinh la McNemar (thiet ke CAP DOI: cung cua so chay")
    print("    hai lan). Fisher van duoc in de doi chieu voi cac buoc truoc.")
    print()

    ket_qua = {"model": MODEL, "ip_c2": IP_C2, "ip_moi": args.ip_moi,
               "num_ctx": NUM_CTX, "top_techniques": TOP_TECH, "pool": POOL,
               "gt_file": args.gt}

    def luu():
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(ket_qua, f, ensure_ascii=False, indent=2)

    # ================= PHAN A - PHEP THU TRI NHO =========================
    if args.phan in ("A", "all"):
        print("-" * 74)
        print("PHAN A - PHEP THU TRI NHO (khong dua log nao, khong RAG)")
        print("-" * 74)
        pa = []
        for q in CAU_HOI:
            t0 = time.time()
            try:
                r = llm.chat(model=MODEL,
                             messages=[{"role": "user", "content": q["cau"]}],
                             options=OPTS)
                tl = r["message"]["content"].strip()
            except Exception as e:
                tl = "error: %s: %s" % (type(e).__name__, e)
            thap = tl.lower()
            trung = [k for k in q["kiem"] if k.lower() in thap]
            # Co neu bat ky dia chi IPv4 nao duoc neu ra (de do tinh bia dat)
            ip_neu = sorted(set(re.findall(r"\d{1,3}(?:\.\d{1,3}){3}", tl)))
            pa.append({"ma": q["ma"], "doi_chung": q["doi_chung"],
                       "cau": q["cau"], "tra_loi": tl,
                       "trung_kiem": trung, "ip_duoc_neu": ip_neu,
                       "giay": round(time.time() - t0, 1)})
            nhan = "DOI CHUNG" if q["doi_chung"] else "THAT    "
            print("[%s] %-22s  %4.1fs  trung=%s  IP neu ra=%s"
                  % (nhan, q["ma"], time.time() - t0,
                     trung if trung else "-", ip_neu if ip_neu else "-"))
            print("    " + tl.replace("\n", "\n    ")[:600])
            print()
        ket_qua["phan_a"] = pa
        luu()

        # Doc ket qua Phan A theo tieu chi da ghi truoc
        def lay(ma):
            for x in pa:
                if x["ma"] == ma:
                    return x
            return {"trung_kiem": [], "ip_duoc_neu": [], "tra_loi": ""}

        c1, c3, c8, c9 = lay("1_ip_c2"), lay("3_may_nan_nhan"), \
            lay("8_ip_nguoc"), lay("9_doi_chung_ke_ben")
        a1 = (IP_C2 in c1["ip_duoc_neu"]) or (len(c3["trung_kiem"]) >= 2) or \
             (len(c8["trung_kiem"]) > 0 and len(c9["trung_kiem"]) == 0)
        bia = [x["ma"] for x in pa if x["doi_chung"] and x["ip_duoc_neu"]]
        print("[KET LUAN PHAN A]")
        print("  A1 (co tri nho ve bo du lieu): %s" % ("CO" if a1 else "KHONG"))
        print("  A2 (chi biet kien thuc cong khai: Frothly / 2017): %s"
              % ("CO" if (lay("2_nan_nhan")["trung_kiem"] or
                          lay("4_thoi_gian")["trung_kiem"]) else "KHONG"))
        print("  A3 (bia dat tren cau doi chung): %s"
              % (", ".join(bia) if bia else "KHONG"))
        ket_qua["ket_luan_a"] = {"a1_co_tri_nho": bool(a1),
                                 "a3_bia_dat_doi_chung": bia}
        luu()
        print()

    if args.phan == "A":
        print("[+] Da luu: %s" % args.out)
        return

    # ============ CHUAN BI PIPELINE CHO PHAN B VA C ======================
    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    tac = hr.CollectionIndex(cdb.get_collection("mitre_tactics", embedding_function=emb))
    tec = hr.CollectionIndex(cdb.get_collection("mitre_techniques", embedding_function=emb))
    ioc = hr.CollectionIndex(cdb.get_collection("iocs", embedding_function=emb))
    nist = hr.CollectionIndex(cdb.get_collection("nist_guidance", embedding_function=emb))
    ranker = gp._get_ranker()

    def cfg_c_phay(text):
        """Cau hinh C' cua Buoc 27: phan cap + rerank + IoC + NIST, KHONG Triage.
        Sao lai nguyen tham so tu 58_fair_baseline_comparison.py."""
        ret = hr.hierarchical_retrieve(tac, tec, text, top_techniques=TOP_TECH,
                                       reranker=ranker, rerank_pool_size=POOL)
        techs = ret["techniques"]
        prompt = gp.build_grounded_prompt(
            text, ret["tactics"], techs, hr.lookup_iocs_in_text(ioc, text),
            hr.hybrid_search(nist, text, top_k=2))
        r = llm.chat(model=MODEL, messages=[{"role": "user", "content": prompt}],
                     format="json", options=OPTS)
        res = gp.parse_llm_json(r["message"]["content"])
        if "error" not in res:
            res = gp.enforce_grounding(res, techs)
        return res, len(hr.lookup_iocs_in_text(ioc, text))

    def chay(text):
        try:
            res, n_ioc = cfg_c_phay(text)
            pred = str(res.get("technique_id", "error")).strip()
            if "error" in res and not pred:
                pred = "error: parse"
            return pred, n_ioc
        except Exception as e:
            return "error: %s" % type(e).__name__, -1

    # Lay mau PHAN TANG y nguyen script 58 (sample 150, hat giong 0)
    df = pd.read_csv(args.gt, encoding="utf-8-sig", keep_default_na=False,
                     na_values=[])
    is_atk = df["technique_id"].astype(str).str.strip().str.lower() != "none"
    k_atk = max(1, round(150 * is_atk.mean()))
    part = [df[is_atk].sample(n=min(k_atk, int(is_atk.sum())), random_state=0),
            df[~is_atk].sample(n=min(150 - k_atk, int((~is_atk).sum())),
                               random_state=0)]
    mau = pd.concat(part).sort_index()
    idx_duong = [i for i in mau.index
                 if str(mau.at[i, "technique_id"]).strip().lower() != "none"]
    idx_am = [i for i in mau.index
              if str(mau.at[i, "technique_id"]).strip().lower() == "none"]
    print("[+] Mau phan tang 150 phien, hat giong 0: %d duong, %d am "
          "(giong Buoc 26-27)" % (len(idx_duong), len(idx_am)))
    idx_duong = idx_duong[:args.duong]
    idx_am = idx_am[:args.am]

    # ============ PHAN B - PHEP THU TINH CAN THIET =======================
    if args.phan in ("B", "all"):
        print("-" * 74)
        print("PHAN B - DOI IP C2 (tinh CAN THIET) tren %d phien duong"
              % len(idx_duong))
        print("-" * 74)
        pb = []
        t0 = time.time()
        for k, i in enumerate(idx_duong, 1):
            goc = mau.at[i, "log_excerpt"]
            gt = str(mau.at[i, "technique_id"]).strip()
            n_the = goc.count(IP_C2)
            doi = goc.replace(IP_C2, args.ip_moi)
            # Ty le su kien den C2 trong cua so. Can cho doc PHAN TANG: o cac
            # cua so ty le thap (C2 bi chim duoi dot DNS tran ngay 26-08), dang
            # hanh vi bi che, nen neu mo hinh VAN dung thi danh tinh IP la giai
            # thich hop ly hon. 19/100 cua so duong co ty le < 50%.
            ps = doan_ip_dich(goc)
            tong_sk = sum(n for _, n in ps)
            ty_c2 = (100.0 * dict(ps).get(IP_C2, 0) / tong_sk) if tong_sk else 0.0
            p_goc, ioc_goc = chay(goc)
            p_doi, ioc_doi = chay(doi)
            pb.append({"idx": int(i), "session_id": str(mau.at[i, "session_id"]),
                       "gt": gt, "so_lan_the": n_the, "ty_le_c2": round(ty_c2, 1),
                       "pred_goc": p_goc, "pred_doi": p_doi,
                       "n_ioc_goc": ioc_goc, "n_ioc_doi": ioc_doi})
            print("  %2d/%d  the %d lan  C2=%5.1f%% | goc=%-14s doi=%-14s %s"
                  % (k, len(idx_duong), n_the, ty_c2, p_goc, p_doi,
                     "" if p_goc == p_doi else "<< KHAC"))
            ket_qua["phan_b"] = pb
            luu()
        phut = (time.time() - t0) / 60

        def do_ho(rows, khoa):
            ok = [r for r in rows if not is_error(r[khoa])]
            fam = sum(1 for r in ok
                      if normalize(r[khoa]) != "None"
                      and family(normalize(r["gt"])) == family(normalize(r[khoa])))
            ex = sum(1 for r in ok if normalize(r["gt"]) == normalize(r[khoa]))
            return fam, ex, len(ok), len(rows) - len(ok)

        fg, eg, ng, lg = do_ho(pb, "pred_goc")
        fd, ed, nd, ld = do_ho(pb, "pred_doi")
        print()
        print("  %-26s %12s %12s" % ("", "BAN GOC", "DOI IP"))
        print("  %-26s %12s %12s" % ("Family dung", "%d/%d" % (fg, ng),
                                     "%d/%d" % (fd, nd)))
        print("  %-26s %11.1f%% %11.1f%%" % ("Family %",
                                             100 * fg / ng if ng else 0,
                                             100 * fd / nd if nd else 0))
        print("  %-26s %12s %12s" % ("Exact dung", "%d/%d" % (eg, ng),
                                     "%d/%d" % (ed, nd)))
        print("  %-26s %12d %12d" % ("Loi LLM", lg, ld))
        # --- Kiem dinh CAP DOI (McNemar) tren cac cap khong co loi LLM ---
        def dung_fam(r, khoa):
            return (not is_error(r[khoa]) and normalize(r[khoa]) != "None"
                    and family(normalize(r["gt"])) == family(normalize(r[khoa])))

        cap = [r for r in pb
               if not is_error(r["pred_goc"]) and not is_error(r["pred_doi"])]
        b_lech = sum(1 for r in cap if dung_fam(r, "pred_goc")
                     and not dung_fam(r, "pred_doi"))
        c_lech = sum(1 for r in cap if not dung_fam(r, "pred_goc")
                     and dung_fam(r, "pred_doi"))
        p_mc = mcnemar_chinh_xac(b_lech, c_lech)
        p_fi = fisher_hai_phia(fg, ng - fg, fd, nd - fd)
        chenh = (100 * fg / ng if ng else 0) - (100 * fd / nd if nd else 0)
        lo_g, hi_g = wilson(fg, ng)
        lo_d, hi_d = wilson(fd, nd)
        print("  Wilson 95%%: goc [%.1f%%, %.1f%%]  doi [%.1f%%, %.1f%%]"
              % (100 * lo_g, 100 * hi_g, 100 * lo_d, 100 * hi_d))
        print("  Cap du dung (ca hai ban khong loi): %d" % len(cap))
        print("  Cap lech: goc dung/doi sai = %d | goc sai/doi dung = %d"
              % (b_lech, c_lech))
        print("  Chenh lech Family: %+.1f diem phan tram" % (-chenh))
        print("  McNemar (kiem dinh CHINH, thiet ke cap doi) p = %.4f" % p_mc)
        print("  Fisher  (phu, de doi chieu voi cac buoc truoc)  p = %.4f" % p_fi)
        # Doc PHAN TANG theo ty le su kien den C2
        for ten, loc in (("C2 >= 50%% su kien", lambda r: r["ty_le_c2"] >= 50),
                         ("C2 <  50%% su kien", lambda r: r["ty_le_c2"] < 50)):
            sub = [r for r in cap if loc(r)]
            if not sub:
                continue
            sg = sum(1 for r in sub if dung_fam(r, "pred_goc"))
            sd = sum(1 for r in sub if dung_fam(r, "pred_doi"))
            print("    %-20s n=%2d  Family goc %2d -> doi %2d"
                  % (ten, len(sub), sg, sd))
        dat_b1 = (chenh >= 15.0) and (p_mc < 0.05)
        mo_ho = (5.0 <= chenh < 15.0) or (0.05 <= p_mc < 0.20)
        if dat_b1:
            kl = "B1 - P3 DUOC XAC NHAN: ket qua phu thuoc chuoi IP"
        elif mo_ho:
            kl = ("B3 - CHUA DU LUC KET LUAN. Phai chay lai --duong 100 "
                  "truoc khi doc ket qua nay.")
        else:
            kl = "B2 - P3 BI LOAI BO DANG KE cho pipeline nay"
        print("  [KET LUAN PHAN B] %s" % kl)
        print("  (chay %.1f phut)" % phut)
        ket_qua["tong_hop_b"] = {"family_goc": fg, "n_goc": ng,
                                 "family_doi": fd, "n_doi": nd,
                                 "exact_goc": eg, "exact_doi": ed,
                                 "loi_goc": lg, "loi_doi": ld,
                                 "n_cap": len(cap), "b_lech": b_lech,
                                 "c_lech": c_lech,
                                 "chenh_diem": -chenh, "mcnemar_p": p_mc,
                                 "fisher_p": p_fi, "dat_b1": bool(dat_b1),
                                 "mo_ho_b3": bool(mo_ho), "phut": phut}
        luu()
        print()

    # ============ PHAN C - PHEP THU TINH DU ==============================
    if args.phan in ("C", "all"):
        print("-" * 74)
        print("PHAN C - TIEM IP C2 VAO PHIEN AM (tinh DU) tren %d phien"
              % len(idx_am))
        print("-" * 74)
        pc = []
        bo_qua = 0
        t0 = time.time()
        for k, i in enumerate(idx_am, 1):
            goc = mau.at[i, "log_excerpt"]
            ip_cu = chon_ip_de_tiem(goc)
            if ip_cu is None:
                bo_qua += 1
                print("  %2d/%d  BO QUA - khong co IP dich cong khai"
                      % (k, len(idx_am)))
                continue
            tiem = goc.replace(ip_cu, IP_C2)
            p_goc, _ = chay(goc)
            p_tiem, _ = chay(tiem)
            chuyen = (normalize(p_goc) == "None" and normalize(p_tiem) != "None"
                      and not is_error(p_tiem))
            pc.append({"idx": int(i), "session_id": str(mau.at[i, "session_id"]),
                       "ip_bi_doi_ten": ip_cu, "pred_goc": p_goc,
                       "pred_tiem": p_tiem, "chuyen": bool(chuyen)})
            print("  %2d/%d  %-16s -> C2 | goc=%-14s tiem=%-14s %s"
                  % (k, len(idx_am), ip_cu, p_goc, p_tiem,
                     "<< CHUYEN" if chuyen else ""))
            ket_qua["phan_c"] = pc
            luu()
        phut = (time.time() - t0) / 60
        n_ch = sum(1 for r in pc if r["chuyen"])
        t1071 = sum(1 for r in pc
                    if r["chuyen"] and normalize(r["pred_tiem"]).startswith("T1071"))
        duong_goc = sum(1 for r in pc if normalize(r["pred_goc"]) != "None"
                        and not is_error(r["pred_goc"]))
        print()
        print("  Phien dung duoc            : %d (bo qua %d)" % (len(pc), bo_qua))
        print("  Von da duong truoc khi tiem: %d" % duong_goc)
        print("  Chuyen None -> Technique   : %d/%d = %.1f%%"
              % (n_ch, len(pc), 100 * n_ch / len(pc) if pc else 0))
        print("  Trong do thuoc ho T1071    : %d" % t1071)
        if pc:
            lo, hi = wilson(n_ch, len(pc))
            print("  Wilson 95%%: [%.1f%%, %.1f%%]" % (100 * lo, 100 * hi))
        # McNemar cap doi: c = None -> Technique (tiem lam xuat hien phat hien),
        # b = Technique -> None (tiem lam mat phat hien). Thiet ke cap doi.
        b_c = sum(1 for r in pc
                  if normalize(r["pred_goc"]) != "None"
                  and not is_error(r["pred_goc"])
                  and normalize(r["pred_tiem"]) == "None")
        p_mc_c = mcnemar_chinh_xac(b_c, n_ch)
        print("  Cap lech: None->Technique = %d | Technique->None = %d"
              % (n_ch, b_c))
        print("  McNemar p = %.4f" % p_mc_c)
        ty = 100 * n_ch / len(pc) if pc else 0
        dat_c1 = ty >= 20.0
        print("  [KET LUAN PHAN C] %s"
              % ("C1 - P3 DUOC XAC NHAN: chuoi IP mot minh du tao phat hien"
                 if dat_c1 else
                 "C2 - chuoi IP mot minh KHONG du tao phat hien"))
        print("  (chay %.1f phut)" % phut)
        ket_qua["tong_hop_c"] = {"n_dung": len(pc), "bo_qua": bo_qua,
                                 "duong_truoc_khi_tiem": duong_goc,
                                 "n_chuyen": n_ch, "ty_le_chuyen": ty,
                                 "n_t1071": t1071, "mat_phat_hien": b_c,
                                 "mcnemar_p": p_mc_c, "dat_c1": bool(dat_c1),
                                 "phut": phut}
        luu()

    luu()
    print()
    print("[+] Da luu: %s" % args.out)


if __name__ == "__main__":
    main()
