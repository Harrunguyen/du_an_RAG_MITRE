# -*- coding: utf-8 -*-
"""
71_demo_streamlit.py  --  Giao dien demo truc quan, ban thay cho 25_streamlit_demo.py.

Vi sao khong dung lai ban cu: ban cu lay vi du C2 mac dinh la mot doan tom tat
VIET TAY co chua cau "This pattern ... is consistent with automated
command-and-control (C2) beaconing behavior" - dung cau ro ri nhan da duoc va o
Muc 7.3 cua bao cao. Demo bang vi du do la de mo hinh doc dap an ra tu chinh
cau hoi. Ban cu con cong bo "F1 = 0.923, FP = 2/60" tren thanh ben, la con so
do tren bo 72 phien da bi tuyen la do sai thu o Muc 7.1 va da rut lai.

Ban nay:
  - chi lay log THAT tu bo danh gia dong nhat v3 (da va ro ri nhan),
  - chay CA HAI cau hinh canh nhau: RAG phang B' va RAG phan cap C',
  - co che do PHAT LAI tu vet da ghi, de trinh bay ma khong can Ollama va
    khong bi dao dong giua cac lan chay,
  - neu dung con so da do duoc, khong neu con so da rut lai.

Khong viet lai logic phan tich: goi dung cac ham trong 12_hybrid_retrieval.py
va 13_grounded_prompting.py.

Cai dat 1 lan:   pip install streamlit
Chay:            cd C:\\Du an\\project
                 streamlit run 71_demo_streamlit.py
"""
import importlib.util
import json
import time
from pathlib import Path

import pandas as pd
import streamlit as st

GT_FILE = "knowledge_base/ground_truth_v3_homogeneous.csv"
VET_FILE = "knowledge_base/step38_vet_demo.json"
EMBEDDING_MODEL = "nomic-embed-text"
TOP_TECHNIQUES, RERANK_POOL = 8, 15

# Bon cua so duoc chon tu ket qua da ghi, gom ca truong hop dung va truong hop
# sai. Khong phai bon ca "dep nhat".
CUA_SO = {
    4:  "Phan cap dung T1071.001; RAG phang do du (Muc 6.3)",
    5:  "Phan cap dung lan mot, sai thanh T1571 lan hai (Muc 7.6)",
    2:  "RAG phang doi du doan giua hai lan chay (Muc 7.6)",
    54: "Cua so LANH TINH bi gan T1071.001 (Muc 8.2)",
}

st.set_page_config(page_title="Demo anh xa log sang MITRE ATT&CK",
                   page_icon="🛡️", layout="wide")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@st.cache_resource(show_spinner="Dang nap kho tri thuc va mo hinh (chi lan dau)...")
def nap_pipeline():
    import chromadb
    import ollama
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    if not Path("13_grounded_prompting.py").exists():
        st.error("Khong thay 13_grounded_prompting.py. Hay chay lenh "
                 "'streamlit run 71_demo_streamlit.py' ngay trong thu muc du an.")
        st.stop()

    gp = _load("13_grounded_prompting.py", "grounded_prompting")
    hr = _load("12_hybrid_retrieval.py", "hybrid_retrieval")

    emb = OllamaEmbeddingFunction(url=f"{gp.OLLAMA_URL}/api/embeddings",
                                  model_name=EMBEDDING_MODEL)
    cdb = chromadb.PersistentClient(path=gp.CHROMA_DB_DIR)
    idx = {t: hr.CollectionIndex(cdb.get_collection(t, embedding_function=emb))
           for t in ("mitre_tactics", "mitre_techniques", "iocs", "nist_guidance")}
    llm = ollama.Client(host=gp.OLLAMA_URL, timeout=180)
    gp._get_ranker()
    return gp, hr, idx, llm


@st.cache_data
def nap_gt():
    if not Path(GT_FILE).exists():
        return None
    return pd.read_csv(GT_FILE, encoding="utf-8-sig",
                       keep_default_na=False, na_values=[])


@st.cache_data
def nap_vet():
    if not Path(VET_FILE).exists():
        return None
    with open(VET_FILE, encoding="utf-8") as f:
        return json.load(f)


def canh_bao_dau_trang():
    st.warning(
        "**Ba dieu phai noi truoc khi doc bat ky con so nao tren trang.**\n\n"
        "1. Cong Triage cho qua **0/150** cua so cua bo v3, nen cau hinh co cong "
        "Triage phat hien duoc **0/50** cua so tan cong. Phan duoi do khau anh xa "
        "voi cong Triage **duoc bo qua**, theo quy uoc o Muc 5.3.\n"
        "2. Lop duong cua bo danh gia chi mang **mot ky thuat duy nhat**: "
        "T1071.001. Moi con so noi ve mot ky thuat, tren mot loai log.\n"
        "3. Ket qua **dao dong giua cac lan chay**: 26/50 cua so doi du doan giua "
        "hai lan chay, du nhiet do bang 0 (Muc 7.6). Bam chay hai lan co the ra "
        "hai ket qua khac nhau - do la hanh vi that, khong phai loi cua demo.")


def bang(df_):
    """Hien bang; Streamlit truoc 1.23 khong co hide_index nen phai du phong."""
    try:
        st.dataframe(df_, hide_index=True, use_container_width=True)
    except TypeError:
        st.dataframe(df_, use_container_width=True)


def bang_ung_vien(items, loai):
    hang = []
    for k, r in enumerate(items, 1):
        md = r.get("metadata", {}) if isinstance(r, dict) else {}
        hang.append({
            "#": k,
            "Ma": md.get("technique_id") or md.get("tactic_id") or r.get("ma"),
            "Ten": (md.get("technique_name") or md.get("tactic_name")
                    or r.get("ten") or "")[:52],
            "Diem tong": round(float(r.get("score", r.get("diem_tong", 0) or 0)), 4),
            "Vector": round(float(r.get("vector_score", r.get("diem_vector", 0) or 0)), 4),
            "BM25": round(float(r.get("bm25_score", r.get("diem_bm25", 0) or 0)), 4),
            "Rerank": (round(float(r["rerank_score"]), 4) if "rerank_score" in r
                       else r.get("diem_rerank")),
        })
    return pd.DataFrame(hang)


def ket_luan(pred, nhan_that):
    """In ket luan mot cach trung thuc: khong goi 'phat hien' la 'thanh cong'."""
    p = str(pred).strip()
    if p.startswith("error"):
        st.error(f"Loi goi mo hinh: `{p}` — luot nay bi loai khoi mau so, "
                 "khong tinh la phat hien duong (Muc 2.13).")
        return
    if p in ("None", "Uncertain", "Benign", ""):
        if nhan_that == "None":
            st.success(f"Tra ve `{p}` — khong phat hien. Nhan that cung la None, "
                       "nen lan nay dung.")
        else:
            st.warning(f"Tra ve `{p}` — khong phat hien. Nhan that la "
                       f"`{nhan_that}`, nen day la mot lan **bo sot**.")
        return
    if nhan_that == "None":
        st.error(f"Tra ve `{p}` tren mot cua so **lanh tinh** — mot lan **gan sai**. "
                 "Tren toan mau, 85/100 cua so lanh tinh bi gan mot Technique.")
    elif p == nhan_that:
        st.success(f"Tra ve `{p}` — **khop den muc Sub-technique** voi nhan that.")
    elif p.split(".")[0] == nhan_that.split(".")[0]:
        st.info(f"Tra ve `{p}` — dung **muc ho Technique**, chua dung Sub-technique "
                f"(nhan that `{nhan_that}`).")
    else:
        st.error(f"Tra ve `{p}` — **lech** so voi nhan that `{nhan_that}`.")


def chay_mot_cau_hinh(gp, hr, idx, llm, text, ten):
    """Chay that mot cau hinh, tra ve dict vet giong cau truc cua script 69."""
    t0 = time.time()
    if ten == "B'":
        cands = hr.hybrid_search(idx["mitre_techniques"], text, top_k=RERANK_POOL)
        techs = hr.rerank_candidates(text, cands, gp._get_ranker(), TOP_TECHNIQUES)
        tactics, do_sau = [], "30 muc (mac dinh khi khong truyen filter_fn)"
    else:
        ret = hr.hierarchical_retrieve(idx["mitre_tactics"], idx["mitre_techniques"],
                                       text, top_techniques=TOP_TECHNIQUES,
                                       reranker=gp._get_ranker(),
                                       rerank_pool_size=RERANK_POOL)
        techs, tactics = ret["techniques"], ret["tactics"]
        do_sau = "697 muc (toan kho, vi co filter_fn)"
    iocs = hr.lookup_iocs_in_text(idx["iocs"], text)
    nist = hr.hybrid_search(idx["nist_guidance"], text, top_k=2)
    prompt = gp.build_grounded_prompt(text, tactics, techs, iocs, nist)
    r = llm.chat(model=gp.LLM_MODEL,
                 messages=[{"role": "user", "content": prompt}],
                 format="json", options={"temperature": 0, "num_ctx": gp.LLM_NUM_CTX})
    tho = r["message"]["content"]
    doc = gp.parse_llm_json(tho)
    sau = gp.enforce_grounding(dict(doc), techs) if "error" not in doc else doc
    return {"cau_hinh": ten, "do_sau_thu": do_sau,
            "tactic_ung_vien": tactics, "technique_ung_vien": techs,
            "so_ioc_khop": len(iocs), "prompt": prompt,
            "mo_hinh_tra_ve_nguyen_trang": tho, "sau_khi_phan_tich": doc,
            "sau_enforce_grounding": sau,
            "du_doan": str(sau.get("technique_id", "error")).strip(),
            "truoc_ghi_de": str(doc.get("technique_id", "")).strip(),
            "do_tre_giay": round(time.time() - t0, 2)}


def ve_cot(vet, nhan_that):
    st.caption(f"Do sau thu: {vet.get('do_sau_thu', '—')}  ·  "
               f"IoC khop: {vet.get('so_ioc_khop', '—')}  ·  "
               f"{vet.get('do_tre_giay', '—')} giay")
    tac = vet.get("tactic_ung_vien") or []
    if tac:
        st.markdown("**Tactic duoc chon truoc**")
        bang(bang_ung_vien(tac, "tactic"))
    else:
        st.markdown("**Tactic duoc chon truoc:** khong co — cau hinh nay khong loc Tactic")
    st.markdown("**Tam ung vien Technique dua vao prompt**")
    bang(bang_ung_vien(vet.get("technique_ung_vien") or [], "technique"))

    truoc, pred = vet.get("truoc_ghi_de", ""), vet.get("du_doan", "")
    if truoc and truoc != pred:
        st.info(f"Tang rang buoc thu ba da ghi de `{truoc}` thanh `{pred}`, "
                f"vi `{truoc}` khong nam trong tam ung vien dua vao prompt.")
    ket_luan(pred, nhan_that)

    with st.expander("Van ban mo hinh tra ve nguyen trang"):
        st.code(str(vet.get("mo_hinh_tra_ve_nguyen_trang", "—")), language="json")
    with st.expander("JSON sau khi phan tich va sau enforce_grounding"):
        st.json({"sau_khi_phan_tich": vet.get("sau_khi_phan_tich"),
                 "sau_enforce_grounding": vet.get("sau_enforce_grounding")})
    with st.expander(f"Prompt gui cho mo hinh ({len(str(vet.get('prompt','')))} ky tu)"):
        st.code(str(vet.get("prompt", "—")), language=None)


def thanh_ben(vet_data, che_do):
    with st.sidebar:
        st.header("Thong tin he thong")
        if che_do.startswith("Phat lai") and vet_data:
            st.write(f"**Mo hinh:** `{vet_data.get('model')}`")
            st.write(f"**Nhiet do:** `{vet_data.get('temperature')}`  ·  "
                     f"**num_ctx:** `{vet_data.get('num_ctx')}`")
            st.write(f"**Vet ghi luc:** {vet_data.get('ghi_luc')}")
            mt = vet_data.get("moi_truong", {})
            if mt:
                with st.expander("Moi truong khi ghi vet"):
                    st.json(mt)
        else:
            st.write("**Mo hinh:** `qwen2.5:7b`  ·  nhiet do 0  ·  num_ctx 8192")
            st.write(f"**Bo nhung:** `{EMBEDDING_MODEL}`")
            st.write(f"**Ung vien:** {TOP_TECHNIQUES} (pool {RERANK_POOL})")
        st.divider()
        st.subheader("Ket qua tren toan mau")
        st.markdown(
            "- Cong Triage cho qua: **0/150**\n"
            "- RAG phang dung (muc ho): **14/50** va **19/50**, hai lan chay\n"
            "- RAG phan cap dung: **38/50** va **37/50**, hai lan chay\n"
            "- Chenh lech RQ2 trong cung mot phien: **36,0 diem**, "
            "McNemar p = 2,8 x 10^-4\n"
            "- Cua so lanh tinh bi gan Technique: **85/100**")
        st.caption("Mot cua so don le khong phai ket qua cua he thong. Phat bieu "
                   "trung thuc ve kha nang van hanh nam o Muc 8.1: hien chua co "
                   "diem van hanh nao dung duoc.")


def main():
    st.title("He thong anh xa log sang MITRE ATT&CK")
    st.caption("Demo tren bo danh gia dong nhat v3 — RAG phan cap, truy xuat ket "
               "hop BM25 va vector, xep hang lai, prompt co rang buoc, mo hinh "
               "ngon ngu chay cuc bo")
    canh_bao_dau_trang()

    vet_data = nap_vet()
    co_vet = vet_data is not None
    lua_chon = ["Chay that (can Ollama)"]
    if co_vet:
        lua_chon.insert(0, "Phat lai vet da ghi (khong can Ollama)")
    che_do = st.sidebar.radio("Che do", lua_chon, index=0)
    if not co_vet:
        st.sidebar.caption("Chua co vet da ghi. Chay `python 69_ghi_vet_demo.py` "
                           "de tao, roi che do phat lai se xuat hien o day.")
    thanh_ben(vet_data, che_do)

    df = nap_gt()
    if df is None:
        st.error(f"Khong thay {GT_FILE}."); st.stop()

    # ---------------------------------------------------------- phat lai
    if che_do.startswith("Phat lai"):
        ds = vet_data.get("cua_so", [])
        if not ds:
            st.error("Tep vet khong co cua so nao."); st.stop()
        nhan = {f"idx {c['idx']} — nhan that {c['nhan_that']} — "
                f"{CUA_SO.get(c['idx'], 'cua so bo v3')}": c for c in ds}
        chon = st.selectbox("Cua so", list(nhan.keys()))
        c = nhan[chon]
        so_lan = sorted({v["lan"] for v in c.get("luot", [])})
        lan = st.radio("Lan chay", so_lan, horizontal=True) if len(so_lan) > 1 else (so_lan or [1])[0]

        st.subheader("Khau 1 va 2 — log sau chuan hoa va tom tat")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("So su kien", c.get("num_events", "—"))
        m2.metric("Dia chi nguon", c.get("src_ip", "—"))
        m3.metric("Dich chinh", c.get("dst_ip", "—"))
        m4.metric("Nhan that", c.get("nhan_that", "—"))
        st.code(c.get("log", ""), language=None)
        st.caption(c.get("ghi_chu_nhan", ""))

        luot = [v for v in c.get("luot", []) if v.get("lan") == lan]
        st.subheader("Khau 3 — cong Triage")
        tg = luot[0].get("triage_cho_qua") if luot else None
        (st.success if tg else st.error)(
            f"Quyet dinh that cua cong: cho qua = {tg}"
            + ("" if tg else " — dung hanh vi da do: 0/150 tren bo v3"))

        st.subheader("Khau 4 va 5 — hai cau hinh canh nhau")
        cot = st.columns(2)
        for k, ten in enumerate(("B'", "C'")):
            v = next((x for x in luot if x.get("cau_hinh") == ten), None)
            with cot[k]:
                st.markdown(f"#### {ten} — "
                            + ("RAG phang, khong loc Tactic" if ten == "B'"
                               else "RAG phan cap, loc Tactic truoc"))
                if v is None:
                    st.caption("Khong co du lieu cho cau hinh nay o lan chay nay.")
                else:
                    ve_cot(v, c.get("nhan_that", ""))

        if len(so_lan) > 1:
            st.subheader("Dao dong giua cac lan chay, tren dung cua so nay")
            hang = [{"Lan": v["lan"], "Cau hinh": v["cau_hinh"],
                     "Du doan": v.get("du_doan"), "Do tre (s)": v.get("do_tre_giay")}
                    for v in c.get("luot", [])]
            bang(pd.DataFrame(hang))
        return

    # ---------------------------------------------------------- chay that
    nguon = st.radio("Nguon log", ["Cua so trong bo danh gia v3", "Dan log cua ban"],
                     horizontal=True)
    if nguon.startswith("Cua so"):
        nhan = {f"idx {i} — nhan that {str(df.at[i, 'technique_id']).strip()} — {v}": i
                for i, v in CUA_SO.items() if i in df.index}
        them = st.checkbox("Chon mot cua so khac trong bo v3")
        if them:
            i = st.number_input("Chi so cua so", min_value=int(df.index.min()),
                                max_value=int(df.index.max()), value=4, step=1)
        else:
            i = nhan[st.selectbox("Cua so", list(nhan.keys()))]
        text = str(df.at[i, "log_excerpt"])
        nhan_that = str(df.at[i, "technique_id"]).strip()
        ghi_chu = str(df.at[i, "notes"])
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("So su kien", str(df.at[i, "num_events"]))
        m2.metric("Dia chi nguon", str(df.at[i, "src_ip"]))
        m3.metric("Dich chinh", str(df.at[i, "dst_ip"]))
        m4.metric("Nhan that", nhan_that)
    else:
        text = st.text_area(
            "Dan ban tom tat cua so log. Luu y: de ket qua co nghia, doan nay nen "
            "do chinh ham tom tat cua pipeline sinh ra, khong phai mot cau mo ta "
            "viet tay - mot cau viet tay co the chua san dap an.",
            height=170, key="log_tu_dan")
        nhan_that, ghi_chu = "(khong biet)", ""

    if not str(text).strip():
        st.info("Chon hoac dan mot doan log de bat dau."); return

    st.subheader("Khau 1 va 2 — log sau chuan hoa va tom tat")
    st.code(text, language=None)
    if ghi_chu:
        st.caption(ghi_chu)

    lap = st.number_input("So lan chay lai (de thay dao dong giua cac lan chay)",
                          min_value=1, max_value=5, value=1, step=1)
    if not st.button("Phan tich", type="primary"):
        return

    gp, hr, idx, llm = nap_pipeline()

    st.subheader("Khau 3 — cong Triage")
    with st.spinner("Dang goi cong Triage..."):
        try:
            tg = bool(gp.run_triage_check(text))
        except Exception as e:
            tg = None
            st.error(f"Loi khi goi cong Triage: {type(e).__name__}")
    if tg is False:
        st.error("Quyet dinh that cua cong: cho qua = False — dung hanh vi da do "
                 "(0/150 tren bo v3). Cac khau sau do voi cong duoc bo qua.")
    elif tg:
        st.success("Quyet dinh that cua cong: cho qua = True")

    tat_ca = []
    for lan in range(1, int(lap) + 1):
        if lap > 1:
            st.markdown(f"### Lan chay {lan}")
        st.subheader("Khau 4 va 5 — hai cau hinh canh nhau")
        cot = st.columns(2)
        for k, ten in enumerate(("B'", "C'")):
            with cot[k]:
                st.markdown(f"#### {ten} — "
                            + ("RAG phang, khong loc Tactic" if ten == "B'"
                               else "RAG phan cap, loc Tactic truoc"))
                with st.spinner(f"Dang chay {ten}..."):
                    try:
                        v = chay_mot_cau_hinh(gp, hr, idx, llm, text, ten)
                    except Exception as e:
                        st.error(f"Loi: {type(e).__name__}: {e}")
                        continue
                tat_ca.append({"Lan": lan, "Cau hinh": ten,
                               "Du doan": v["du_doan"],
                               "Do tre (s)": v["do_tre_giay"]})
                ve_cot(v, nhan_that)

    if lap > 1 and tat_ca:
        st.subheader("Dao dong giua cac lan chay, tren dung cua so nay")
        bang(pd.DataFrame(tat_ca))
        st.caption("Neu cac dong cua cung mot cau hinh khac nhau thi do khong phai "
                   "loi cua demo: Muc 7.6 do duoc 26/50 cua so doi du doan giua hai "
                   "lan chay, du nhiet do bang 0.")


if __name__ == "__main__":
    main()
