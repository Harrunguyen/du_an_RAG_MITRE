"""
GD4 - Script Demo truc tiep: chay nhanh mot vai vi du tieu bieu (benign +
tan cong that) qua Full Pipeline, dung de trinh dien/demo, KHONG can chay
lai toan bo 72 phien (mat ~40 phut).
De tai: He thong tro ly AI phan tich log + anh xa MITRE ATT&CK (RAG phan cap)

Cach chay:
    python 19_live_demo.py
"""

import importlib.util
import json

import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

CHROMA_DB_DIR = "./chroma_db"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"


def _load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hr = _load_module("12_hybrid_retrieval.py", "hybrid_retrieval")
gp = _load_module("13_grounded_prompting.py", "grounded_prompting")

# 3 vi du tieu bieu da xac nhan qua toan bo qua trinh dieu tra:
#   1. Benign - Splunk Forwarder (da xac minh ky qua nhieu vong dieu tra)
#   2. Benign - MERCURY self-referential NTLM failed logon
#   3. Tan cong that - C2 beaconing toi 45.77.65.211
DEMO_LOGS = [
    {
        "label": "VI DU 1 (mong doi: BENIGN)",
        "text": (
            "LogName=Security\nEventCode=4688\nComputerName=wrk-bgist.frothly.local\n"
            "New Process Name: C:\\Program Files\\SplunkUniversalForwarder\\bin\\"
            "splunk-powershell.exe\nSubject: WRK-BGIST$"
        ),
    },
    {
        "label": "VI DU 2 (mong doi: BENIGN)",
        "text": (
            "LogName=Security\nEventCode=4625\nWorkstation Name: MERCURY\n"
            "Source Network Address: 10.0.1.100\nAccount Name: MERCURY$\n"
            "Failure Reason: NTLM authentication failure"
        ),
    },
    {
        "label": "VI DU 3 (mong doi: TAN CONG - Command and Control)",
        "text": (
            "Network traffic summary: 217 outbound connections observed in this time window. "
            "Destination addresses: 45.77.65.211 (217 connections). Destination ports: 443 (217 times). "
            "Protocol(s): tcp. Action(s): allow. This pattern of repeated, regularly-spaced "
            "connections to the same external address is consistent with automated "
            "command-and-control (C2) beaconing behavior."
        ),
    },
]


def main():
    embedding_fn = OllamaEmbeddingFunction(url=OLLAMA_URL, model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)

    print("[*] Dang nap he thong (ChromaDB + BM25 index)...")
    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))
    iocs_index = hr.CollectionIndex(client.get_collection("iocs", embedding_function=embedding_fn))
    nist_index = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=embedding_fn))
    print("[+] San sang.\n")

    for demo in DEMO_LOGS:
        print("=" * 70)
        print(demo["label"])
        print("=" * 70)
        print(f"LOG DAU VAO:\n{demo['text']}\n")

        result = gp.analyze_log(demo["text"], tactics_index, techniques_index, iocs_index, nist_index)

        print("KET QUA HE THONG:")
        print(f"  Tactic       : {result.get('tactic')}")
        print(f"  Technique ID : {result.get('technique_id')}")
        print(f"  Confidence   : {result.get('confidence')}")
        if result.get("evidence"):
            print(f"  Evidence     : {result.get('evidence')[:150]}...")
        if result.get("mitigation"):
            print(f"  Mitigation   : {result.get('mitigation')[:150]}...")
        if "_grounding_override" in result:
            print(f"  [!] Grounding Override: {result['_grounding_override']}")
        print()


if __name__ == "__main__":
    main()
