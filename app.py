"""MigrationOps Dashboard (Streamlit) — Track 4.

Drives Discovery -> Conversion -> [human checkpoint] -> Validation -> Report
stage by stage so a reviewer can inspect each agent's output before letting
the pipeline continue. State lives in Streamlit's session_state for the
interactive demo, and every stage also persists its JSON to output/latest/
(the same filesystem shared-state the CLI orchestrator writes) so the run
survives a page reload.
"""
import os

import streamlit as st

from agents.common import OUTPUT_DIR, write_json
from agents.discovery import run_discovery
from agents.conversion import run_conversion
from agents.validation import run_validation
from agents.report import run_report
from orchestrator import RUN_DIR, _write_generated_files

st.set_page_config(page_title="MigrationOps Dashboard", layout="wide")

STAGES = ["Discovery", "Conversion", "Validation", "Report"]

for key in ["discovery", "conversion", "validation", "report", "approved", "reject_feedback"]:
    if key not in st.session_state:
        st.session_state[key] = None if key != "approved" else False


def stage_status(name):
    done = {
        "Discovery": st.session_state["discovery"] is not None,
        "Conversion": st.session_state["conversion"] is not None,
        "Validation": st.session_state["validation"] is not None,
        "Report": st.session_state["report"] is not None,
    }
    return done[name]


st.title("MigrationOps — Harness-Driven Migration Dashboard")
st.caption("VB4 + COBOL -> ASP.NET MVC | Discovery -> Conversion -> Validation -> Report")

with st.sidebar:
    st.header("Pipeline")
    for s in STAGES:
        icon = "✅" if stage_status(s) else "○"
        st.write("%s %s" % (icon, s))
    st.divider()
    modules_processed = 1 if st.session_state["discovery"] else 0
    if st.session_state["report"]:
        status = st.session_state["report"]["status"]
        st.metric("Modules processed", status["modules_processed"])
        st.metric("Success rate", "%.0f%%" % (status["success_rate"] * 100))
        st.metric("Failures", status["failures"])
        st.metric("Warnings", status["warnings"])
    st.divider()
    if st.button("Reset run"):
        for key in ["discovery", "conversion", "validation", "report", "approved", "reject_feedback"]:
            st.session_state[key] = None if key != "approved" else False
        st.rerun()

# ---------------------------------------------------------------- Discovery
st.header("1. Discovery Agent")
st.write("Parses `sample_data/vb`, `sample_data/cobol` and `sample_data/copybook` — deterministic, no LLM.")
if st.button("Run Discovery Agent", type="primary", disabled=stage_status("Discovery")):
    st.session_state["discovery"] = run_discovery()
    write_json(os.path.join(RUN_DIR, "discovery.json"), st.session_state["discovery"])
    st.rerun()

if st.session_state["discovery"]:
    d = st.session_state["discovery"]
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("VB Forms")
        for form in d["vb_forms"]:
            st.write("**%s** — %d controls, %d events, %d LOC" % (form["form_name"], len(form["controls"]), len(form["events"]), form["loc"]))
            st.dataframe(form["controls"], use_container_width=True, height=180)
            st.dataframe(form["events"], use_container_width=True, height=140)
    with col2:
        st.subheader("COBOL Programs")
        st.dataframe(
            [
                {
                    "program_id": p["program_id"],
                    "paragraphs": len(p["paragraphs"]),
                    "cyclomatic_complexity": p["cyclomatic_complexity"],
                    "loc": p["loc"],
                    "calls_external": ", ".join(p["calls_external"]),
                }
                for p in d["cobol_programs"]
            ],
            use_container_width=True,
        )
        st.subheader("Copybook Fields")
        for cb in d["copybooks"]:
            st.dataframe(cb["fields"], use_container_width=True, height=250)

    st.subheader("VB -> COBOL Mapping")
    st.dataframe(d["vb_to_cobol_mapping"], use_container_width=True)

    st.subheader("Suggested Migration Order (dependency + complexity)")
    st.dataframe(d["migration_order"], use_container_width=True)

    st.subheader("Risk Assessment")
    st.dataframe(d["risk_assessment"], use_container_width=True)

# --------------------------------------------------------------- Conversion
if st.session_state["discovery"]:
    st.header("2. Conversion Agent")
    st.write("Generates Controller / Razor View / ViewModel / COBOL interop wrapper / behavioral diff.")
    if not st.session_state["conversion"]:
        if st.button("Run Conversion Agent", type="primary"):
            st.session_state["conversion"] = run_conversion(st.session_state["discovery"])
            write_json(os.path.join(RUN_DIR, "conversion.json"), st.session_state["conversion"])
            _write_generated_files(st.session_state["conversion"], RUN_DIR)
            st.rerun()

    if st.session_state["conversion"]:
        for module in st.session_state["conversion"]["modules"]:
            st.subheader("%s -> %s" % (module["form_name"], module["cobol_program"]))
            badge = "LLM-generated" if module["generation_method"] == "llm" else "template fallback (no LLM key configured)"
            st.caption("Generation method: %s" % badge)
            tabs = st.tabs(["Controller", "Razor View", "ViewModel", "COBOL Interop", "Behavioral Diff"])
            with tabs[0]:
                st.code(module["controller_cs"], language="csharp")
            with tabs[1]:
                st.code(module["view_cshtml"], language="html")
            with tabs[2]:
                st.code(module["viewmodel_cs"], language="csharp")
            with tabs[3]:
                st.code(module["interop_cs"], language="csharp")
            with tabs[4]:
                st.markdown(module["behavioral_diff_md"])

        # --------------------------------------------------- Human checkpoint
        st.subheader("Human-in-the-loop checkpoint")
        st.info("Review the generated code above before it proceeds to Validation.")
        if not st.session_state["approved"]:
            c1, c2 = st.columns([1, 2])
            with c1:
                if st.button("✅ Approve & Continue", type="primary"):
                    st.session_state["approved"] = True
                    st.rerun()
            with c2:
                feedback = st.text_input("Reject with feedback (regenerates Conversion output)", key="feedback_input")
                if st.button("↻ Reject & Regenerate"):
                    st.session_state["conversion"] = run_conversion(st.session_state["discovery"], feedback=feedback or None)
                    write_json(os.path.join(RUN_DIR, "conversion.json"), st.session_state["conversion"])
                    _write_generated_files(st.session_state["conversion"], RUN_DIR)
                    st.rerun()
        else:
            st.success("Approved by reviewer. Proceeding to Validation.")

# -------------------------------------------------------------- Validation
if st.session_state["approved"] and st.session_state["conversion"]:
    st.header("3. Validation Agent")
    st.write("Rule-based COPYBOOK/type checks, edge-case coverage, confidence scoring, generated xUnit tests.")
    if not st.session_state["validation"]:
        if st.button("Run Validation Agent", type="primary"):
            st.session_state["validation"] = run_validation(st.session_state["discovery"], st.session_state["conversion"])
            write_json(os.path.join(RUN_DIR, "validation.json"), st.session_state["validation"])
            st.rerun()

    if st.session_state["validation"]:
        for v_mod in st.session_state["validation"]["modules"]:
            st.subheader("%s — status: %s" % (v_mod["form_name"], v_mod["status"].upper()))
            st.dataframe(v_mod["field_checks"], use_container_width=True)
            st.write("**Confidence scores**")
            st.dataframe([v_mod["confidence_scores"]], use_container_width=True)
            if v_mod["edge_case_warnings"]:
                for w in v_mod["edge_case_warnings"]:
                    st.warning(w)
            with st.expander("Generated xUnit test"):
                st.code(v_mod["generated_tests_csharp"], language="csharp")

# ------------------------------------------------------------------ Report
if st.session_state["validation"]:
    st.header("4. Report Agent")
    if not st.session_state["report"]:
        if st.button("Generate Report", type="primary"):
            st.session_state["report"] = run_report(
                st.session_state["discovery"], st.session_state["conversion"], st.session_state["validation"]
            )
            write_json(os.path.join(RUN_DIR, "status.json"), st.session_state["report"]["status"])
            with open(os.path.join(RUN_DIR, "migration_report.md"), "w", encoding="utf-8") as f:
                f.write(st.session_state["report"]["markdown"])
            st.rerun()

    if st.session_state["report"]:
        st.markdown(st.session_state["report"]["markdown"])
        st.download_button(
            "Download migration_report.md",
            st.session_state["report"]["markdown"],
            file_name="migration_report.md",
        )
