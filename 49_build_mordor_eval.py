# -*- coding: utf-8 -*-
"""
49_build_mordor_eval.py   (KHONG goi LLM - chay trong vai giay)
--------------------------------------------------------------------
GD5 - Buoc 15: DUNG TAP KIEM CHUNG DOC LAP tu du lieu Mordor goc.

Vi sao can: ket qua manh nhat cua de tai - sap xep ung vien theo diem truy xuat
lam do chinh xac tuyet doi tang tu 0-1/12 len 11-12/12 (Buoc 9) - moi chi do tren
12 phien C2, deu cung MOT Technique (T1071.001), cung mot nguon du lieu, cung mot
IP dich. Chua biet no co dung voi ky thuat khac hay khong.

Mordor cho 3 ky thuat khac han: T1110 (Brute Force), T1190 (Exploit Public-Facing
Application), T1059 (Command and Scripting Interpreter). Day la tap GIU RIENG that
su: khong he duoc dung de chinh prompt hay chon nguong o bat ky buoc nao truoc do.

CACH DUNG VAN BAN (data-to-text, giong tinh than ban tom tat luu luong o Buoc 6):
chi ghi NHUNG GI DEM DUOC tu log - so su kien theo tung EventID quan trong, so tai
khoan lien quan, va noi dung dong lenh / script block thuc te. KHONG co cau nao
nhan dinh day la tan cong.

BA BAO VE DE PHEP DO TRUNG THUC:
  1. LOC RO RI NHAN: moi su kien co chuoi dang "T1nnn" hoac "T1nnn.nnn" trong noi
     dung deu bi loai. Bo purplesharp co 2 dong lenh ghi nguyen van
     "PurpleSharp.exe /t T1110.003,..." - de nguyen thi he thong doc duoc dap an.
     Bo loc nay ap dung DONG DEU cho ca 5 bo, khong rieng bo nao.
  2. KHONG TU DAT NHAN: technique_id lay nguyen tu metadata cua Mordor.
  3. GIOI HAN RO RANG: moi bo chi cho 1 phien, nen tap nay chi 5 phien. Day la
     kiem chung so bo, khong phai bang chung manh. Script in lai dieu nay o cuoi.

Dau ra: knowledge_base/ground_truth_mordor.csv - cung bo cot voi ground_truth_final.csv
nen cac script do luong co san dung duoc ngay.

Cach chay (trong C:\\Du an\\project):
    python 49_build_mordor_eval.py > step15_mordor_build.txt
--------------------------------------------------------------------
"""

import argparse
import collections
import json
import os
import re
import sys

import pandas as pd

OUT = "knowledge_base/ground_truth_mordor.csv"
RE_TID = re.compile(r"\bT1\d{3}(?:\.\d{3})?\b")

# (ten bo, file goc, technique_id theo metadata Mordor, tactic)
DATASETS = [
    ("purplesharp_ad_playbook_I", "purplesharp_ad_playbook_I_2020-10-22042947.json",
     "T1110", "Credential Access"),
    ("log4shell_cve2021_44228", "securityauditing_log4shell_cve2021_44228_java_serialized_object_2022-05-13045400.json",
     "T1190", "Initial Access"),
    ("cmd_sharpview_pcre_net", "cmd_sharpview_pcre_net_2020-10-2920232423.json",
     "T1059", "Execution"),
    ("psh_powershell_httplistener", "psh_powershell_httplistener_2020-11-0204130683.json",
     "T1059", "Execution"),
    ("empire_launcher_vbs", "empire_launcher_vbs_2020-09-04160940.json",
     "T1059", "Execution"),
    ("psh_python_webserver", "psh_python_webserver_2020-10-2900161507.json",
     "T1059", "Execution"),
]

# EventID co y nghia, kem mo ta trung tinh (khong ham y tan cong)
EVENT_LABELS = {
    4625: "failed logon",
    4776: "NTLM credential validation",
    4768: "Kerberos ticket request",
    4771: "Kerberos pre-authentication failed",
    4648: "logon with explicit credentials",
    4688: "process creation (Security)",
    1: "process creation (Sysmon)",
    4104: "PowerShell script block logging",
    4103: "PowerShell module logging",
    800: "PowerShell pipeline execution",
    5156: "network connection allowed by firewall",
    4663: "object access attempt",
}
MAX_CMD_CHARS = 180
MAX_CMD_SHOWN = 6


def text_of(ev):
    for k in ("CommandLine", "ScriptBlockText", "ParentCommandLine"):
        v = ev.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def eid_of(ev):
    try:
        return int(ev.get("EventID"))
    except (TypeError, ValueError):
        return None


def build(name, path, dropped_counter):
    events, hosts, users, times = [], set(), set(), []
    n_total = 0
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        n_total += 1

        body = text_of(ev)
        # BAO VE 1: loai su kien co chua ma Technique trong noi dung
        if body and RE_TID.search(body):
            dropped_counter[name] += 1
            continue

        eid = eid_of(ev)
        if eid in EVENT_LABELS or body:
            events.append((eid, body, ev))
            h = ev.get("Hostname") or ev.get("Computer")
            if h:
                hosts.add(str(h))
            u = ev.get("SubjectUserName") or ev.get("TargetUserName") or ev.get("User")
            if isinstance(u, str) and u.strip() and u.strip() != "-":
                users.add(u.strip())
            t = ev.get("EventTime") or ev.get("@timestamp") or ev.get("TimeCreated")
            if t:
                times.append(str(t)[:19].replace("T", " "))

    if not events:
        return None, n_total, 0

    eids = collections.Counter(e for e, _, _ in events if e in EVENT_LABELS)
    cmds = collections.Counter(b for _, b, _ in events if b)

    parts = [f"Windows host log summary: {n_total} log events collected"]
    if hosts:
        parts.append(f"from {len(hosts)} host(s): {', '.join(sorted(hosts)[:3])}")
    if times:
        parts.append(f"between {min(times)} and {max(times)}")
    head = " ".join(parts) + "."

    if eids:
        ev_part = "Event types observed: " + "; ".join(
            f"{EVENT_LABELS[e]} (EventID {e}) x{c}" for e, c in eids.most_common()) + "."
    else:
        ev_part = "Event types observed: none of the audited types."

    if cmds:
        cmd_part = "Command lines and script content observed: " + " | ".join(
            f'"{c[:MAX_CMD_CHARS]}" (x{k})' for c, k in cmds.most_common(MAX_CMD_SHOWN)) + "."
    else:
        cmd_part = "Command lines and script content observed: none recorded."

    acc_part = (f"Accounts referenced: {', '.join(sorted(users)[:5])}."
                if users else "Accounts referenced: none recorded.")

    return " ".join([head, ev_part, cmd_part, acc_part]), n_total, len(events)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    dropped = collections.Counter()
    rows, skipped = [], []
    for name, path, tid, tactic in DATASETS:
        if not os.path.exists(path):
            print(f"[!] Thieu file {path} - bo qua bo {name}")
            skipped.append((name, "thieu file goc"))
            continue
        text, n_total, n_kept = build(name, path, dropped)
        if text is None:
            print(f"[!] Bo {name}: {n_total} su kien nhung KHONG co su kien nao mang "
                  f"bang chung - bo qua")
            skipped.append((name, "khong co su kien mang bang chung"))
            continue
        rows.append({
            "session_id": f"mordor_{name}", "scenario": "mordor_validation",
            "double_label_check": False, "annotator": "mordor_dataset_metadata",
            "start_time": "", "end_time": "", "num_events": n_total,
            "src_ip": "", "dst_ip": "", "tactic": tactic, "technique_id": tid,
            "severity": "High", "confidence": "Medium",
            "notes": (f"Nhan lay nguyen tu metadata cua bo du lieu Mordor '{name}'. "
                      f"Van ban dung tu {n_kept} su kien mang bang chung tren tong "
                      f"{n_total}. Da loai {dropped[name]} su kien co chua ma Technique "
                      f"trong noi dung de tranh ro ri nhan."),
            "log_excerpt": text,
        })
        print(f"[+] {name:30s} T={tid}  {n_total:>6} su kien, giu {n_kept:>4}, "
              f"loai do ro ri {dropped[name]}, van ban {len(text)} ky tu")

    if not rows:
        print("[!] Khong dung duoc phien nao. Dung, chua ghi gi.")
        sys.exit(1)

    pd.DataFrame(rows).to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"\n[+] Da ghi {args.out} ({len(rows)} phien)")

    print("\n" + "=" * 74)
    print("VAN BAN CUA TUNG PHIEN (de ban doc va kiem tra truoc khi do)")
    print("=" * 74)
    for r in rows:
        print(f"\n--- {r['session_id']}  (nhan: {r['technique_id']}) ---")
        print(r["log_excerpt"])

    print("\n" + "=" * 74)
    print("KIEM TRA LAI BAO VE CHONG RO RI NHAN")
    print("=" * 74)
    bad = [r["session_id"] for r in rows if RE_TID.search(r["log_excerpt"])]
    print(f"Tong so su kien bi loai vi chua ma Technique: {sum(dropped.values())} "
          f"{dict(dropped) if dropped else ''}")
    print(f"Van ban cuoi cung con chua ma Technique: {bad if bad else 'KHONG - dat'}")

    print("\n" + "=" * 74)
    print("GIOI HAN CUA TAP NAY - PHAI GHI VAO BAO CAO")
    print("=" * 74)
    n = 0
    n += 1
    print(f"{n}. Chi {len(rows)} phien, tren {len(set(r['technique_id'] for r in rows))} "
          f"ky thuat ({', '.join(sorted(set(r['technique_id'] for r in rows)))}). "
          f"Day la kiem chung so bo, khong phai bang chung manh.")
    if skipped:
        n += 1
        print(f"{n}. Bo qua {len(skipped)} bo: " +
              "; ".join(f"{s} ({ly})" for s, ly in skipped))
    n += 1
    print(f"{n}. Nhan T1059 la ky thuat CHA. He thong tra ve T1059.001 hay T1059.003 se bi")
    print("   tinh SAI o do chinh xac tuyet doi nhung DUNG o do chinh xac theo ho.")
    print("   Khi doc ket qua, do chinh xac theo ho moi la con so co y nghia o day.")
    n += 1
    print(f"{n}. Bo 'psh_python_webserver' mang nhan T1059 nhung dong lenh dac trung nhat la")
    print("   netsh advfirewall them rule firewall, von gan T1562.004 hon. Nhan duoc giu")
    print("   nguyen theo Mordor, khong tu sua. Nhom tac gia nen xem lai truoc khi cong bo.")

    # Canh bao rieng: phien khong co bang chung nao cua ky thuat duoc gan nhan
    weak = [r for r in rows if "none recorded" in r["log_excerpt"]
            and r["log_excerpt"].count("EventID") <= 1]
    if weak:
        n += 1
        print(f"{n}. CANH BAO - cac phien sau KHONG chua bang chung nao cua ky thuat duoc")
        print("   gan nhan, nen khong he thong nao tra loi dung duoc chung:")
        for r in weak:
            print(f"     - {r['session_id']} (nhan {r['technique_id']})")
        print("   Chung duoc GIU LAI trong tap vi loai bo nhung phien kho se la chon loc")
        print("   ket qua. Chung lam giam diem cua MOI cau hinh nhu nhau, nen khong lam")
        print("   lech phep SO SANH giua cac cau hinh. Khi bao cao, phai neu ro so phien")
        print("   thuc su tra loi duoc la bao nhieu.")

    print(f"\n[i] Buoc tiep theo: do khau chon Technique tren tap nay bang")
    print(f"    python 44_test_selection_variants.py --gt {args.out} \\")
    print(f"        --modes current sort --repeats 2 --pools 15 \\")
    print(f"        --out knowledge_base/step15_mordor_selection.json > step15_mordor_selection.txt")


if __name__ == "__main__":
    main()
