# -*- coding: utf-8 -*-
"""
47_test_triage_variants.py
--------------------------------------------------------------------
GD5 - Buoc 12: THU HAI BIEN THE PROMPT TRIAGE, do dong thoi ca hai phia.

Van de (do o Buoc 11): prompt Triage khong co tieu chi nao ve luu luong mang,
nen he thong bo sot 0/12 phien C2 that, trong khi van bao dong o 2/100 cua so
luu luong thong thuong (hai cua so do la luu luong Splunk hop le).

Hai bien the:
  A  Them cac tieu chi beaconing CHUNG, lay tu doctrine phat hien C2 pho thong.
     KHONG nhac gi toi truong ung dung.
  B  A cong them dieu kien ve ung dung da duoc nhan dien.

VI SAO TACH RIENG B: dieu kien ve ung dung duoc nghi ra SAU KHI da nhin thay hai
cua so Splunk bi bao nham o Buoc 11. Neu B thang, do la gia thuyet rut ra tu chinh
tap nay va PHAI kiem chung tren du lieu khac, khong duoc trinh bay nhu mot ket qua
da chung minh. Tach rieng A de biet phan nao cua cai thien den tu kien thuc chung.

TIEU CHI NGHIEM THU (dat ra TRUOC khi do, cung la hai nguong trong file Excel):
  Mot bien the DAT khi phat hien >= 9/12 phien C2 VA ty le bao dong o nhom chua
  kiem chung <= 10%. Khong dat ca hai thi bao cao dung nhu vay.

Script dung LAI DUNG 112 cua so cua Buoc 11 (doc tu step11_false_alarm.json), nen
so sanh truc tiep duoc voi phep do co so. Khong sua file nao; prompt duoc doi trong
bo nho.

Cach chay (trong C:\\Du an\\project, Ollama dang chay):
    python 47_test_triage_variants.py > step12_triage.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import importlib.util
import json
import logging
import sys
import time

import chromadb
import ollama
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

BASE_JSON = "knowledge_base/step11_false_alarm.json"
MIN_DETECT, MAX_FALSE_ALARM = 9, 0.10

EXTRA_A = """LUU Y VE LOG LUU LUONG MANG (chi ap dung khi doan log la BAN TOM TAT LUU
LUONG, khong phai log tien trinh). Voi loai log nay, hay danh gia theo cac tieu chi
thuong dung khi tim kenh dieu khien tu dong (C2 beaconing):
- Nhieu ket noi ra ngoai lap lai toi CUNG MOT dia chi dich trong mot cua so thoi gian
  ngan, thay vi trai deu tren nhieu dia chi khac nhau.
- Khoang cach thoi gian giua cac ket noi DEU DAN bat thuong, tuc do lech chuan nho so
  voi gia tri trung vi. Nhip may moc nhu vay khac voi nhip do nguoi dung tao ra, von
  thua va khong deu.
- Luong du lieu moi ket noi nho va dong deu, khong giong viec tai noi dung that.
Nguoc lai, cac dau hieu sau nghieng ve hoat dong binh thuong: nhieu dia chi dich khac
nhau; luu luong thua va khong deu; hoac luong du lieu bien thien lon giua cac ket noi.
LUU Y QUAN TRONG: nhip deu dan toi mot dich duy nhat TU NO chua du de ket luan tan
cong, vi nhieu phan mem hop le cung gui du lieu theo nhip co dinh. Hay can nhac tong
the cac dau hieu tren truoc khi quyet dinh."""

EXTRA_B = EXTRA_A + """
THEM MOT TIEU CHI NUA: hay xem truong ung dung (application) trong ban tom tat. Neu no
cho thay day la mot DICH VU CU THE DA DUOC NHAN DIEN - vi du dich vu cap nhat phan mem,
dong bo du lieu, hay gui telemetry cua mot san pham co ten - thi kha nang cao day la
hoat dong hop le, du nhip co deu dan. Nguoc lai, neu ung dung chi duoc nhan dien chung
chung (vi du "ssl", "unknown-tcp", "web-browsing") ma lai co nhip beacon deu dan toi
mot dich duy nhat, thi dang ngo hon."""

VARIANTS = {"current": None, "A": EXTRA_A, "B": EXTRA_B}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def is_err(p):
    return str(p).lower().startswith("error")


def is_alarm(p):
    return not is_err(p) and str(p).strip().lower() not in ("none", "uncertain", "")


def report(runs, out_path):
    print("\n" + "=" * 70)
    print("KET QUA")
    print("=" * 70)
    print(f"{'Bien the':>9} | {'Phat hien C2':>13} {'Triage qua':>11} | "
          f"{'Bao dong gia':>13} {'Ty le':>7} {'Triage qua':>11} | {'Ket luan':>12}")
    print(f"{'(co so)':>9} | {0:>10}/12 {0:>11} | {2:>10}/100 {2 / 100:>7.1%} {2:>11} | "
          f"{'KHONG DAT':>12}")
    for r in runs:
        a = [x for x in r["rows"] if x["nhom"] == "tan_cong_da_biet"]
        u = [x for x in r["rows"] if x["nhom"] == "chua_kiem_chung"]
        a_ok = [x for x in a if not is_err(x["pred"])]
        u_ok = [x for x in u if not is_err(x["pred"])]
        det = sum(1 for x in a_ok if is_alarm(x["pred"]))
        fa = sum(1 for x in u_ok if is_alarm(x["pred"]))
        rate = fa / len(u_ok) if u_ok else 0
        verdict = "DAT" if (det >= MIN_DETECT and rate <= MAX_FALSE_ALARM) else "KHONG DAT"
        name = f"{r['variant']}" + (f" [{r['model']}]" if r.get("model") else "")
        print(f"{name:>9} | {det:>10}/{len(a_ok):<2} "
              f"{sum(1 for x in a_ok if x['triage_passed']):>11} | "
              f"{fa:>10}/{len(u_ok):<3} {rate:>7.1%} "
              f"{sum(1 for x in u_ok if x['triage_passed']):>11} | {verdict:>12}")
        r["_det"], r["_fa"], r["_rate"], r["_verdict"] = det, fa, rate, verdict

    for r in runs:
        print("\n" + "-" * 70)
        print(f"BIEN THE {r['variant']}: chi tiet")
        print("-" * 70)
        u = [x for x in r["rows"] if x["nhom"] == "chua_kiem_chung" and is_alarm(x["pred"])]
        print(f"Cac cua so chua kiem chung bi bao dong ({len(u)}):")
        for x in u[:10]:
            print(f"  [{x['pred']}] {x['id']} ({x['n_events']} su kien)")
            print(f"      ly do Triage: {x['triage_reason'][:200]}")
        if len(u) > 10:
            print(f"  ... va {len(u) - 10} cua so nua (xem file JSON)")

        a = [x for x in r["rows"] if x["nhom"] == "tan_cong_da_biet"]
        miss = [x for x in a if not is_alarm(x["pred"])]
        print(f"\nPhien C2 VAN bi bo sot ({len(miss)}/{len(a)}):")
        for x in miss[:5]:
            print(f"  [{x['pred']}] {x['id']}  triage_passed={x['triage_passed']}")
            print(f"      ly do Triage: {x['triage_reason'][:200]}")
        print(f"\nTechnique chon tren phien C2: "
              f"{dict(collections.Counter(x['pred'] for x in a))}")

    print("\n" + "=" * 70)
    print("KET LUAN THEO TIEU CHI DAT RA TRUOC")
    print("=" * 70)
    best = [r for r in runs if r["_verdict"] == "DAT"]
    if not best:
        print("KHONG bien the nao dat ca hai nguong. Khong ap dung thay doi nao.")
    else:
        for r in best:
            print(f"Bien the {r['variant']} DAT: phat hien {r['_det']}/12, "
                  f"bao dong gia {r['_rate']:.1%}.")
        if any(r["variant"] == "B" for r in best) and not any(r["variant"] == "A" for r in best):
            print("\n[!] CHI co B dat. Dieu kien ve ung dung trong B duoc nghi ra SAU KHI nhin")
            print("    du lieu Buoc 11, nen day la GIA THUYET, khong phai ket qua da chung minh.")
            print("    Phai kiem chung tren tap du lieu khac truoc khi dua vao bao cao nhu mot")
            print("    dong gop cua de tai.")

    print(f"\n[+] Da luu chi tiet: {out_path}")
    print("[i] Hay gui toan bo output vao chat.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=["A", "B"], choices=list(VARIANTS))
    ap.add_argument("--limit-unverified", type=int, default=None,
                    help="giam so cua so chua kiem chung de chay nhanh hon (mac dinh: dung het 100)")
    ap.add_argument("--out", default="knowledge_base/step12_triage_results.json")
    ap.add_argument("--report-only", action="store_true",
                    help="chi doc lai file ket qua da co va in bao cao, KHONG goi LLM")
    ap.add_argument("--timeout", type=int, default=None,
                    help="tang gioi han thoi gian moi lan goi LLM (giay). Mac dinh file 13 "
                         "dat cung 90 giay, qua ngan cho mo hinh 14b.")
    ap.add_argument("--only-attack", action="store_true",
                    help="chi chay 12 phien tan cong (nhanh, de lay con so phat hien sach)")
    ap.add_argument("--model", default=None,
                    help="doi mo hinh LLM cho ca Triage lan buoc chon Technique "
                         "(vd qwen2.5:14b). Mac dinh: dung LLM_MODEL trong file 13.")
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)

    # BAT BUOC tren Windows: ly do Triage la tieng Viet co dau, bang ma mac dinh
    # cua console (cp1252) khong bieu dien duoc -> loi UnicodeEncodeError khi ghi file.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if args.report_only:
        with open(args.out, encoding="utf-8") as f:
            saved = json.load(f)
        print(f"[i] Doc lai ket qua da luu tu {args.out}, khong goi LLM.")
        report(saved["runs"], args.out)
        return

    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = gp.hr
    if args.model:
        print(f"[i] Doi mo hinh: {gp.LLM_MODEL} -> {args.model}")
        gp.LLM_MODEL = args.model
    if args.timeout:
        print(f"[i] Tang gioi han thoi gian moi lan goi LLM: 90 -> {args.timeout} giay")
        _Orig = ollama.Client

        class _LongClient(_Orig):
            def __init__(self, *a, **k):
                k["timeout"] = args.timeout
                super().__init__(*a, **k)

        ollama.Client = _LongClient

    with open(BASE_JSON, encoding="utf-8") as f:
        base = json.load(f)
    items0 = base["items"]
    unver = [it for it in items0 if it["nhom"] == "chua_kiem_chung"]
    atk = [it for it in items0 if it["nhom"] == "tan_cong_da_biet"]
    if args.only_attack:
        unver = []
    elif args.limit_unverified:
        unver = unver[:args.limit_unverified]
    items0 = unver + atk

    print("=" * 70)
    print("CAU HINH")
    print("=" * 70)
    print(f"LLM={gp.LLM_MODEL}  num_ctx={gp.LLM_NUM_CTX}  RERANK_POOL_SIZE={gp.RERANK_POOL_SIZE}")
    print(f"Dung lai {len(unver)} cua so chua kiem chung + {len(atk)} phien tan cong "
          f"tu {BASE_JSON} (seed={base.get('seed')})")
    print(f"Bien the se chay: {args.variants}")
    print(f"Tieu chi dat ra TRUOC khi do: phat hien >= {MIN_DETECT}/{len(atk)} "
          f"VA ty le bao dong <= {MAX_FALSE_ALARM:.0%}")
    print(f"Uoc tinh: moi bien the khoang 10-35 phut.\n")

    emb = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    idx = {k: hr.CollectionIndex(client.get_collection(v, embedding_function=emb))
           for k, v in {"tac": "mitre_tactics", "tec": "mitre_techniques",
                        "ioc": "iocs", "nist": "nist_guidance"}.items()}

    original_triage = gp.run_triage_check
    runs = []

    for vname in args.variants:
        extra = VARIANTS[vname]
        reasons = {}

        def triage(log_text, *a, **k):
            prompt = gp.build_triage_prompt(log_text)
            if extra:
                m = "Chi duoc dung tieng Viet"
                i = prompt.find(m)
                prompt = (prompt[:i] + extra + "\n\n" + prompt[i:]) if i > 0 \
                    else prompt + "\n\n" + extra
            c = ollama.Client(host=gp.OLLAMA_URL, timeout=90)
            resp = c.chat(model=gp.LLM_MODEL,
                          messages=[{"role": "user", "content": prompt}],
                          format="json",
                          options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
            res = gp.parse_llm_json(resp["message"]["content"])
            reasons[log_text] = str(res.get("reasoning", ""))[:300]
            return bool(res.get("is_suspicious", True))

        gp.run_triage_check = triage if extra is not None else original_triage

        rows, t0 = [], time.time()
        print(f"[*] Bien the {vname} tren {len(items0)} cua so ", end="", flush=True)
        for it in items0:
            rec = {"id": it["id"], "nhom": it["nhom"], "n_events": it["n_events"]}
            try:
                res = gp.analyze_log(it["text"], idx["tac"], idx["tec"], idx["ioc"], idx["nist"])
                rec["pred"] = str(res.get("technique_id", "error")).strip()
                rec["triage_passed"] = len(res.get("_retrieved_techniques", []) or []) > 0
            except Exception as e:
                rec["pred"], rec["triage_passed"] = f"error: {e}", None
            rec["triage_reason"] = reasons.get(it["text"], "")
            rows.append(rec)
            print(".", end="", flush=True)
        print(f" xong {(time.time() - t0) / 60:.1f} phut")

        runs.append({"variant": vname, "model": gp.LLM_MODEL, "prompt_extra": extra,
                     "rows": rows})
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"base_json": BASE_JSON, "model": gp.LLM_MODEL, "runs": runs},
                      f, ensure_ascii=False, indent=2)

    gp.run_triage_check = original_triage
    report(runs, args.out)


if __name__ == "__main__":
    main()
