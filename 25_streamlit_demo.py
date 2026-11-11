# -*- coding: utf-8 -*-
"""
25_streamlit_demo.py
--------------------------------------------------------------------
GD4 - Buoc 4.1: Giao dien demo truc quan (Streamlit).

KHONG viet lai logic phan tich - tai su dung dung ham analyze_log()
da co san trong 13_grounded_prompting.py (Triage Gate -> Hierarchical
Retrieval + Rerank -> Grounded Prompting), dam bao demo phan anh DUNG
he thong da duoc kiem chung qua 72 phien Ground Truth, khong phai
mot ban sao rieng co the lech logic.

Cai dat (1 lan):
    pip install streamlit

Chay:
    cd C:\\Du an\\project
    streamlit run 25_streamlit_demo.py

(Trinh duyet se tu mo tai http://localhost:8501)
--------------------------------------------------------------------
"""

import importlib.util
from pathlib import Path

import chromadb
import streamlit as st
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

st.set_page_config(
    page_title="AI SOC Assistant - Demo",
    page_icon="🛡️",
    layout="wide",
)


def _load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@st.cache_resource(show_spinner="Dang nap Knowledge Base va model (chi lan dau)...")
def load_pipeline():
    if not Path("13_grounded_prompting.py").exists():
        st.error(
            "Khong tim thay 13_grounded_prompting.py. Hay chay lenh "
            "'streamlit run 25_streamlit_demo.py' ngay trong thu muc C:\\Du an\\project."
        )
        st.stop()

    gp = _load_module("13_grounded_prompting.py", "grounded_prompting")
    hr = _load_module("12_hybrid_retrieval.py", "hybrid_retrieval")

    client = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    embedding_fn = OllamaEmbeddingFunction(url=gp.OLLAMA_URL, model_name=gp.EMBEDDING_MODEL)

    tactics_index = hr.CollectionIndex(client.get_collection("mitre_tactics", embedding_function=embedding_fn))
    techniques_index = hr.CollectionIndex(client.get_collection("mitre_techniques", embedding_function=embedding_fn))
    iocs_index = hr.CollectionIndex(client.get_collection("iocs", embedding_function=embedding_fn))
    nist_index = hr.CollectionIndex(client.get_collection("nist_guidance", embedding_function=embedding_fn))

    # Tai truoc model Flashrank de lan bam "Phan tich" dau tien khong bi cho lau
    if hasattr(gp, "_get_ranker"):
        gp._get_ranker()

    return gp, tactics_index, techniques_index, iocs_index, nist_index


EXAMPLE_LOGS = {
    "-- Chon mot vi du co san --": "",
    "🔴 C2 Beaconing qua HTTPS (BOTS v2, T1071.001)": (
        "Network traffic summary: 217 outbound connections observed in this time window. "
        "Destination addresses: 45.77.65.211 (217 connections). Destination ports: 443 (217 times). "
        "Protocol(s): tcp. Action(s): allow. This pattern of repeated, regularly-spaced connections "
        "to the same external address is consistent with automated command-and-control (C2) beaconing "
        "behavior."
    ),
    "🔴 Thuc thi cong cu do mat khau (Mordor, T1110)": (
        "Process creation event on host WORKSTATION5.theshire.local. New Process Name: "
        "C:\\Users\\pgustavo\\Downloads\\PurpleSharp.exe. Parent Process Name: "
        "C:\\Windows\\System32\\cmd.exe. Process Command Line: \"PurpleSharp.exe  /t "
        "T1110.003,T1558.003,T1135,T1021.006\". Account Name: pgustavo. The executable was launched "
        "from the user's Downloads folder via cmd.exe."
    ),
    "🔴 Khai thac lo hong ung dung web cong khai - Log4Shell (Mordor, T1190)": (
        "Network connection summary on host WORKSTATION5. Process "
        "apache-tomcat-9.0.62\\bin\\tomcat9.exe (a public-facing web application) received an inbound "
        "connection from 192.168.3.5:50452 to 192.168.2.5:8080. Shortly after, powershell.exe "
        "(ProcessId 7716) bound to local port 54217, then initiated an outbound connection from "
        "192.168.2.5:54217 to 169.254.169.254:80, the well-known cloud instance metadata service "
        "address."
    ),
    "🔴 Do tham Active Directory qua Command Shell (Mordor, T1059)": (
        "Process creation event on host WORKSTATION5.theshire.local. New Process Name: "
        "C:\\ProgramData\\SharpView.exe. Parent Process Name: C:\\Windows\\System32\\cmd.exe. "
        "Process Command Line: \"SharpView.exe  Get-ObjectAcl -SamAccountName \\\"Domain Admins\\\"\". "
        "Account Name: pgustavo."
    ),
    "🔴 PowerShell tu dong mo firewall cho may chu Python (Mordor, T1059)": (
        "Process creation event on host WORKSTATION5. New Process Name: C:\\Windows\\System32\\netsh.exe. "
        "Parent Process Name: C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe. Process "
        "Command Line: \"netsh.exe advfirewall firewall add rule name=python.exe dir=in action=allow "
        "description=python.exe program=C:\\users\\wardog\\appdata\\local\\programs\\python\\python39\\"
        "python.exe enable=yes localport=any protocol=tcp remoteip=any\". Account Name: wardog."
    ),
    "🟢 Dang nhap he thong binh thuong (benign)": (
        "An account was successfully logged on. Subject: Security ID: SYSTEM, Account Name: WRK-BGIST$, "
        "Logon Type: 5 (Service). Network Information: Workstation Name: WRK-BGIST, Source Network "
        "Address: -. This is typical of a scheduled Windows service logon."
    ),
}


def render_result(result: dict) -> None:
    technique_id = result.get("technique_id")

    if technique_id in (None, "None", ""):
        st.success("✅ KHÔNG phát hiện dấu hiệu tấn công — hoạt động bình thường")
        rationale = result.get("rationale", "")
        if rationale:
            st.caption(rationale)
        return

    st.error("🚨 PHÁT HIỆN dấu hiệu tấn công")

    col1, col2, col3 = st.columns(3)
    col1.metric("Tactic (MITRE ATT&CK)", result.get("tactic", "—"))
    col2.metric("Technique ID", technique_id)
    col3.metric("Độ tin cậy", result.get("confidence", "—"))

    st.markdown("#### Phân tích so sánh của LLM")
    st.write(result.get("comparison_analysis", "—"))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Bằng chứng (evidence)")
        st.code(result.get("evidence", "—"), language=None)
    with c2:
        st.markdown("#### Khuyến nghị xử lý (mitigation)")
        st.write(result.get("mitigation", "—"))

    with st.expander("🔍 Chi tiết kỹ thuật (danh sách ứng viên đã truy xuất + JSON đầy đủ)"):
        st.markdown("**Tactic được truy xuất:** " + ", ".join(result.get("_retrieved_tactics", []) or ["—"]))
        st.markdown(
            "**Technique được truy xuất (sau Rerank):** "
            + ", ".join(result.get("_retrieved_techniques", []) or ["—"])
        )
        st.json(result)


def main() -> None:
    st.title("🛡️ Hệ thống Trợ lý AI Phân tích Log & Ánh xạ MITRE ATT&CK")
    st.caption(
        "Đồ án tốt nghiệp — RAG phân cấp (Hierarchical Retrieval) + Hybrid Search (BM25 + Vector) "
        "+ Reranking (Flashrank) + Grounded Prompting"
    )

    gp, tactics_index, techniques_index, iocs_index, nist_index = load_pipeline()

    with st.sidebar:
        st.header("Thông tin hệ thống")
        st.write(f"**LLM:** `{gp.LLM_MODEL}`")
        st.write(f"**Embedding:** `{gp.EMBEDDING_MODEL}`")
        st.write(f"**Số Technique trong KB:** {techniques_index.collection.count()}")
        st.write(f"**Số Tactic trong KB:** {tactics_index.collection.count()}")
        st.write(f"**Số IoC đã nạp:** {iocs_index.collection.count()}")
        st.divider()
        st.caption(
            "Kết quả thực nghiệm trên 72 phiên Ground Truth (BOTS v2): "
            "Detection F1 = 0.923, False Positive = 2/60."
        )

    st.divider()

    example_choice = st.selectbox("Chọn nhanh một log ví dụ (tùy chọn):", list(EXAMPLE_LOGS.keys()))
    st.caption(
        "Ví dụ 'BOTS v2' đến từ bộ đánh giá định lượng chính (72 phiên Ground Truth). "
        "Các ví dụ 'Mordor' đến từ bộ dữ liệu bổ sung (Mordor datasets), dùng để minh hoạ thêm "
        "nhiều kỹ thuật tấn công khác nhau, không thuộc bộ 72 phiên đánh giá định lượng ở trên."
    )
    default_text = EXAMPLE_LOGS[example_choice]

    log_text = st.text_area(
        "Dán đoạn log cần phân tích (log thô hoặc câu tóm tắt tự nhiên):",
        value=default_text,
        height=150,
        placeholder="Ví dụ: Network traffic summary: 217 outbound connections...",
        key=f"log_input_{example_choice}",
    )

    if st.button("🔎 Phân tích", type="primary", disabled=not log_text.strip()):
        with st.spinner("Đang phân tích (Triage Gate → Hierarchical Retrieval + Rerank → Grounded Prompting)..."):
            result = gp.analyze_log(log_text, tactics_index, techniques_index, iocs_index, nist_index)
        st.divider()
        render_result(result)


if __name__ == "__main__":
    main()
