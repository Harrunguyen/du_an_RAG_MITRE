# -*- coding: utf-8 -*-
"""
29_find_interesting_mordor_events.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

3 su kien dau tien cua moi dataset Mordor thuong chi la log nhieu
(Windows Filtering Platform allow, audit log cleared). Script nay
QUET TOAN BO su kien trong moi dataset, tim nhung su kien co TIN HIEU
THAT (CommandLine/ScriptBlockText khac rong, hoac EventID dac trung
cho tung ky thuat: 4625/4768/4771 cho Brute Force, 4688/1 cho Command
Execution), de viet vi du demo trung thuc - khong suy dien tu log
nhieu khong lien quan.

Cach chay:
    python 29_find_interesting_mordor_events.py > mordor_interesting.txt
--------------------------------------------------------------------
"""

import json
from pathlib import Path

MORDOR_FILE = "knowledge_base/mordor_validation_set.json"
MAX_PER_DATASET = 4

# EventID dang chu y theo tung ky thuat (de uu tien khi khong co CommandLine)
INTERESTING_EVENT_IDS = {
    "T1110": {4625, 4771, 4768, 4776, 4648},  # failed logon, kerberos pre-auth fail...
    "T1190": {4688, 5156, 4663},
    "T1059": {4688, 1, 4104},  # process create, sysmon process create, PS script block
}


def is_interesting(ev: dict, technique_id: str) -> bool:
    cmd = ev.get("CommandLine")
    script = ev.get("ScriptBlockText")
    if isinstance(cmd, str) and cmd.strip():
        return True
    if isinstance(script, str) and script.strip():
        return True
    event_id = ev.get("EventID")
    try:
        event_id = int(event_id)
    except (TypeError, ValueError):
        event_id = None
    if event_id in INTERESTING_EVENT_IDS.get(technique_id, set()):
        return True
    return False


def main() -> None:
    p = Path(MORDOR_FILE)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {MORDOR_FILE}")
        return

    with open(p, encoding="utf-8") as f:
        data = json.load(f)

    for i, item in enumerate(data, 1):
        technique_id = item.get("technique_id", "?")
        query_name = item.get("query_name", "?")
        events = item.get("sample_events") or []

        print("#" * 78)
        print(f"# DATASET {i}/{len(data)} - {query_name} (Technique {technique_id})")
        print(f"# Tong so su kien mau co san de quet: {len(events)}")
        print("#" * 78)

        found = [ev for ev in events if isinstance(ev, dict) and is_interesting(ev, technique_id)]

        if not found:
            print("  [!] KHONG tim thay su kien nao co CommandLine/ScriptBlockText/EventID dac trung")
            print(f"      trong {len(events)} su kien mau co san.")
            # In danh sach EventID xuat hien de biet co gi khac
            event_ids_seen = sorted({
                int(ev["EventID"]) for ev in events
                if isinstance(ev, dict) and str(ev.get("EventID", "")).strip() not in ("", "nan")
            })
            print(f"      Cac EventID xuat hien trong sample: {event_ids_seen}")
            print()
            continue

        print(f"  [+] Tim thay {len(found)} su kien dang chu y, in toi da {MAX_PER_DATASET}:\n")
        for j, ev in enumerate(found[:MAX_PER_DATASET], 1):
            keep_keys = [
                "EventID", "TimeCreated", "EventTime", "Hostname", "Computer",
                "CommandLine", "ParentCommandLine", "Image", "ParentImage",
                "NewProcessName", "ParentProcessName", "ScriptBlockText",
                "SubjectUserName", "TargetUserName", "Status", "SubStatus",
                "LogonType", "IpAddress", "WorkstationName", "SourceAddress",
                "DestAddress", "DestPort", "Message",
            ]
            trimmed = {k: ev.get(k) for k in keep_keys if k in ev and str(ev.get(k)) not in ("nan", "NaN", "")}
            print(f"  --- Su kien dang chu y #{j} ---")
            print(json.dumps(trimmed, ensure_ascii=False, indent=2, default=str))
            print()
        print()


if __name__ == "__main__":
    main()
