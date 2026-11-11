"""
GD1 - Buoc 2: Chuan hoa log da export tu Splunk (BOTS v2) thanh bang schema
chuan + kiem tra chat luong du lieu (QC).

Day la buoc BAT BUOC truoc khi chay 05_sample_sessions_for_labeling.py -
dau ra cua script nay (normalized_logs_<scenario>.parquet) chinh la dau
vao ma script lay mau Ground Truth can doc.

Cach chay:
    pip install pandas pyarrow
    python 02_normalize_bots_v2.py --input bots_v2_extracted.csv --scenario execution_persistence

Dau ra:
    normalized_logs_<scenario>.parquet   (bang chuan hoa, dung cho GD2 va lay mau Ground Truth)
    qc_report_<scenario>.json            (bao cao kiem tra chat luong)
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

# Schema chuan ma toan bo pipeline (GD2 tro di) se dung
STANDARD_COLUMNS = [
    "timestamp", "src_ip", "dst_ip", "session_id",
    "source_type", "scenario", "raw_text",
]

# Cac cot thuong gap khi export tu Splunk -> anh xa ve ten chuan
# (Chinh sua theo ten cot thuc te trong file CSV export cua ban)
COLUMN_MAPPING = {
    "_time": "timestamp",
    "time": "timestamp",
    "src_ip": "src_ip",
    "src": "src_ip",
    "dest_ip": "dst_ip",
    "dest": "dst_ip",
    "sourcetype": "source_type",
    "_raw": "raw_text",
}

# Nguong thoi gian (giay) de gop cac dong log cung IP thanh 1 session
# neu du lieu khong co san session_id
SESSION_GAP_SECONDS = 300  # 5 phut - se duoc dung lai chi tiet hon o GD2


SESSION_WINDOW_MINUTES = 10  # do dai moi phien - cat theo CUA SO CO DINH,
                              # khong cat theo khoang trong (vi log qua day dac,
                              # gan nhu khong bao gio co khoang trong > nguong,
                              # da xac nhan qua kiem tra thuc te: 91200 dong
                              # chi tao ra 21 phien voi cach cat theo khoang trong)


PALOALTO_TRAFFIC_REGEX = (
    r"TRAFFIC,\w+,\d+,[\d/]+\s[\d:]+,"
    r"(?P<pa_src_ip>[\d.]+),(?P<pa_dst_ip>[\d.]+),"
)


def extract_paloalto_traffic_fields(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rieng cho sourcetype pan:traffic (Palo Alto): field 'host' chi la ten
    server thu log (vd 'growler'), KHONG PHAI IP nguon/dich that su. Du
    lieu Palo Alto trong BOTS v2 chua duoc parse qua Add-on (khong co san
    field src/dest) - toan bo nam trong cot raw_text dang CSV long nhau.
    Dung regex (da xac nhan hoat dong dung qua kiem tra truc tiep trong
    Splunk) de tach dung Source/Destination address that.
    """
    if "raw_text" not in df.columns:
        return df

    is_paloalto = df["raw_text"].astype(str).str.contains("TRAFFIC,", na=False)
    n_paloalto = is_paloalto.sum()
    if n_paloalto == 0:
        return df

    print(f"[*] Phat hien {n_paloalto} dong Palo Alto pan:traffic - "
          f"dang tach src_ip/dst_ip that tu raw_text...")

    extracted = df.loc[is_paloalto, "raw_text"].str.extract(PALOALTO_TRAFFIC_REGEX)
    n_matched = extracted["pa_src_ip"].notna().sum()
    print(f"    -> tach thanh cong {n_matched}/{n_paloalto} dong")

    # Ghi de src_ip/dst_ip bang gia tri that tach duoc (uu tien hon host=growler)
    df.loc[is_paloalto, "src_ip"] = extracted["pa_src_ip"].values
    df.loc[is_paloalto, "dst_ip"] = extracted["pa_dst_ip"].values

    if n_matched < n_paloalto:
        print(f"    [!] CANH BAO: {n_paloalto - n_matched} dong khong khop regex - "
              f"co the dinh dang log khac thuong le, kiem tra lai thu cong.")

    return df


def load_and_map_columns(input_path: str) -> pd.DataFrame:
    df = pd.read_csv(input_path, low_memory=False)
    rename_map = {c: COLUMN_MAPPING[c] for c in df.columns if c in COLUMN_MAPPING}
    df = df.rename(columns=rename_map)

    # Xu ly rieng cot "host": dung de DIEN VAO cho cac dong con thieu src_ip
    # (vd log WinEventLog/Sysmon dung host/ComputerName thay vi src_ip),
    # KHONG rename truc tiep vao src_ip de tranh trung ten cot neu file co
    # san ca 2 cot src_ip (tu log mang) va host (tu log Windows) cung luc.
    if "host" in df.columns:
        if "src_ip" not in df.columns:
            df["src_ip"] = df["host"]
        else:
            df["src_ip"] = df["src_ip"].fillna(df["host"])
        print("[*] Da dien bo sung src_ip tu cot 'host' cho cac dong con thieu "
              "(vd log WinEventLog/Sysmon).")

    missing = [c for c in ["timestamp", "raw_text"] if c not in df.columns]
    if missing:
        print(f"[!] CANH BAO: thieu cot bat buoc {missing}.")
        print("    -> Hay chinh sua COLUMN_MAPPING cho khop voi file CSV that cua ban.")
        sys.exit(1)

    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = None

    return df[STANDARD_COLUMNS]


def infer_session_id(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cat phien theo CUA SO THOI GIAN CO DINH (vd 10 phut/phien), nhom theo
    (src_ip, source_type). KHONG dung cach cat theo "khoang trong > nguong"
    (gap-based) vi da xac nhan qua thuc te: log endpoint (Sysmon/Security)
    qua day dac, gan nhu khong bao gio co khoang trong du lon de cat -
    dan toi ca thang du lieu chi bi gop thanh 1 phien duy nhat/host.
    Cua so co dinh dam bao so phien tang len co kiem soat, khong phu
    thuoc mat do log.
    """
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df = df.sort_values(["src_ip", "source_type", "timestamp"]).reset_index(drop=True)

    df["_bucket"] = df["timestamp"].dt.floor(f"{SESSION_WINDOW_MINUTES}min")
    df["session_id"] = (
        df["src_ip"].astype(str) + "_" + df["source_type"].astype(str)
        + "_w" + df["_bucket"].astype(str)
    )
    df = df.drop(columns=["_bucket"])
    return df

    return df


def deduplicate_and_filter_noise(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Loai log trung lap hoan toan va log nhieu lap lai qua nhieu (vd heartbeat)."""
    before = len(df)

    df["_hash"] = df["raw_text"].apply(
        lambda x: hashlib.md5(str(x).encode()).hexdigest()
    )
    df = df.drop_duplicates(subset="_hash").drop(columns=["_hash"])
    after_dedup = len(df)

    # Loai cac dong log co noi dung lap lai qua nhieu (vd > 500 lan giong het)
    # thuong la heartbeat/health-check, khong mang thong tin tan cong
    text_counts = df["raw_text"].value_counts()
    noisy_texts = text_counts[text_counts > 500].index
    df = df[~df["raw_text"].isin(noisy_texts)]
    after_noise_filter = len(df)

    stats = {
        "rows_before": before,
        "rows_after_dedup": after_dedup,
        "rows_after_noise_filter": after_noise_filter,
        "removed_duplicates": before - after_dedup,
        "removed_noisy_repeats": after_dedup - after_noise_filter,
    }
    return df, stats


def run_qc(df: pd.DataFrame, dedup_stats: dict) -> dict:
    report = {
        "total_rows": len(df),
        "date_range": {
            "min": str(df["timestamp"].min()),
            "max": str(df["timestamp"].max()),
        },
        "unique_sessions": df["session_id"].nunique(),
        "unique_source_types": df["source_type"].nunique(),
        "missing_values": {
            col: int(df[col].isna().sum()) for col in STANDARD_COLUMNS
        },
        "sessions_per_source_ip": (
            df.groupby("src_ip")["session_id"].nunique().describe().to_dict()
            if df["src_ip"].notna().any() else "khong co du lieu src_ip"
        ),
        "dedup_and_noise_filter": dedup_stats,
    }

    warnings = []
    if report["missing_values"]["timestamp"] > 0:
        warnings.append("Co ban ghi thieu timestamp - can kiem tra lai buoc export.")
    if report["unique_sessions"] < 50:
        warnings.append(
            f"Chi co {report['unique_sessions']} phien - co the KHONG DU de chon "
            f"50-70 phien Ground Truth. Can mo rong pham vi hoac kiem tra lai loc du lieu."
        )
    report["warnings"] = warnings
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="File CSV export tu Splunk")
    parser.add_argument("--scenario", required=True, help="Ten kich ban BOTS v2 (vd: apt, web_app)")
    parser.add_argument("--outdir", default=".", help="Thu muc luu ket qua")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"[*] Doc va anh xa cot tu: {args.input}")
    df = load_and_map_columns(args.input)
    df["scenario"] = args.scenario

    df = extract_paloalto_traffic_fields(df)

    print("[*] Suy luan session_id (neu chua co)...")
    df = infer_session_id(df)

    print("[*] Loc log trung lap / nhieu...")
    df, dedup_stats = deduplicate_and_filter_noise(df)

    print("[*] Chay kiem tra chat luong du lieu (QC)...")
    qc_report = run_qc(df, dedup_stats)

    out_parquet = outdir / f"normalized_logs_{args.scenario}.parquet"
    out_qc = outdir / f"qc_report_{args.scenario}.json"

    df.to_parquet(out_parquet, index=False)
    with open(out_qc, "w", encoding="utf-8") as f:
        json.dump(qc_report, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n[+] Da luu bang chuan hoa: {out_parquet} ({len(df)} dong)")
    print(f"[+] Da luu bao cao QC: {out_qc}")
    if qc_report["warnings"]:
        print("\n[!] CANH BAO CAN XU LY TRUOC KHI SANG GIAI DOAN 2:")
        for w in qc_report["warnings"]:
            print(f"    - {w}")
    else:
        print("\n[+] Khong co canh bao - du lieu san sang cho Giai doan 2.")


if __name__ == "__main__":
    main()