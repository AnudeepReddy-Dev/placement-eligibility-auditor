"""Local Streamlit demo."""
from decimal import Decimal
import streamlit as st

from auditor import ROOT, Profile, evaluate, load_bundle

st.set_page_config(page_title="Placement Eligibility Auditor", page_icon="📋")
st.title("Placement Eligibility Auditor")
dataset = st.sidebar.radio("Dataset", ["Synthetic demo", "Public notice excerpts"])
filename = "demo.json" if dataset == "Synthetic demo" else "public_notices.json"
bundle, pages = load_bundle(ROOT / "data" / filename)
st.caption(bundle["dataset"])
drive_name = st.selectbox("Placement drive", list(bundle["drives"]))
drive = bundle["drives"][drive_name]

with st.form("profile"):
    left, right = st.columns(2)
    branch = left.selectbox("Branch", ["CSE", "IT", "ECE", "EEE", "EE", "ME"])
    year = right.number_input("Graduation year", min_value=2020, max_value=2040, value=2026)
    cgpa = left.number_input("CGPA", min_value=0.0, max_value=10.0, value=7.2, step=0.1)
    backlogs = right.number_input("Active backlogs", min_value=0, value=0, step=1)
    submitted = st.form_submit_button("Check eligibility", type="primary")

if submitted:
    st.session_state.audit = ((dataset, drive_name), evaluate(
        Profile(branch, year, Decimal(str(cgpa)), backlogs), drive, pages
    ))

if "audit" in st.session_state and st.session_state.audit[0] == (dataset, drive_name):
    result = st.session_state.audit[1]
    display = {"Eligible": st.success, "Ineligible": st.error, "Needs review": st.warning}
    display[result["verdict"]](result["verdict"])
    if result["manual_review"]:
        st.warning(result["manual_review"])
    for check in result["checks"] + result["preferences"]:
        with st.expander(f"{check['field'].upper()} · {check['status'].title()}", expanded=True):
            st.write(check["explanation"])
            for field in ("evidence", "superseded"):
                for citation in check.get(field, []):
                    source, number = citation["source"], citation["page"]
                    label = "Superseded · " if field == "superseded" else ""
                    st.caption(f"{label}{source} · page {number}")
                    st.text(citation["quote"])
                    if pages[source, number].url:
                        st.link_button("Open original notice", pages[source, number].url)
                    if st.checkbox("Show stored excerpt", key=f"{check['field']}-{field}-{source}-{number}-{citation['quote']}"):
                        st.text(pages[source, number].text)

with st.expander("Browse source notices"):
    for (source, number), page in pages.items():
        if source in drive["sources"]:
            st.markdown(f"**{source} · page {number}**")
            st.text(page.text)

