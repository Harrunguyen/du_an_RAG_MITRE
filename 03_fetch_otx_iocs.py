"""
GD1 - Buoc 3 (v2 - da sua loi 403): Lay du lieu IoC tu cac Pulse OTX ma ban
da SUBSCRIBE thu cong tren web, thay vi dung endpoint search (khong on dinh,
hay bi 403 Forbidden theo phan anh cua cong dong OTX).

QUY TRINH:
    1. Dang nhap otx.alienvault.com tren trinh duyet
    2. Dung thanh tim kiem TREN WEB (khong phai API) voi cac tu khoa:
       powershell empire, phishing, brute force, web application attack, apt
    3. Bam "Subscribe" cho cac Pulse phu hop (nen chon 20-40 Pulse)
    4. Chay script nay - no se tu dong lay TOAN BO Pulse da subscribe

Cach chay:
    pip install requests
    set OTX_API_KEY=<api_key_MOI_ban_vua_tao_lai>     (Windows)
    python 03_fetch_otx_iocs.py

Dau ra: knowledge_base/offline_iocs.csv
"""

import csv
import os
import time

import requests

OTX_API_BASE = "https://otx.alienvault.com/api/v1"
# .strip() de tu dong loai bo khoang trang/ky tu thua neu lo go sai lenh "set"
# tren Windows CMD (loi rat hay gap: "set VAR= value" bi dinh dau cach dau)
API_KEY = os.environ.get("OTX_API_KEY", "").strip()

OUTPUT_DIR = "knowledge_base"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "offline_iocs.csv")

MAX_TOTAL_PULSES = 60          # gioi han tong so Pulse xu ly
MAX_INDICATORS_PER_PULSE = 80  # gioi han so indicator lay tu MOI Pulse, tranh
                                # 1 Pulse lon (vd feed hang nghin IoC) chiem het dataset
REQUEST_DELAY_SECONDS = 1.0    # nghi giua cac request de ton trong rate-limit
REQUEST_TIMEOUT_SECONDS = 60   # tang tu 30 len 60, vi OTX doi khi phan hoi cham
MAX_RETRIES = 4                # so lan thu lai neu gap timeout/loi mang tam thoi
RETRY_BACKOFF_BASE = 5         # giay - moi lan retry cho doi lau hon (5, 10, 20, 40s)


def _request_with_retry(url: str, **kwargs) -> requests.Response:
    """
    Goi GET voi co che tu dong thu lai khi gap loi mang tam thoi
    (Timeout, ConnectionError). KHONG retry khi loi 4xx/5xx tu server
    (vi du 401 sai key) - loai loi do can bao ngay, khong retry vo ich.
    """
    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS, **kwargs)
            return resp
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            last_exc = e
            wait = RETRY_BACKOFF_BASE * (2 ** (attempt - 1))
            print(f"    [!] Loi mang (lan {attempt}/{MAX_RETRIES}): {type(e).__name__}. "
                  f"Cho {wait}s roi thu lai...")
            time.sleep(wait)
    raise last_exc


def _headers() -> dict:
    if not API_KEY:
        raise RuntimeError(
            "Chua thiet lap bien moi truong OTX_API_KEY (va nho dung API Key "
            "MOI da tao lai, KHONG dung lai key cu da bi lo)."
        )
    return {"X-OTX-API-KEY": API_KEY}


def get_subscribed_pulses(limit_per_page: int = 20) -> list[dict]:
    """
    Lay danh sach Pulse ma tai khoan nay da subscribe.
    Day la endpoint chinh thuc, on dinh, KHONG dung endpoint search hay loi 403.
    """
    print("[*] Dang lay danh sach Pulse da subscribe...")
    pulses = []
    url = f"{OTX_API_BASE}/pulses/subscribed"
    params = {"limit": limit_per_page}

    while url and len(pulses) < MAX_TOTAL_PULSES:
        resp = _request_with_retry(url, headers=_headers(), params=params)
        resp.raise_for_status()
        data = resp.json()

        pulses.extend(data.get("results", []))
        url = data.get("next")   # OTX phan trang qua truong "next"
        params = None            # url "next" da chua san query string

        time.sleep(REQUEST_DELAY_SECONDS)

    pulses = pulses[:MAX_TOTAL_PULSES]
    print(f"[+] Tim thay {len(pulses)} Pulse da subscribe")
    return pulses


def get_pulse_indicators(pulse_id: str) -> list[dict]:
    """Lay danh sach IoC (indicator) thuoc mot Pulse cu the."""
    resp = _request_with_retry(
        f"{OTX_API_BASE}/pulses/{pulse_id}/indicators",
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json().get("results", [])


def collect_iocs(pulses: list[dict]) -> list[dict]:
    rows = []
    for pulse in pulses:
        pulse_id = pulse.get("id")
        pulse_name = pulse.get("name", "")
        tags = ";".join(pulse.get("tags", []))
        created = pulse.get("created", "")

        try:
            indicators = get_pulse_indicators(pulse_id)
        except requests.HTTPError as e:
            print(f"    [!] Bo qua pulse '{pulse_name}' do loi: {e}")
            continue
        time.sleep(REQUEST_DELAY_SECONDS)

        total_found = len(indicators)
        if total_found > MAX_INDICATORS_PER_PULSE:
            indicators = indicators[:MAX_INDICATORS_PER_PULSE]
            print(f"    [!] Pulse '{pulse_name}' co {total_found} indicator, "
                  f"chi lay {MAX_INDICATORS_PER_PULSE} dau tien de tranh lan at dataset")

        for ind in indicators:
            rows.append({
                "indicator_type": ind.get("type", ""),
                "indicator": ind.get("indicator", ""),
                "description": ind.get("description", ""),
                "pulse_name": pulse_name,
                "tags": tags,
                "created": created,
            })
        print(f"    -> pulse '{pulse_name}': {len(indicators)} indicator")

    return rows


def deduplicate(rows: list[dict]) -> list[dict]:
    seen = set()
    unique_rows = []
    for r in rows:
        key = (r["indicator_type"], r["indicator"])
        if key not in seen:
            seen.add(key)
            unique_rows.append(r)
    return unique_rows


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    pulses = get_subscribed_pulses()
    if not pulses:
        print("[!] CANH BAO: tai khoan chua subscribe Pulse nao. "
              "Vao otx.alienvault.com, tim va bam Subscribe cho cac Pulse phu hop truoc.")
        return

    rows = collect_iocs(pulses)
    print(f"\n[*] Tong so ban ghi IoC truoc khi loc trung: {len(rows)}")

    rows = deduplicate(rows)
    print(f"[*] Sau khi loc trung: {len(rows)} IoC duy nhat")

    if not rows:
        print("[!] CANH BAO: khong thu duoc IoC nao tu cac Pulse da subscribe.")
        return

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["indicator_type", "indicator", "description", "pulse_name", "tags", "created"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[+] Da luu {len(rows)} IoC vao: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()