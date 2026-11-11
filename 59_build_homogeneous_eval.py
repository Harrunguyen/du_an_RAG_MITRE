# -*- coding: utf-8 -*-
"""
59_build_homogeneous_eval.py   (KHONG goi LLM - chay trong vai chuc giay)
--------------------------------------------------------------------
GD5 - Buoc 25: XAY BO DANH GIA DONG NHAT, VA DO LAI BAI TOAN PHAT HIEN TREN
DU LIEU THUC TE HON.

== VI SAO PHAI LAM ==
Bo Ground Truth 72 phien KHONG dong nhat ve nguon log:
  - 12 phien tan cong : ban tom tat thong ke luu luong Palo Alto (pan:traffic),
                        dang "Network traffic summary: 223 connections (...)".
  - 60 phien benign   : NHAT KY WINDOWS THO - LogName=Security EventCode=4688
                        tao tien trinh, va Sysmon XML. scenario =
                        execution_persistence o ca 60 dong.
Hai lop khac nhau dong thoi ve nguon log, cach bieu dien va loai hoat dong.
Nen moi chi so Precision / Recall / F1 / TP / FP / TN / FN trong de tai dang
do xem he thong co phan biet duoc "ban tom tat Palo Alto" voi "nhat ky Windows
tho" hay khong - mot viec de va khong lien quan den phat hien C2.

Dieu nay DA duoc ghi trong docstring cua 41_rebuild_attack_excerpts.py ("60
phien benign giu nguyen y nguyen (van la nhat ky Windows)"), nhung chi nhu mot
ghi chu pham vi; hau qua cua no doi voi tinh hop le cua phep do thi chua ai
nhan ra. Do la cho bo sot, khong phai du lieu bi che.

Chi so KHONG bi anh huong: do chinh xac anh xa Technique (Exact / Family), vi
no chi tinh tren 12 phien tan cong - cung nguon log, cung dinh dang, va hai
cau hinh so sanh chay tren dau vao y het nhau. Ket luan RQ2 (12/12 so voi
5/12, p = 0,0046) giu nguyen.

== VAN DE THU HAI, SAU HON: HAI FILE DA BI TACH ==
normalized_logs_c2_traffic.parquet chi chua DUNG MOT dia chi dich
(45.77.65.211). Nen moi cua so dung tu file do co muc tap trung = 1,00 BOI
CACH LOC FILE, khong phai boi tinh chat cua C2. Bo phat hien theo luat o Buoc
14 dat 11/12 voi nguong thang la "tap trung >= 0,90" - no dang khai thac chinh
hien vat nay.

Trong thuc te mot may vua co luu luong C2 vua co luu luong thuong trong cung
mot cua so. File nay HOP NHAT hai parquet lai roi cat cua so tren du lieu
hop nhat, nen moi cua so chua dung nhung gi may do da lam trong 10 phut do.

== CACH XAY BO DANH GIA (phat bieu ro de kiem chung lai duoc) ==
  1. Hop nhat normalized_logs_benign_traffic.parquet (104.038 dong, 17 src_ip,
     282 dst_ip) va normalized_logs_c2_traffic.parquet (41.816 dong, 4 src_ip,
     1 dst_ip). Ca hai cung source_type = pan:traffic, cung khoang thoi gian
     25-26/08/2017. File benign co 0 dong tai 45.77.65.211 - da kiem tra.
  2. Cat cua so KHONG CHONG LAP: 10 phut, buoc 10 phut, nhom theo src_ip.
     Khong chong lap la co y: cua so chong lap tao ra cac dong tuong quan voi
     nhau, lam co mau trong ra lon hon thuc te.
  3. Giu cua so co >= MIN_EVENTS su kien va >= 3 session rieng biet (can >= 3
     de tinh duoc khoang thoi gian giua cac ket noi).
  4. NHAN sinh bang LUAT, phat bieu nguyen van: cua so la DUONG neu co >= 1 su
     kien toi 45.77.65.211 - dia chi C2 cua bo BOTS v2; nguoc lai la AM.
     Day la luat khach quan, KHONG phai phan doan cua nguoi. Gioi han cua no:
     lop am chi dam bao khong co C2 NAY, khong dam bao cua so hoan toan lanh
     tinh. Phai ghi dung nhu vay trong bao cao.
  5. Tom tat moi cua so bang CHINH ham build_summary cua
     41_rebuild_attack_excerpts.py, nen van ban cua ca hai lop co dinh dang
     Y HET NHAU va khong co cau ket luan C2.

== TIEU CHI DAT RA CHO CAU HOI CUA BUOC 14 ==
Buoc 14 dat ra cau hoi: ba con so trong ban tom tat (so ket noi, muc tap
trung, do deu cua nhip) co du de tach hai lop khong? Tieu chi o day:
    phat hien >= 80% cua so duong VA bao dong sai <= 10%.
MINH BACH: toi DA do thu truoc khi viet file nay, nen day KHONG phai mot phep
tien dang ky mu. Nguong duoc viet ra de nguoi doc doi chieu, va de khong ai
(ke ca toi) chon lai nguong sau khi nhin bang. Ket qua thuc te: khong bo
nguong nao trong luoi dat duoc - diem tot nhat la 57/100 voi 13% bao dong sai.

AN TOAN:
  - KHONG ghi de bat ky file nao dang co. Chi tao ground_truth_v3_homogeneous.csv.
  - KHONG sua hai file parquet.
  - Cac cot nhan ghi dung su that: annotator = "rule:c2_ip_match" (khong phai
    ten nguoi), double_label_check = False.

Cach chay (trong C:\\Du an\\project, noi co cac file normalized_logs_*.parquet):
    python 59_build_homogeneous_eval.py > step25_homogeneous.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import statistics
import sys

import pandas as pd

C2_IP = "45.77.65.211"          # dia chi C2 cua bo BOTS v2
WINDOW_MIN = 10                 # do dai cua so, phut - giong Buoc 11
STEP_MIN = 10                   # buoc truot = do dai -> KHONG chong lap
MIN_EVENTS = 5                  # so su kien toi thieu de giu cua so
MIN_SESSIONS = 3                # can >= 3 session de tinh khoang thoi gian
F_DST, F_SESS = 8, 22           # vi tri cot trong raw_text, giong file 41
CV_SENTINEL = 99.0              # khi trung vi khoang thoi gian = 0

# Tieu chi dat ra cho cau hoi cua Buoc 14
MIN_DETECT_RATE, MAX_FA_RATE = 0.80, 0.10


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def window_features(rows):
    """Ba dac trung ma bo phat hien theo luat o Buoc 14 dung, tinh truc tiep
    tu raw_text. Tra ve None neu cua so qua nho de tinh nhip."""
    dst = collections.Counter()
    sessions = {}
    for ts, raw in zip(rows["timestamp"], rows["raw_text"].astype(str)):
        f = raw.split(",")
        if len(f) <= F_SESS:
            continue
        dst[f[F_DST]] += 1
        sid = f[F_SESS]
        if sid not in sessions or ts < sessions[sid]:
            sessions[sid] = ts
    n_events = sum(dst.values())
    if not n_events or len(sessions) < MIN_SESSIONS:
        return None
    times = sorted(sessions.values())
    gaps = [(times[i + 1] - times[i]).total_seconds() for i in range(len(times) - 1)]
    med, sd = statistics.median(gaps), statistics.pstdev(gaps)
    cv = (sd / med) if med > 0 else (0.0 if sd == 0 else CV_SENTINEL)
    return {"n_conn": len(sessions),
            "concentration": dst.most_common(1)[0][1] / n_events,
            "cv": min(cv, CV_SENTINEL),
            "c2_events": dst.get(C2_IP, 0),
            "n_events": n_events}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benign", default="normalized_logs_benign_traffic.parquet")
    ap.add_argument("--c2", default="normalized_logs_c2_traffic.parquet")
    ap.add_argument("--out", default="knowledge_base/ground_truth_v3_homogeneous.csv")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    rb = _load("41_rebuild_attack_excerpts.py", "rebuild")   # de dung build_summary

    B = pd.read_parquet(args.benign)
    C = pd.read_parquet(args.c2)
    print(f"[+] {args.benign}: {len(B)} dong, {B['src_ip'].nunique()} src_ip, "
          f"{B['dst_ip'].nunique()} dst_ip")
    print(f"[+] {args.c2}: {len(C)} dong, {C['src_ip'].nunique()} src_ip, "
          f"{C['dst_ip'].nunique()} dst_ip")
    n_leak = int((B["dst_ip"].astype(str) == C2_IP).sum())
    print(f"[+] So dong trong file benign co dich = {C2_IP}: {n_leak} "
          f"({'sach' if n_leak == 0 else 'CAN XEM LAI'})")
    if C["dst_ip"].nunique() == 1:
        print(f"[!] File C2 chi co MOT dia chi dich. Moi cua so dung RIENG file do "
              f"se co muc tap trung = 1,00 boi cach loc file. Day la ly do phai "
              f"hop nhat truoc khi cat cua so.")

    M = pd.concat([B, C], ignore_index=True).sort_values("timestamp")
    chung = sorted(set(B["src_ip"]) & set(C["src_ip"]))
    print(f"[+] Hop nhat: {len(M)} dong. src_ip co o CA HAI file: {', '.join(chung)}")
    print(f"[+] Cua so {WINDOW_MIN} phut, buoc {STEP_MIN} phut "
          f"({'KHONG chong lap' if STEP_MIN >= WINDOW_MIN else 'CO chong lap'}), "
          f">= {MIN_EVENTS} su kien, >= {MIN_SESSIONS} session\n")

    W = pd.Timedelta(minutes=WINDOW_MIN)
    S = pd.Timedelta(minutes=STEP_MIN)
    rows_out, feats = [], []
    for ip, g in M.groupby("src_ip"):
        g = g.sort_values("timestamp")
        t0, t1 = g["timestamp"].min(), g["timestamp"].max()
        w = t0
        while w <= t1:
            r = g[(g["timestamp"] >= w) & (g["timestamp"] < w + W)]
            if len(r) >= MIN_EVENTS:
                f = window_features(r)
                if f:
                    nhan = 1 if f["c2_events"] > 0 else 0
                    f["nhan"] = nhan
                    f["src_ip"] = ip
                    feats.append(f)
                    dsts = collections.Counter(
                        str(x).split(",")[F_DST] for x in r["raw_text"].astype(str)
                        if len(str(x).split(",")) > F_DST)
                    rows_out.append({
                        "session_id": f"{ip}_pan:traffic_w{w:%Y-%m-%d %H:%M}",
                        "scenario": "homogeneous_pan_traffic",
                        "double_label_check": False,
                        "annotator": "rule:c2_ip_match",
                        "start_time": f"{w:%Y-%m-%d %H:%M:%S}",
                        "end_time": f"{w + W:%Y-%m-%d %H:%M:%S}",
                        "num_events": len(r),
                        "src_ip": ip,
                        "dst_ip": dsts.most_common(1)[0][0] if dsts else "",
                        "tactic": "command-and-control" if nhan else "",
                        "technique_id": "T1071.001" if nhan else "None",
                        "severity": "High" if nhan else "",
                        "confidence": "High" if nhan else "Medium",
                        "notes": (f"Nhan sinh bang luat: cua so co {f['c2_events']}"
                                  f"/{f['n_events']} su kien toi {C2_IP}."
                                  if nhan else
                                  f"Nhan sinh bang luat: khong co su kien nao toi "
                                  f"{C2_IP}. Chi dam bao khong co C2 NAY, khong "
                                  f"dam bao cua so hoan toan lanh tinh."),
                        "log_excerpt": rb.build_summary(r),
                    })
            w += S

    pos = [x for x in feats if x["nhan"] == 1]
    neg = [x for x in feats if x["nhan"] == 0]
    print("=" * 78)
    print(f"BO DANH GIA: {len(pos)} cua so DUONG (co C2), {len(neg)} cua so AM")
    print("=" * 78)
    for ten, s in (("co C2", pos), ("khong C2", neg)):
        if not s:
            continue
        print(f"  {ten:>9}", end="")
        for k in ("n_conn", "concentration", "cv"):
            v = sorted(x[k] for x in s)
            print(f"   {k} {v[0]:.2f}-{v[-1]:.2f} (tv {v[len(v) // 2]:.2f})", end="")
        print()
    if pos:
        v = sorted(x["c2_events"] / x["n_events"] for x in pos)
        print(f"\n  Ty le su kien C2 trong cua so duong: {v[0]:.3f} - {v[-1]:.3f} "
              f"(trung vi {v[len(v) // 2]:.3f})")
        print(f"  -> Muc tap trung khong con bang 1,00 nhu khi dung rieng file C2.")

    print("\n" + "=" * 78)
    print("CAU HOI CUA BUOC 14, DO LAI TREN DU LIEU HOP NHAT")
    print("=" * 78)
    print(f"Tieu chi: phat hien >= {MIN_DETECT_RATE:.0%} VA bao dong sai "
          f"<= {MAX_FA_RATE:.0%}\n")
    print(f"{'n>=':>7} {'conc>=':>7} {'cv<=':>6} | {'phat hien':>12} "
          f"{'bao dong sai':>14} | {'ket luan':>9}")
    best = None
    for n_min in (10, 30, 50, 100):
        for conc in (0.50, 0.70, 0.90):
            for cv_max in (0.4, 1.0, 1.5):
                d = sum(1 for x in pos if x["n_conn"] >= n_min
                        and x["concentration"] >= conc and x["cv"] <= cv_max)
                fa = sum(1 for x in neg if x["n_conn"] >= n_min
                         and x["concentration"] >= conc and x["cv"] <= cv_max)
                dr = d / len(pos) if pos else 0
                fr = fa / len(neg) if neg else 0
                dat = dr >= MIN_DETECT_RATE and fr <= MAX_FA_RATE
                if best is None or (dr - fr) > (best[0] - best[1]):
                    best = (dr, fr, n_min, conc, cv_max, d, fa)
                print(f"{n_min:>7} {conc:>7.2f} {cv_max:>6.1f} | "
                      f"{d:>5}/{len(pos):<3} {dr:>5.1%} {fa:>7}/{len(neg):<3} "
                      f"{fr:>5.1%} | {'DAT' if dat else '':>9}")

    df_out = pd.DataFrame(rows_out)
    df_out.to_csv(args.out, index=False, encoding="utf-8-sig")

    print("\n" + "=" * 78)
    print("KET LUAN")
    print("=" * 78)
    dr, fr, n_min, conc, cv_max, d, fa = best
    print(f"Diem tot nhat tren luoi: {d}/{len(pos)} ({dr:.1%}) phat hien voi "
          f"{fa}/{len(neg)} ({fr:.1%}) bao dong sai")
    print(f"  tai n >= {n_min}, tap trung >= {conc:.2f}, cv <= {cv_max}")
    if dr >= MIN_DETECT_RATE and fr <= MAX_FA_RATE:
        print("\nDAT tieu chi. Ba con so trong ban tom tat DU de tach hai lop tren du")
        print("lieu thuc te, va buoc phat hien nen giao cho bo loc tinh toan xac dinh.")
    else:
        print("\nKHONG DAT tieu chi. Nghia la ba con so trong ban tom tat KHONG du de")
        print("tach hai lop khi C2 va luu luong thuong nam trong CUNG mot cua so.")
        print("Nut that nam o CACH BIEU DIEN DU LIEU, khong o mo hinh hay prompt:")
        print("ban tom tat thong ke 10 phut lam mat chinh thong tin can de phat hien.")
        print("Day la ket qua AM nhung vung chac, vi no khong phu thuoc mo hinh nao.")
    print(f"\nDoi chieu voi Buoc 14 (do rieng tren file C2 da bi loc):")
    print(f"  tren file da tach  : 11/12 phat hien,  7,0% bao dong sai")
    print(f"  tren du lieu hop nhat: {d}/{len(pos)} ({dr:.1%}),  {fr:.1%}")
    print(f"  Chenh lech la do muc tap trung = 1,00 boi cach loc file.")

    print(f"\n[+] Da ghi bo danh gia dong nhat: {args.out}")
    print(f"    {len(df_out)} dong, {len(pos)} duong / {len(neg)} am, "
          f"van ban cung dinh dang cho CA HAI lop")
    print("[i] Buoc tiep: do lai pipeline tren bo nay -")
    print("    python 58_fair_baseline_comparison.py --gt " + args.out +
          " --triage both --repeats 2 --out knowledge_base/step26_v3.json "
          "> step26_v3.txt")
    print("    Lan nay Precision va Recall moi co nghia, vi hai lop cung nguon log.")


if __name__ == "__main__":
    main()
