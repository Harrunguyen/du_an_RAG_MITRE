"""
GD3 - Script chan doan: phan tich chi tiet ket qua tu
knowledge_base/baseline_comparison_results.json de tim nguyen nhan
FP cao bat thuong va Technique Accuracy = 0.

Cach chay:
    python 15_diagnose_results.py
"""

import json
from collections import Counter

RESULTS_FILE = "knowledge_base/baseline_comparison_results.json"


def diagnose_config(name: str, results: list[dict]) -> None:
    print(f"\n{'='*70}\n{name}\n{'='*70}")

    benign_predictions = [
        r["predicted"] for r in results if str(r["ground_truth"]).strip().lower() == "none"
    ]
    attack_rows = [
        r for r in results if str(r["ground_truth"]).strip().lower() != "none"
    ]

    print(f"\n[*] Phan bo du doan cho {len(benign_predictions)} phien BENIGN "
          f"(dung ra phai la 'None'/'Uncertain'):")
    counts = Counter(str(p) for p in benign_predictions)
    for val, count in counts.most_common(10):
        print(f"    {val}: {count} lan")

    print(f"\n[*] Du doan cho {len(attack_rows)} phien TAN CONG THAT "
          f"(dung ra phai la T1071.001):")
    for r in attack_rows:
        print(f"    Ground truth={r['ground_truth']} -> Predicted={r['predicted']}")


def main():
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    diagnose_config("A. Baseline per-event", data["baseline_per_event"])
    diagnose_config("B. Baseline flat-RAG", data["baseline_flat_rag"])
    diagnose_config("C. Full pipeline", data["full_pipeline"])


if __name__ == "__main__":
    main()
