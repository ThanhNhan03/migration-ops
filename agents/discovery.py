"""Discovery Agent — Track 1.

Deterministic parsing (no LLM) of VB forms, COBOL programs and copybooks,
producing a structured discovery.json: forms/controls/events, COBOL
paragraph/dependency graph, VB->COBOL mapping, copybook field docs,
complexity metrics, migration order suggestion, risk assessment and a
duplicate-logic scan.
"""
import glob
import os
import re

from agents.common import (
    SAMPLE_DIR,
    count_loc,
    cyclomatic_complexity,
    map_pic_to_dotnet,
    read_file,
)

CONTROL_RE = re.compile(r"Begin VB\.(\w+)\s+(\w+)\s*$", re.MULTILINE)
FORM_NAME_RE = re.compile(r'Attribute VB_Name\s*=\s*"([^"]+)"')
CAPTION_RE = re.compile(r'Caption\s*=\s*"([^"]*)"')
EVENT_RE = re.compile(
    r"Private Sub (\w+)_(\w+)\(\)(.*?)End Sub", re.DOTALL | re.IGNORECASE
)
CALL_COBOL_RE = re.compile(r"CallCobol([A-Za-z0-9_]+)")

PARAGRAPH_RE = re.compile(r"^\s{0,11}([A-Z0-9][A-Z0-9-]*)\.\s*$", re.MULTILINE)
PERFORM_RE = re.compile(r"\bPERFORM\s+([A-Z0-9][A-Z0-9-]*)", re.IGNORECASE)
CALL_RE = re.compile(r"CALL\s+'([A-Z0-9-]+)'", re.IGNORECASE)
PROGRAM_ID_RE = re.compile(r"PROGRAM-ID\.\s*([A-Z0-9-]+)", re.IGNORECASE)
DIVISION_RE = re.compile(r"^\s*[A-Z-]+\s+DIVISION\.\s*$", re.MULTILINE | re.IGNORECASE)

FIELD_RE = re.compile(
    r"^\s*(\d{2})\s+([A-Z0-9-]+)"
    r"(?:\s+REDEFINES\s+([A-Z0-9-]+))?"
    r"\s+PIC\s+([S9XV\(\)0-9]+)"
    r"(?:\s+(COMP-3|COMPUTATIONAL-3|COMP|BINARY))?"
    r"\s*\.",
    re.MULTILINE | re.IGNORECASE,
)
CONDITION_RE = re.compile(
    r"^\s*88\s+([A-Z0-9-]+)\s+VALUE\s+'?([^'\.\s]+)'?\s*\.",
    re.MULTILINE | re.IGNORECASE,
)


def parse_vb_form(path):
    text = read_file(path)
    name_match = FORM_NAME_RE.search(text)
    form_name = name_match.group(1) if name_match else os.path.basename(path)

    controls = []
    for m in CONTROL_RE.finditer(text):
        ctrl_type, ctrl_name = m.group(1), m.group(2)
        window = text[m.end(): m.end() + 400]
        caption_match = CAPTION_RE.search(window)
        controls.append(
            {
                "name": ctrl_name,
                "type": ctrl_type,
                "caption": caption_match.group(1) if caption_match else None,
            }
        )

    events = []
    for m in EVENT_RE.finditer(text):
        control, event_name, body = m.group(1), m.group(2), m.group(3)
        cobol_calls = sorted(set(CALL_COBOL_RE.findall(body)))
        events.append(
            {
                "name": "%s_%s" % (control, event_name),
                "control": control,
                "event": event_name,
                "loc": len([l for l in body.splitlines() if l.strip()]),
                "calls_cobol": cobol_calls,
            }
        )

    return {
        "file": os.path.relpath(path, SAMPLE_DIR),
        "form_name": form_name,
        "controls": controls,
        "events": events,
        "loc": count_loc(text),
    }


def parse_cobol(path):
    text = read_file(path)
    program_match = PROGRAM_ID_RE.search(text)
    program_id = program_match.group(1) if program_match else os.path.basename(path)

    # Only look inside PROCEDURE DIVISION for paragraph headers.
    proc_idx = text.upper().find("PROCEDURE DIVISION")
    body_text = text[proc_idx:] if proc_idx != -1 else text

    headers = list(PARAGRAPH_RE.finditer(body_text))
    reserved = {"PROCEDURE", "DIVISION", "GOBACK", "STOP", "EXIT", "CONTINUE"}
    paragraphs = []
    for i, h in enumerate(headers):
        name = h.group(1)
        if (
            name.upper() in reserved
            or name.upper().startswith("END-")
            or DIVISION_RE.match(h.group(0))
        ):
            continue
        start = h.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(body_text)
        para_body = body_text[start:end]
        paragraphs.append(
            {
                "name": name,
                "performs": sorted(set(p.upper() for p in PERFORM_RE.findall(para_body))),
                "calls_external": sorted(set(c.upper() for c in CALL_RE.findall(para_body))),
                "loc": len([l for l in para_body.splitlines() if l.strip()]),
            }
        )

    calls_external = sorted(set(c.upper() for c in CALL_RE.findall(text)))

    return {
        "file": os.path.relpath(path, SAMPLE_DIR),
        "program_id": program_id,
        "paragraphs": paragraphs,
        "calls_external": calls_external,
        "loc": count_loc(text),
        "cyclomatic_complexity": cyclomatic_complexity(text),
        "dependency_count": len(calls_external),
    }


def parse_copybook(path):
    text = read_file(path)
    events = []
    for m in FIELD_RE.finditer(text):
        events.append(("field", m.start(), m))
    for m in CONDITION_RE.finditer(text):
        events.append(("condition", m.start(), m))
    events.sort(key=lambda e: e[1])

    fields = []
    for kind, _, m in events:
        if kind == "field":
            level, name, redefines, pic, comp = m.groups()
            mapping = map_pic_to_dotnet(name, pic, comp)
            fields.append(
                {
                    "level": int(level),
                    "name": name,
                    "pic": pic,
                    "usage": comp,
                    "redefines": redefines,
                    "condition_names": [],
                    **mapping,
                }
            )
        else:
            cond_name, value = m.groups()
            if fields:
                fields[-1]["condition_names"].append({"name": cond_name, "value": value})

    return {
        "file": os.path.relpath(path, SAMPLE_DIR),
        "record_name": _first_01_level(text),
        "fields": fields,
    }


def _first_01_level(text):
    m = re.search(r"^\s*01\s+([A-Z0-9-]+)\.", text, re.MULTILINE | re.IGNORECASE)
    return m.group(1) if m else None


def build_mapping(vb_forms, cobol_programs):
    program_ids = {p["program_id"].upper(): p["program_id"] for p in cobol_programs}
    mapping = []
    for form in vb_forms:
        for event in form["events"]:
            for called in event["calls_cobol"]:
                target = program_ids.get(called.upper())
                confidence = "high" if target else "medium"
                mapping.append(
                    {
                        "vb_form": form["form_name"],
                        "vb_event": event["name"],
                        "cobol_program": target or called,
                        "confidence": confidence,
                    }
                )
    return mapping


def build_migration_order(vb_forms, cobol_programs, mapping):
    """Topological sort (dependencies first), ties broken by ascending complexity."""
    complexity = {p["program_id"]: p["cyclomatic_complexity"] for p in cobol_programs}
    edges = {}  # node -> set of nodes it depends on
    nodes = set()

    for p in cobol_programs:
        nodes.add(p["program_id"])
        edges.setdefault(p["program_id"], set())
        for dep in p["calls_external"]:
            edges[p["program_id"]].add(dep)
            nodes.add(dep)

    for form in vb_forms:
        node = "UI:%s" % form["form_name"]
        nodes.add(node)
        edges.setdefault(node, set())
        complexity[node] = len(form["controls"]) + len(form["events"])

    for m in mapping:
        node = "UI:%s" % m["vb_form"]
        edges[node].add(m["cobol_program"])

    order = []
    remaining = set(nodes)
    while remaining:
        ready = [n for n in remaining if not (edges.get(n, set()) & remaining)]
        if not ready:
            # cyclic or unresolved dependency - break by dumping the rest sorted
            ready = list(remaining)
        ready.sort(key=lambda n: (complexity.get(n, 0), n))
        for n in ready:
            order.append(
                {
                    "module": n,
                    "complexity": complexity.get(n, 0),
                    "depends_on": sorted(edges.get(n, set())),
                }
            )
            remaining.discard(n)
    return order


def assess_risk(cobol_programs, copybooks):
    risky_field_names_by_copybook = {}
    for cb in copybooks:
        flags = []
        for f in cb["fields"]:
            if f.get("usage") in ("COMP-3", "COMPUTATIONAL-3"):
                flags.append("%s uses COMP-3 packed decimal" % f["name"])
            if f.get("redefines"):
                flags.append("%s REDEFINES %s" % (f["name"], f["redefines"]))
            if f.get("condition_names"):
                flags.append("%s has 88-level condition names" % f["name"])
        risky_field_names_by_copybook[cb["file"]] = flags

    risk_rows = []
    for p in cobol_programs:
        edge_case_count = sum(len(v) for v in risky_field_names_by_copybook.values())
        score = p["cyclomatic_complexity"] + p["dependency_count"] * 2 + (edge_case_count if p is cobol_programs[0] else 0)
        level = "Low"
        if score > 10:
            level = "High"
        elif score > 5:
            level = "Medium"
        risk_rows.append(
            {
                "program_id": p["program_id"],
                "risk_score": score,
                "risk_level": level,
                "reasons": [
                    "cyclomatic complexity=%d" % p["cyclomatic_complexity"],
                    "external dependencies=%d" % p["dependency_count"],
                ],
            }
        )
    return risk_rows, risky_field_names_by_copybook


def find_duplicate_logic(cobol_programs):
    """Naive duplicate-paragraph scan: normalize body token sets and compare."""
    seen = []
    duplicates = []
    for p in cobol_programs:
        for para in p["paragraphs"]:
            key = frozenset(para["performs"]) | frozenset(para["calls_external"])
            if not key:
                continue
            for other_program, other_para, other_key in seen:
                if key == other_key and other_program != p["program_id"]:
                    duplicates.append(
                        {
                            "a": "%s.%s" % (other_program, other_para),
                            "b": "%s.%s" % (p["program_id"], para["name"]),
                            "reason": "identical PERFORM/CALL fingerprint",
                        }
                    )
            seen.append((p["program_id"], para["name"], key))
    return duplicates


def run_discovery():
    vb_files = sorted(glob.glob(os.path.join(SAMPLE_DIR, "vb", "*.frm")))
    cobol_files = sorted(glob.glob(os.path.join(SAMPLE_DIR, "cobol", "*.cbl")))
    copybook_files = sorted(glob.glob(os.path.join(SAMPLE_DIR, "copybook", "*.cpy")))

    vb_forms = [parse_vb_form(p) for p in vb_files]
    cobol_programs = [parse_cobol(p) for p in cobol_files]
    copybooks = [parse_copybook(p) for p in copybook_files]

    mapping = build_mapping(vb_forms, cobol_programs)
    migration_order = build_migration_order(vb_forms, cobol_programs, mapping)
    risk_assessment, risk_flags_by_copybook = assess_risk(cobol_programs, copybooks)
    duplicates = find_duplicate_logic(cobol_programs)

    return {
        "vb_forms": vb_forms,
        "cobol_programs": cobol_programs,
        "copybooks": copybooks,
        "vb_to_cobol_mapping": mapping,
        "migration_order": migration_order,
        "risk_assessment": risk_assessment,
        "copybook_edge_case_flags": risk_flags_by_copybook,
        "duplicate_logic_candidates": duplicates,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_discovery(), indent=2))
