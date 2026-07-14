"""Report Agent — aggregates Discovery + Conversion + Validation into a
developer-facing markdown report and a dashboard status.json.
"""


def _avg(values):
    values = list(values)
    return round(sum(values) / len(values), 1) if values else 0.0


def build_status(discovery, conversion, validation):
    modules = []
    failures = 0
    warnings = 0
    for v_mod in validation["modules"]:
        conf_avg = _avg(v_mod["confidence_scores"].values())
        warn_count = len(v_mod["edge_case_warnings"])
        warnings += warn_count
        if v_mod["status"] == "failed":
            failures += 1
        modules.append(
            {
                "form_name": v_mod["form_name"],
                "cobol_program": v_mod["cobol_program"],
                "status": v_mod["status"],
                "confidence_avg": conf_avg,
                "warnings_count": warn_count,
            }
        )

    return {
        "modules_processed": len(validation["modules"]),
        "success_rate": validation["success_rate"],
        "failures": failures,
        "warnings": warnings,
        "modules": modules,
        "migration_order": discovery["migration_order"],
        "risk_assessment": discovery["risk_assessment"],
        "duplicate_logic_candidates": discovery["duplicate_logic_candidates"],
    }


def build_markdown_report(discovery, conversion, validation, status):
    lines = []
    lines.append("# MigrationOps Report")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append("| Modules processed | %d |" % status["modules_processed"])
    lines.append("| Success rate | %.0f%% |" % (status["success_rate"] * 100))
    lines.append("| Failures | %d |" % status["failures"])
    lines.append("| Warnings | %d |" % status["warnings"])
    lines.append("")

    lines.append("## Discovery")
    lines.append("")
    lines.append("### VB Forms")
    for form in discovery["vb_forms"]:
        lines.append(
            "- **%s** - %d controls, %d events, %d LOC"
            % (form["form_name"], len(form["controls"]), len(form["events"]), form["loc"])
        )
    lines.append("")
    lines.append("### COBOL Programs")
    for p in discovery["cobol_programs"]:
        lines.append(
            "- **%s** - %d paragraphs, cyclomatic complexity %d, %d LOC, depends on %s"
            % (
                p["program_id"],
                len(p["paragraphs"]),
                p["cyclomatic_complexity"],
                p["loc"],
                p["calls_external"] or "(none)",
            )
        )
    lines.append("")
    lines.append("### VB -> COBOL Mapping")
    for m in discovery["vb_to_cobol_mapping"]:
        lines.append(
            "- `%s.%s` -> `%s` (confidence: %s)" % (m["vb_form"], m["vb_event"], m["cobol_program"], m["confidence"])
        )
    lines.append("")
    lines.append("### Suggested Migration Order")
    for i, step in enumerate(discovery["migration_order"], 1):
        deps = ", ".join(step["depends_on"]) or "(none)"
        lines.append("%d. `%s` (complexity=%d, depends on: %s)" % (i, step["module"], step["complexity"], deps))
    lines.append("")
    lines.append("### Risk Assessment")
    for r in discovery["risk_assessment"]:
        lines.append("- **%s**: %s risk (score=%d) - %s" % (r["program_id"], r["risk_level"], r["risk_score"], "; ".join(r["reasons"])))
    lines.append("")
    if discovery["duplicate_logic_candidates"]:
        lines.append("### Duplicate Business Logic Candidates")
        for d in discovery["duplicate_logic_candidates"]:
            lines.append("- `%s` <-> `%s`: %s" % (d["a"], d["b"], d["reason"]))
    else:
        lines.append("### Duplicate Business Logic Candidates")
        lines.append("- none detected")
    lines.append("")

    lines.append("## Conversion + Validation")
    for v_mod in validation["modules"]:
        lines.append("")
        lines.append("### %s -> %s" % (v_mod["form_name"], v_mod["cobol_program"]))
        lines.append("Status: **%s**" % v_mod["status"])
        lines.append("")
        lines.append("| Artifact | Confidence |")
        lines.append("|---|---|")
        for artifact, score in v_mod["confidence_scores"].items():
            lines.append("| %s | %d%% |" % (artifact, score))
        lines.append("")
        if v_mod["field_mismatches"]:
            lines.append("**Field mismatches:**")
            for fm in v_mod["field_mismatches"]:
                lines.append("- `%s` expected %s, found %s" % (fm["field"], fm["expected_type"], fm["actual_type"]))
        if v_mod["edge_case_warnings"]:
            lines.append("**Warnings:**")
            for w in v_mod["edge_case_warnings"]:
                lines.append("- %s" % w)

    return "\n".join(lines)


def run_report(discovery, conversion, validation):
    status = build_status(discovery, conversion, validation)
    markdown = build_markdown_report(discovery, conversion, validation, status)
    return {"status": status, "markdown": markdown}


if __name__ == "__main__":
    from agents.discovery import run_discovery
    from agents.conversion import run_conversion
    from agents.validation import run_validation

    d = run_discovery()
    c = run_conversion(d)
    v = run_validation(d, c)
    r = run_report(d, c, v)
    print(r["markdown"])
