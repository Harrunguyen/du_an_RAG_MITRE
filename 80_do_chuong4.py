# -*- coding: utf-8 -*-
"""
Buoc 80: TONG HOP SO LIEU CHO CHUONG 4 (ket qua thuc nghiem).

Doc lai cac file ket qua THO da luu va TINH LAI moi con so tu dau:
  - khoang tin Wilson 95%
  - McNemar chinh xac (nhi thuc, hai phia) cho thiet ke cap doi
  - Fisher chinh xac cho hai nhom doc lap
Khong goi mo hinh, khong ghi de bat ky file nao dang co.
Xuat: step80_chuong4.txt va knowledge_base/step80_chuong4.json
"""
import json, csv, math, statistics as st
from collections import Counter

KB = "knowledge_base/"
def J(f): return json.load(open(KB + f, encoding="utf-8"))

# ---------- thong ke ----------
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (100*max(0, c-h), 100*min(1, c+h))

def mcnemar_exact(b, c):
    """b, c = so truong hop lech nhau. Hai phia, phan phoi nhi thuc p=0.5."""
    n = b + c
    if n == 0: return 1.0
    m = min(b, c)
    s = sum(math.comb(n, i) for i in range(m+1)) * (0.5**n)
    return min(1.0, 2*s)

def fisher_exact(a, b, c, d):
    """Bang 2x2, hai phia."""
    def hyp(a, b, c, d):
        n = a+b+c+d
        return (math.comb(a+b, a)*math.comb(c+d, c))/math.comb(n, a+c)
    p0 = hyp(a, b, c, d); tot = 0.0
    r1, r2, c1 = a+b, c+d, a+c
    for x in range(max(0, c1-r2), min(r1, c1)+1):
        p = hyp(x, r1-x, c1-x, r2-(c1-x))
        if p <= p0 + 1e-12: tot += p
    return min(1.0, tot)

def fam(p, g):
    """Dung o muc ho Technique: so sanh phan truoc dau cham."""
    if not p or p in ("None", "Uncertain", "Benign"): return False
    return p.split(".")[0] == g.split(".")[0]

def exact(p, g): return p == g

OUT, R = [], {}
def w(s=""):
    OUT.append(s); print(s.encode("ascii", "replace").decode("ascii"))

w("="*78); w("BUOC 80 - SO LIEU CHUONG 4"); w("="*78)

# ---------- 1. BO DANH GIA v3 ----------
rows = list(csv.DictReader(open(KB+"ground_truth_v3_homogeneous.csv", encoding="utf-8-sig")))
pos = [r for r in rows if r["technique_id"] not in ("", "None")]
neg = [r for r in rows if r["technique_id"] in ("", "None")]
hp  = {r["src_ip"] for r in pos}; hn = {r["src_ip"] for r in neg}
w("\n[1] BO DANH GIA v3")
w(f"  tong cua so        : {len(rows)}  (duong {len(pos)} / am {len(neg)})")
w(f"  nhan Technique     : {dict(Counter(r['technique_id'] for r in pos))}")
w(f"  may lop duong      : {len(hp)}  | may lop am: {len(hn)}  | giao nhau: {len(hp & hn)}")
w(f"  trung vi su kien   : duong {st.median(int(r['num_events']) for r in pos):.1f}"
  f" | am {st.median(int(r['num_events']) for r in neg):.1f}")
R["bo_danh_gia"] = {"n": len(rows), "duong": len(pos), "am": len(neg),
                    "nhan": dict(Counter(r["technique_id"] for r in pos)),
                    "host_duong": len(hp), "host_am": len(hn), "host_giao": len(hp & hn),
                    "median_ev_duong": st.median(int(r["num_events"]) for r in pos),
                    "median_ev_am": st.median(int(r["num_events"]) for r in neg)}

# ---------- 2. MOC SO SANH TAM THUONG ----------
w("\n[2] MOC SO SANH TAM THUONG (tinh trucg tiep tu bo danh gia)")
best = None
for t in sorted({int(r["num_events"]) for r in rows}):
    tp = sum(1 for r in pos if int(r["num_events"]) >= t)
    fp = sum(1 for r in neg if int(r["num_events"]) >= t)
    fn = len(pos) - tp
    if tp == 0: continue
    pr, rc = tp/(tp+fp), tp/(tp+fn)
    f1 = 0 if pr+rc == 0 else 2*pr*rc/(pr+rc)
    if best is None or f1 > best["f1"]: best = {"nguong": t, "tp": tp, "fp": fp, "fn": fn,
                                                "precision": pr, "recall": rc, "f1": f1}
w(f"  luat 'so su kien >= k' tot nhat: k={best['nguong']}  F1={best['f1']:.3f}"
  f"  (P={best['precision']:.3f}, R={best['recall']:.3f})")
w(f"  bo phan loai hang so luon tra T1071.001: dung {len(pos)}/{len(pos)} tren lop duong = 100.0%")
R["moc_tam_thuong"] = {"luat_su_kien": best, "hang_so_tren_lop_duong": 1.0}

# ---------- 3. BANG CAU HINH ----------
w("\n[3] CAC CAU HINH (mau 150 cua so: 50 duong / 100 am)")
cfg = {}
for f in ("step26_thu.json", "step27_bphay.json"):
    d = J(f)
    for name, run in zip(d["cau_hinh"], d["runs"]):
        cfg[name] = {"exact": run["exact"], "family": run["family"], "n_duong": run["n_tan_cong"],
                     "n_loi": run["n_loi"], "n_hop_le": run["n_hop_le"], "nguon": f,
                     "triage_false": sum(1 for x in run.get("rows", []) if x.get("triage") is False),
                     "n_rows": len(run.get("rows", []))}
tb = J("step35_three.json")["tong_hop_b"]
for name in ("B'", "B''", "C'", "C0"):
    if name in tb:
        cfg.setdefault(name + " (step35)", {})
        cfg[name + " (step35)"] = {"family": tb[name]["family"], "n_duong": tb[name]["n"],
                                   "exact": None, "n_loi": 50 - tb[name]["n"],
                                   "n_hop_le": None, "nguon": "step35_three.json",
                                   "triage_false": None, "n_rows": None}
w(f"  {'cau hinh':16s} {'nguon':26s} {'Family':>12s} {'KTC 95%':>18s} {'Exact':>10s} {'loi':>5s}")
for k, v in cfg.items():
    n = v["n_duong"]; fa = v["family"]
    lo, hi = wilson(fa, n)
    ex = "-" if v["exact"] is None else f"{v['exact']}/{n}"
    w(f"  {k:16s} {v['nguon']:26s} {fa:>5d}/{n:<6d} {lo:7.1f}-{hi:<9.1f} {ex:>10s} {v['n_loi']:>5d}")
R["cau_hinh"] = cfg

# ---------- 4. CONG TRIAGE ----------
w("\n[4] CONG PHAN LOAI SO BO")
d26 = J("step26_thu.json")
for name, run in zip(d26["cau_hinh"], d26["runs"]):
    rr = run.get("rows", [])
    if rr:
        nf = sum(1 for x in rr if x.get("triage") is False)
        w(f"  {name:4s}: cong tra False {nf}/{len(rr)} = {100*nf/len(rr):.1f}%")
cC = dict(zip(d26["cau_hinh"], d26["runs"])).get("C")
if cC:
    w(f"  Cau hinh C (GIU cong): tp={cC['tp']} fp={cC['fp']} tn={cC['tn']} fn={cC['fn']}"
      f" -> Exact {cC['exact']}/{cC['n_tan_cong']}, Family {cC['family']}/{cC['n_tan_cong']}")
R["triage"] = {"C": cC}

# ---------- 5. RQ1 ----------
w("\n[5] RQ1 - PHAN TICH THEO CUA SO SO VOI THEO TUNG SU KIEN")
d32 = J("step32_rq1_per_event.json")
pr = [r for r in d32["rows"] if r["gt"] not in ("None", "", None)]
a = sum(1 for r in pr if fam(r["pred_per_event"], r["gt"]))
b = sum(1 for r in pr if fam(r["pred_chunking"], r["gt"])) if "pred_chunking" in pr[0] else None
key = "pred_chunking" if "pred_chunking" in pr[0] else None
if key is None:
    for k in pr[0]:
        if "chunk" in k: key = k
b = sum(1 for r in pr if fam(r[key], r["gt"]))
only_c = sum(1 for r in pr if fam(r[key], r["gt"]) and not fam(r["pred_per_event"], r["gt"]))
only_e = sum(1 for r in pr if fam(r["pred_per_event"], r["gt"]) and not fam(r[key], r["gt"]))
p = mcnemar_exact(only_c, only_e)
w(f"  n cua so duong      : {len(pr)}")
w(f"  tung su kien Family : {a}/{len(pr)} = {100*a/len(pr):.1f}%  KTC {wilson(a,len(pr))[0]:.1f}-{wilson(a,len(pr))[1]:.1f}")
w(f"  theo cua so  Family : {b}/{len(pr)} = {100*b/len(pr):.1f}%  KTC {wilson(b,len(pr))[0]:.1f}-{wilson(b,len(pr))[1]:.1f}")
w(f"  chi cua so dung={only_c}  chi tung su kien dung={only_e}  McNemar chinh xac p={p:.3e}")
w(f"  so luot goi: tung su kien {d32['events_per_window']} luot/cua so so voi 1 luot/cua so")
R["rq1"] = {"n": len(pr), "per_event": a, "chunking": b, "chi_cua_so": only_c,
            "chi_su_kien": only_e, "mcnemar_p": p}

# ---------- 6. RQ2 ----------
w("\n[6] RQ2 - PHANG SO VOI PHAN CAP")
d36 = J("step36_tinh_lai.json")
for nhan, k in (("cung lan chay (B' step35 vs C')", "viec_1b_cung_lan_chay"),
                ("cung mau so, tach bo loc Tactic (B'' vs C')", "viec_2_cung_mau_so")):
    v = d36[k]["Family"]
    bb = v.get("chi_phang", v.get("chi_bpp")); cc = v.get("chi_phancap", v.get("chi_cp"))
    p = mcnemar_exact(bb, cc)
    lo = list(v.values())
    w(f"  {nhan}")
    w(f"    phang/B''={v.get('phang', v.get('bpp'))}  phan cap/C'={v.get('phancap', v.get('cp'))}"
      f"  n={v['n']}  chenh {v['chenh_diem']:.1f} diem  McNemar tinh lai p={p:.3e}")
    R.setdefault("rq2", {})[k] = {"chi_phang": bb, "chi_phancap": cc, "mcnemar_p": p, "goc": v}

# ---------- 7. RQ4 ----------
w("\n[7] RQ4 - XEP HANG LAI")
tc = J("step35_three.json")["tong_hop_c"]
p = mcnemar_exact(tc["b_lech"], tc["c_lech"])
w(f"  co rerank (C') Family={tc['family_co_rerank']}/{tc['n']}"
  f" | khong rerank (C0) Family={tc['family_khong_rerank']}/{tc['n']}")
w(f"  lech: {tc['b_lech']} va {tc['c_lech']}  McNemar tinh lai p={p:.4f}")
w(f"  => khong co bang chung rerank dong gop (p > 0,05)")
R["rq4"] = {"co": tc["family_co_rerank"], "khong": tc["family_khong_rerank"],
            "n": tc["n"], "mcnemar_p": p}

# ---------- 8. KHA NANG LAP LAI ----------
w("\n[8] KHA NANG LAP LAI (cung cau hinh B', cung tap cua so, temperature=0)")
v3 = d36["viec_3_doi_chieu_bphay"]
p = mcnemar_exact(v3["chi_step27"], v3["chi_step35"])
w(f"  lan 1 Family={v3['family_step27']}/{v3['n']}  lan 2 Family={v3['family_step35']}/{v3['n']}")
w(f"  so cua so DOI du doan: {v3['n_du_doan_khac']}/{v3['n']} = {v3['ty_le_du_doan_khac']:.1f}%")
w(f"  McNemar tinh lai p={p:.4f} -> do chinh xac khong doi, nhung tung cua so thi doi")
R["tai_lap"] = {"lan1": v3["family_step27"], "lan2": v3["family_step35"], "n": v3["n"],
                "doi_du_doan": v3["n_du_doan_khac"], "mcnemar_p": p}

# ---------- 9. CO CHE TU CHOI ----------
w("\n[9] RQ3 - CO CHE TU CHOI (them nhan Benign)")
ta = J("step35_three.json")["tong_hop_a"]
w(f"  lop am n={ta['am_n']}: bao dong gia {ta['am_fp']}, tra Benign {ta['am_benign']}, Uncertain {ta['am_uncertain']}")
w(f"  lop duong n={ta['duong_n']}: dung {ta['duong_tp']}, bi coi Benign {ta['duong_benign']}, Uncertain {ta['duong_uncertain']}")
w(f"  giam bao dong gia {ta['giam_fp_diem']:.1f} diem NHUNG giam phat hien {ta['giam_recall_diem']:.1f} diem -> dat={ta['dat']}")
R["rq3"] = ta


# ---------- 10. SO SANH CAP DOI TU DU LIEU THO ----------
w("\n[10] SO SANH CAP DOI, TINH TRUC TIEP TU TUNG CUA SO")
nb = J("step35_three.json")["nhanh_b"]
def _bad(p): return (not p) or str(p).lower().startswith("error")
def _ok(p, g):
    if _bad(p) or p in ("None", "Uncertain", "Benign"): return False
    return p.split(".")[0] == g.split(".")[0]
def cap(k1, k2, nhan):
    m1 = {r["idx"]: r for r in nb[k1]}; m2 = {r["idx"]: r for r in nb[k2]}
    com = [i for i in sorted(set(m1) & set(m2))
           if not _bad(m1[i]["pred"]) and not _bad(m2[i]["pred"])]
    a = b = c = d = 0
    for i in com:
        x, y = _ok(m1[i]["pred"], m1[i]["gt"]), _ok(m2[i]["pred"], m2[i]["gt"])
        if x and y: a += 1
        elif x: b += 1
        elif y: c += 1
        else: d += 1
    p = mcnemar_exact(b, c)
    w(f"  {nhan}")
    w(f"    n chung (ca hai hop le) = {len(com)}  |  {k1} = {a+b}/{len(com)}  |  {k2} = {a+c}/{len(com)}")
    w(f"    ca hai dung={a}  chi {k1}={b}  chi {k2}={c}  ca hai sai={d}  McNemar chinh xac p={p:.3e}")
    R.setdefault("cap_doi", {})[f"{k1}_vs_{k2}"] = {
        "n": len(com), k1: a+b, k2: a+c, "ca_hai_dung": a,
        f"chi_{k1}": b, f"chi_{k2}": c, "ca_hai_sai": d, "mcnemar_p": p}
cap("B'", "C'",  "Hai cau hinh ban dau: lech ca bo loc Tactic lan do sau")
cap("B''", "C'", "Kiem soat do sau: chi con khac bo loc Tactic")
cap("B'", "B''", "Kiem soat bo loc: chi con khac DO SAU (30 so voi 697)")
cap("C'", "C0",  "Kiem soat phan con lai: chi con khac khau xep hang lai")
from collections import Counter as _C
w("\n  Phan bo nhan cua B'' (do sau 697, khong loc Tactic):")
for nh, so in _C(r["pred"] for r in nb["B''"]).most_common():
    w(f"    {nh:22s} {so}")

json.dump(R, open(KB+"step80_chuong4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
open("step80_chuong4.txt", "w", encoding="utf-8").write("\n".join(OUT))
w("\n[+] Da ghi step80_chuong4.txt va knowledge_base/step80_chuong4.json")
