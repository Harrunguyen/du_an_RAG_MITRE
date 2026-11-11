"""
GD1 - Buoc cuoi: Lay mau phien theo phan tang de gan nhan Ground Truth.
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Dau vao: cac file normalized_logs_<scenario>.parquet da tao o script
         02_normalize_bots_v2.py

Dau ra:
    knowledge_base/ground_truth_to_label.csv
        - Danh sach phien da lay mau, kem cot trong de dien nhan
        - Cot "double_label_check" = True danh dau cac phien can CA 2 NGUOI
          gan nhan doc lap (de tinh do dong thuan)

Cach chay:
    pip install pandas pyarrow
    python 05_sample_sessions_for_labeling.py --target-total 60 --double-label-pct 0.15
"""

import argparse
import glob
import os

import pandas as pd

OUTPUT_DIR = "knowledge_base"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "ground_truth_to_label.csv")

RANDOM_SEED = 42          # co dinh de ket qua lay mau lap lai duoc (reproducible)
MAX_EXCERPT_CHARS = 3000  # gioi han do dai doan log trich de nguoi gan nhan de doc


def load_all_normalized_logs(pattern: str = "normalized_logs_*.parquet") -> pd.DataFrame:
    """Doc va gop toan bo cac file log da chuan hoa tu Buoc 2 (GD1)."""
    files = glob.glob(pattern)
    if not files:
        raise FileNotFoundError(
            f"Khong tim thay file khop '{pattern}'. Hay chay o dung thu muc "
            f"chua ket qua cua script 02_normalize_bots_v2.py."
        )
    print(f"[*] Tim thay {len(files)} file: {files}")
    dfs = [pd.read_parquet(f) for f in files]
    combined = pd.concat(dfs, ignore_index=True)
    print(f"[+] Tong so dong log: {len(combined)}")
    return combined


def build_session_summaries(df: pd.DataFrame) -> pd.DataFrame:
    """Gop log theo session_id thanh 1 dong tom tat / phien de gan nhan."""
    sessions = []
    for (scenario, session_id), group in df.groupby(["scenario", "session_id"]):
        group = group.sort_values("timestamp")
        excerpt = "\n".join(group["raw_text"].astype(str).tolist())
        if len(excerpt) > MAX_EXCERPT_CHARS:
            excerpt = excerpt[:MAX_EXCERPT_CHARS] + "\n...[da cat bot, con nua trong du lieu goc]"

        sessions.append({
            "session_id": session_id,
            "scenario": scenario,
            "src_ip": group["src_ip"].iloc[0],
            "dst_ip": group["dst_ip"].iloc[0],
            "start_time": group["timestamp"].min(),
            "end_time": group["timestamp"].max(),
            "num_events": len(group),
            "log_excerpt": excerpt,
        })

    summary_df = pd.DataFrame(sessions)
    print(f"[+] Tong so phien (session) duy nhat: {len(summary_df)}")
    return summary_df


def priority_date_sample(summary_df: pd.DataFrame, priority_date: str,
                          priority_count: int) -> pd.DataFrame:
    """
    BAT BUOC lay uu tien cac phien trong ngay xay ra tan cong that (da xac
    dinh truoc qua bieu do timeline Splunk - hoat dong tan cong tap trung
    trong 1 khung thoi gian ngan giua ca thang du lieu nen). Neu khong lam
    buoc nay, lay mau ngau nhien tren toan bo thang se gan nhu chac chan bo
    lo cua so tan cong (da xac nhan qua thuc te: 60 phien lay ngau nhien
    truoc do khong co phien nao chua dau hieu tan cong).
    """
    target_date = pd.Timestamp(priority_date).date()
    mask = (
        (summary_df["start_time"].dt.date == target_date) |
        (summary_df["end_time"].dt.date == target_date)
    )
    priority_subset = summary_df[mask]
    print(f"[*] Tim thay {len(priority_subset)} phien trong ngay uu tien {priority_date}")

    if priority_subset.empty:
        print(f"    [!] CANH BAO: khong co phien nao trong ngay {priority_date}. "
              f"Kiem tra lai dinh dang ngay hoac pham vi du lieu da export.")
        return priority_subset

    n_take = min(priority_count, len(priority_subset))
    if n_take < priority_count:
        print(f"    [!] Chi co {len(priority_subset)} phien trong ngay nay "
              f"(< muc tieu {priority_count}) - lay het so co.")

    taken = priority_subset.sample(n=n_take, random_state=RANDOM_SEED)
    print(f"[+] Da lay {len(taken)} phien uu tien tu ngay tan cong")
    return taken


def stratified_sample(summary_df: pd.DataFrame, target_total: int) -> pd.DataFrame:
    """
    Lay mau co phan tang theo 'scenario', dam bao moi giai doan kill chain
    deu co dai dien, khong bi lech het ve 1 phia do lay ngau nhien thuan tuy.
    """
    scenarios = summary_df["scenario"].unique()
    n_scenarios = len(scenarios)
    per_scenario = max(1, target_total // n_scenarios)

    print(f"[*] Phan tang lay mau: muc tieu ~{per_scenario} phien/scenario "
          f"(tong {n_scenarios} scenario)")

    sampled_parts = []
    for scenario in scenarios:
        subset = summary_df[summary_df["scenario"] == scenario]
        n_take = min(per_scenario, len(subset))
        if n_take < per_scenario:
            print(f"    [!] Scenario '{scenario}' chi co {len(subset)} phien "
                  f"(< muc tieu {per_scenario}) - lay het so co.")
        sampled = subset.sample(n=n_take, random_state=RANDOM_SEED)
        sampled_parts.append(sampled)

    result = pd.concat(sampled_parts, ignore_index=True)
    print(f"[+] Tong so phien da lay mau: {len(result)}")
    return result


def mark_double_label_subset(sampled_df: pd.DataFrame, pct: float) -> pd.DataFrame:
    """
    Danh dau mot phan nho (mac dinh 15%) can CA 2 NGUOI gan nhan doc lap,
    de sau nay tinh do dong thuan (inter-annotator agreement) - tang do
    tin cay cua Ground Truth khi trinh bay trong bao cao.
    """
    n_double = max(5, int(len(sampled_df) * pct))  # toi thieu 5 phien
    n_double = min(n_double, len(sampled_df))

    double_idx = sampled_df.sample(n=n_double, random_state=RANDOM_SEED).index
    sampled_df["double_label_check"] = sampled_df.index.isin(double_idx)

    print(f"[+] Danh dau {n_double} phien can 2 nguoi gan nhan doc lap "
          f"(de kiem tra do dong thuan)")
    return sampled_df


def add_empty_label_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Them cac cot trong de nguoi gan nhan dien vao."""
    df["annotator"] = ""
    df["tactic"] = ""
    df["technique_id"] = ""
    # Dung lai thang do Functional Impact Categories tu NIST 800-61 (Table 3-2)
    # da chuan hoa o Buoc 2 - vua nhat quan, vua tan dung tri thuc da co san
    df["severity"] = ""  # None / Low / Medium / High (theo NIST Table 3-2)
    df["confidence"] = ""  # High / Medium / Low - do tin cay cua chinh nguoi gan nhan
    df["notes"] = ""
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-total", type=int, default=60,
                         help="Tong so phien muon lay mau (mac dinh 60, trong khoang 50-70)")
    parser.add_argument("--double-label-pct", type=float, default=0.15,
                         help="Ty le phien can 2 nguoi gan nhan doc lap (mac dinh 0.15)")
    parser.add_argument("--pattern", default="normalized_logs_*.parquet",
                         help="Mau ten file log da chuan hoa can doc")
    parser.add_argument("--priority-date", default=None,
                         help="Ngay xay ra tan cong thuc su (vd '2017-08-29'). "
                              "Neu co, UU TIEN lay mau tu ngay nay truoc, "
                              "phan con lai moi lay phan tang nhu binh thuong.")
    parser.add_argument("--priority-pct", type=float, default=0.6,
                         help="Ty le so phien lay tu ngay uu tien so voi target-total "
                              "(mac dinh 0.6 = 60%% phien tu ngay tan cong, 40%% con lai "
                              "lay ngau nhien lam vi du doi chung/benign)")
    parser.add_argument("--output", default=None,
                         help="Duong dan file dau ra tuy chinh (mac dinh: "
                              "knowledge_base/ground_truth_to_label.csv). Dung tham "
                              "so nay khi lay mau bo sung de KHONG ghi de file da "
                              "gan nhan truoc do.")
    args = parser.parse_args()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    df = load_all_normalized_logs(args.pattern)
    summary_df = build_session_summaries(df)

    if args.priority_date:
        priority_count = int(args.target_total * args.priority_pct)
        priority_df = priority_date_sample(summary_df, args.priority_date, priority_count)

        remaining_target = args.target_total - len(priority_df)
        remaining_pool = summary_df.drop(priority_df.index)
        rest_df = stratified_sample(remaining_pool, remaining_target) if remaining_target > 0 else remaining_pool.iloc[0:0]

        sampled_df = pd.concat([priority_df, rest_df], ignore_index=True)
        print(f"\n[+] Tong hop: {len(priority_df)} phien tu ngay uu tien + "
              f"{len(rest_df)} phien doi chung = {len(sampled_df)} phien")
    else:
        sampled_df = stratified_sample(summary_df, args.target_total)

    sampled_df = mark_double_label_subset(sampled_df, args.double_label_pct)
    sampled_df = add_empty_label_columns(sampled_df)

    # Sap xep lai thu tu cot cho de nhin khi mo bang Excel/Google Sheets
    column_order = [
        "session_id", "scenario", "double_label_check", "annotator",
        "start_time", "end_time", "num_events", "src_ip", "dst_ip",
        "tactic", "technique_id", "severity", "confidence", "notes",
        "log_excerpt",
    ]
    sampled_df = sampled_df[column_order]

    output_file = args.output or OUTPUT_FILE
    sampled_df.to_csv(output_file, index=False, encoding="utf-8-sig")
    print(f"\n[+] Da luu {len(sampled_df)} phien can gan nhan vao: {output_file}")
    print("[+] Mo file nay bang Excel/Google Sheets de bat dau gan nhan.")
    print("[+] Cac phien co 'double_label_check' = True: CA 2 NGUOI can gan nhan doc lap,")
    print("    KHONG trao doi/thong nhat truoc khi dien - de dam bao do doc lap that su.")


if __name__ == "__main__":
    main()
