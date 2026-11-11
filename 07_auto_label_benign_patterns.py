"""
GD1 - Buoc cuoi: Tu dong gan nhan cho cac PATTERN DA XAC NHAN qua dieu tra
thu cong xuyen suot qua trinh lam viec (khong phai AI tu doan).

QUAN TRONG VE TINH KHOA HOC:
    Script nay CHI ap dung cac pattern da duoc CHINH BAN (nguoi dung) tu tay
    dieu tra va xac nhan qua nhieu vong kiem tra chi tiet trong Splunk
    (xem toan bo qua trinh hoi thoai). Day khac voi viec AI tu doan nhan -
    moi rule deu co bang chung cu the di kem, co the kiem tra lai duoc.
    Cac phien KHONG khop pattern nao se duoc DE TRONG, can ban tu xem xet.

Cach chay:
    pip install pandas
    python 07_auto_label_benign_patterns.py --input knowledge_base/ground_truth_to_label.csv
"""

import argparse
import re

import pandas as pd

# Cac pattern BENIGN da xac nhan qua dieu tra thu cong (kem bang chung cu the)
# Moi tuple: (ten pattern, regex tren log_excerpt, ghi chu bang chung)
BENIGN_PATTERNS = [
    (
        "splunk_forwarder",
        r"SplunkUniversalForwarder\\bin\\splunk-powershell\.exe",
        "Tien trinh noi bo cua Splunk Universal Forwarder (giam sat AD/health-check), "
        "tai khoan may (WRK-XXX$/VENUS$/MERCURY$) hoac SYSTEM. Xac nhan qua dieu tra "
        "chi tiet nhieu phien tuong tu - hoan toan hop le.",
    ),
    (
        "splunk_ta_health_check",
        r"nt6-health\.ps1",
        "Script health-check chinh thuc cua Splunk_TA_microsoft_ad, chay duoi tai khoan "
        "FROTHLY\\administrator do cau hinh dich vu Splunk Forwarder tren server. "
        "Da xac nhan qua doi chieu toan bo CommandLine - khong phai hoat dong tan cong.",
    ),
    (
        "symantec_av",
        r"[Ss]ymantec|avscript|cscript\.exe",
        "Script quet virus Symantec Endpoint Protection - hoat dong bao mat hop le, "
        "khong phai dau hieu tan cong.",
    ),
    (
        r"office_clicktorun_task",
        r"Office ClickToRun Service Monitor",
        "Scheduled Task chinh thuc co san cua Microsoft Office (ClickToRun), duoc "
        "OfficeClickToRun.exe /service kich hoat lai qua /change ... /enable - KHONG "
        "phai /create tao task moi. Da xac nhan qua doi chieu day du CommandLine.",
    ),
    (
        "windows_admin_processes",
        r"taskeng\.exe|conhost\.exe|taskhost\.exe|dllhost\.exe|GoogleUpdate",
        "Tien trinh he thong Windows/phan mem hop le tieu chuan (scheduled task engine, "
        "console host, Google Update) - khong co dau hieu bat thuong.",
    ),
    (
        "mercury_self_referential_failed_logon",
        r"MERCURY\$.*Source Network Address:\s*10\.0\.1\.100",
        "Loi dang nhap NTLM tu-tham-chieu (workstation=MERCURY, source IP cung la chinh "
        "MERCURY) - hien tuong benign pho bien trong moi truong AD do van de phan giai "
        "NetBIOS/DNS, KHAC voi mau hinh brute force that (thuong tu IP/may khac toi).",
    ),
]


def apply_benign_patterns(df: pd.DataFrame) -> pd.DataFrame:
    # Ep kieu cac cot nhan ve object/string truoc khi gan, tranh loi
    # "incompatible dtype" khi cot dang trong bi doc thanh float64 (NaN)
    for col in ["tactic", "technique_id", "severity", "confidence", "notes"]:
        if col in df.columns:
            df[col] = df[col].astype(object)

    matched_count = 0
    for idx, row in df.iterrows():
        excerpt = str(row.get("log_excerpt", ""))
        existing_value = row.get("technique_id", "")
        is_already_labeled = pd.notna(existing_value) and str(existing_value).strip() not in ("", "nan")
        if is_already_labeled:
            continue  # da co nhan roi (vd da gan tay truoc do), khong ghi de

        for pattern_name, regex, evidence_note in BENIGN_PATTERNS:
            # re.DOTALL de "." cung khop qua dau xuong dong - can thiet vi
            # cac truong trong 1 su kien Windows Event nam tren nhieu dong
            if re.search(regex, excerpt, re.IGNORECASE | re.DOTALL):
                df.at[idx, "tactic"] = "None"
                df.at[idx, "technique_id"] = "None"
                df.at[idx, "severity"] = "None"
                df.at[idx, "confidence"] = "High"
                df.at[idx, "notes"] = f"[{pattern_name}] {evidence_note}"
                matched_count += 1
                break

    print(f"[+] Da tu dong gan nhan BENIGN cho {matched_count}/{len(df)} phien "
          f"(dua tren pattern da xac nhan qua dieu tra thu cong)")
    return df


def report_unmatched(df: pd.DataFrame) -> None:
    is_empty = df["technique_id"].isna() | (df["technique_id"].astype(str).str.strip().isin(["", "nan"]))
    unmatched = df[is_empty]
    print(f"\n[!] Con {len(unmatched)} phien CHUA khop pattern nao - CAN BAN TU XEM XET:")
    for idx, row in unmatched.iterrows():
        print(f"    - Dong {idx}: session_id={row['session_id']} "
              f"(src_ip={row.get('src_ip', '')}, num_events={row.get('num_events', '')})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default=None,
                         help="Mac dinh: ghi de len chinh file input")
    args = parser.parse_args()

    df = pd.read_csv(args.input, encoding="utf-8-sig")
    print(f"[*] Da doc {len(df)} phien tu {args.input}")

    df = apply_benign_patterns(df)
    report_unmatched(df)

    output_path = args.output or args.input
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n[+] Da luu ket qua vao: {output_path}")
    print("[!] LUU Y: day la nhan DE XUAT co bang chung kem theo (cot 'notes'), "
          "KHONG phai nhan chinh thuc tu dong. Ban NEN mo file, doc luot qua cot "
          "'notes' de xac nhan minh dong y - roi moi coi la Ground Truth hoan tat.")


if __name__ == "__main__":
    main()
