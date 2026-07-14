"""Conversion Agent — Track 2.

For every VB form mapped to a COBOL program, generate:
  - an ASP.NET MVC Controller (actions per VB event)
  - a Razor View (mirrors the VB form's controls)
  - a ViewModel/DTO (typed from the copybook fields)
  - a file-based COBOL interop wrapper stub
  - a behavioral difference report (markdown)

Uses Claude when ANTHROPIC_API_KEY is configured; otherwise falls back to a
deterministic template generator so the pipeline always produces real,
runnable output instead of failing the demo.
"""
import os
import re

SECTION_MARKERS = ["CONTROLLER", "VIEW", "VIEWMODEL", "INTEROP", "DIFF"]
MODEL_NAME = os.environ.get("CONVERSION_MODEL", "claude-sonnet-5")


def _dotnet_prop_type(field):
    t = field["dotnet_type"]
    if t == "decimal":
        return "decimal"
    if t == "DateTime":
        return "DateTime"
    if t == "int":
        return "int"
    if t == "long":
        return "long"
    return "string"


def _build_module_context(form, mapping_row, cobol_programs, copybooks):
    program_id = mapping_row["cobol_program"] if mapping_row else None
    program = next((p for p in cobol_programs if p["program_id"] == program_id), None)
    copybook = copybooks[0] if copybooks else None
    return {
        "form": form,
        "program": program,
        "copybook": copybook,
        "event_name": mapping_row["vb_event"] if mapping_row else None,
    }


def _prompt_for_module(ctx):
    form = ctx["form"]
    program = ctx["program"]
    copybook = ctx["copybook"]

    controls_desc = "\n".join(
        "  - %s (%s)%s" % (c["name"], c["type"], (' caption="%s"' % c["caption"]) if c["caption"] else "")
        for c in form["controls"]
    )
    events_desc = "\n".join(
        "  - %s (control=%s, event=%s, calls_cobol=%s)"
        % (e["name"], e["control"], e["event"], e["calls_cobol"])
        for e in form["events"]
    )
    fields_desc = "\n".join(
        "  - %s: PIC %s%s -> %s (size=%s, precision=%s, scale=%s) notes=%s"
        % (
            f["name"],
            f["pic"],
            (" %s" % f["usage"]) if f.get("usage") else "",
            f["dotnet_type"],
            f["size"],
            f["precision"],
            f["scale"],
            f["notes"],
        )
        for f in (copybook["fields"] if copybook else [])
    )
    paragraphs_desc = "\n".join(
        "  - %s (performs=%s, calls_external=%s)"
        % (p["name"], p["performs"], p["calls_external"])
        for p in (program["paragraphs"] if program else [])
    )

    return """You are a senior .NET engineer migrating a legacy VB4 + COBOL screen to ASP.NET MVC.
COBOL business logic (%s) stays UNCHANGED - you are only building the MVC layer plus a
file-based interop wrapper that calls into it. Produce real, compilable-looking C#/Razor,
not pseudocode.

VB FORM: %s
Controls:
%s

Events:
%s

COBOL PROGRAM: %s
Paragraphs:
%s

COPYBOOK FIELDS (source of the ViewModel/DTO):
%s

Return exactly five sections, each starting on its own line with the marker shown
(three equal signs, name, three equal signs), and nothing before the first marker:

===CONTROLLER===
<full C# MVC controller class>
===VIEW===
<full Razor .cshtml view>
===VIEWMODEL===
<full C# ViewModel/DTO class, property types matching the copybook mapping above>
===INTEROP===
<full C# file-based COBOL interop wrapper class with a clear TODO where the real
Micro Focus/GnuCOBOL runtime call would go>
===DIFF===
<markdown behavioral difference report: changed behaviors, breaking changes,
unsupported features, and explicit call-outs for any COMP-3, REDEFINES or
88-level fields from the copybook above>
""" % (
        program["program_id"] if program else "UNKNOWN",
        form["form_name"],
        controls_desc or "  (none)",
        events_desc or "  (none)",
        program["program_id"] if program else "UNKNOWN",
        paragraphs_desc or "  (none)",
        fields_desc or "  (none)",
    )


def _parse_sections(text):
    pattern = re.compile(r"^===(%s)===\s*$" % "|".join(SECTION_MARKERS), re.MULTILINE)
    matches = list(pattern.finditer(text))
    if not matches:
        return None
    sections = {}
    for i, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    if not all(k in sections for k in SECTION_MARKERS):
        return None
    return sections


def _call_llm(prompt):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None, "no ANTHROPIC_API_KEY set"
    try:
        import anthropic
    except ImportError:
        return None, "anthropic package not installed"
    try:
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=MODEL_NAME,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
        return text, None
    except Exception as exc:  # noqa: BLE001 - surfaced to the dashboard, not swallowed
        return None, str(exc)


def _template_fallback(ctx):
    """Deterministic scaffold used when no LLM is configured or the call fails."""
    form = ctx["form"]
    program = ctx["program"]
    copybook = ctx["copybook"]
    form_name = form["form_name"]
    controller_name = form_name.replace("frm", "") or form_name
    program_id = program["program_id"] if program else "UNKNOWN"

    action_methods = []
    for e in form["events"]:
        if e["event"].lower() == "load":
            continue
        action_methods.append(
            """
        [HttpPost]
        public IActionResult %s(%sViewModel model)
        {
            // TODO: port VB event '%s' body - originally called COBOL %s
            var result = _interop.Invoke(model);
            return View("Index", result);
        }"""
            % (e["control"], controller_name, e["name"], e["calls_cobol"] or "n/a")
        )

    controller = """using Microsoft.AspNetCore.Mvc;

namespace MigrationOps.Controllers
{
    public class %sController : Controller
    {
        private readonly %sCobolInterop _interop;

        public %sController(%sCobolInterop interop)
        {
            _interop = interop;
        }

        [HttpGet]
        public IActionResult Index()
        {
            return View(new %sViewModel());
        }
%s
    }
}
""" % (
        controller_name,
        controller_name,
        controller_name,
        controller_name,
        controller_name,
        "\n".join(action_methods) if action_methods else "        // no non-load events found",
    )

    control_rows = "\n".join(
        '        <div class="form-group"><label>%s</label> <input asp-for="%s" class="form-control" /></div>'
        % (c["caption"] or c["name"], c["name"])
        for c in form["controls"]
        if c["type"] in ("TextBox",)
    )
    buttons = "\n".join(
        '        <button type="submit" asp-action="%s">%s</button>'
        % (c["name"], c["caption"] or c["name"])
        for c in form["controls"]
        if c["type"] == "CommandButton"
    )
    view = """@model MigrationOps.Models.%sViewModel
@{
    ViewData["Title"] = "%s";
}
<h2>%s</h2>
<form method="post">
%s
%s
</form>
""" % (controller_name, form["form_name"], form["form_name"], control_rows, buttons)

    props = []
    for f in (copybook["fields"] if copybook else []):
        props.append("        public %s %s { get; set; }" % (_dotnet_prop_type(f), _to_pascal(f["name"])))
    viewmodel = """using System;

namespace MigrationOps.Models
{
    public class %sViewModel
    {
%s
    }
}
""" % (controller_name, "\n".join(props) if props else "        // no copybook fields found")

    interop = """namespace MigrationOps.Interop
{
    // File-based interop wrapper for COBOL program %s.
    // Business logic in %s is NOT modified - this class only marshals
    // request/response data across the boundary.
    public class %sCobolInterop
    {
        public %sViewModel Invoke(%sViewModel request)
        {
            // TODO: serialize `request` to the fixed-width record expected by %s,
            // write it to the interop exchange file/queue, invoke the COBOL runtime
            // (Micro Focus / GnuCOBOL), then read back and deserialize the response.
            throw new System.NotImplementedException("Wire up the real COBOL call here.");
        }
    }
}
""" % (program_id, program_id, controller_name, controller_name, controller_name, program_id)

    diff_lines = [
        "# Behavioral Difference Report: %s -> %s" % (form["form_name"], controller_name),
        "",
        "- **Unchanged**: COBOL program `%s` business logic is untouched; only the presentation/interop layer is new."
        % program_id,
        "- **Changed**: VB modal, event-driven UI becomes a stateless HTTP request/response cycle - "
        "`Form_Load` initialization must be reproduced in the controller's `Index` GET action.",
    ]
    for f in (copybook["fields"] if copybook else []):
        for note in f.get("notes", []):
            diff_lines.append("- **Edge case** (`%s`): %s" % (f["name"], note))
        if f.get("redefines"):
            diff_lines.append(
                "- **Edge case** (`%s`): REDEFINES `%s` - the two fields share storage; the .NET model "
                "must pick one interpretation explicitly instead of relying on memory layout." % (f["name"], f["redefines"])
            )
        if f.get("condition_names"):
            names = ", ".join(c["name"] for c in f["condition_names"])
            diff_lines.append(
                "- **Edge case** (`%s`): 88-level condition names (%s) should become an enum or bool "
                "property rather than a raw flag string." % (f["name"], names)
            )
    diff = "\n".join(diff_lines)

    return {
        "CONTROLLER": controller,
        "VIEW": view,
        "VIEWMODEL": viewmodel,
        "INTEROP": interop,
        "DIFF": diff,
    }


def _to_pascal(cobol_name):
    return "".join(part.capitalize() for part in cobol_name.split("-"))


def run_conversion(discovery, feedback=None):
    modules = []
    cobol_programs = discovery["cobol_programs"]
    copybooks = discovery["copybooks"]
    mapping = discovery["vb_to_cobol_mapping"]

    for form in discovery["vb_forms"]:
        mapping_row = next((m for m in mapping if m["vb_form"] == form["form_name"]), None)
        ctx = _build_module_context(form, mapping_row, cobol_programs, copybooks)

        prompt = _prompt_for_module(ctx)
        if feedback:
            prompt += "\n\nHuman reviewer feedback from a previous attempt - address this:\n%s\n" % feedback

        raw, error = _call_llm(prompt)
        sections = _parse_sections(raw) if raw else None
        if sections:
            method = "llm"
        else:
            sections = _template_fallback(ctx)
            method = "template_fallback"

        modules.append(
            {
                "form_name": form["form_name"],
                "cobol_program": ctx["program"]["program_id"] if ctx["program"] else None,
                "generation_method": method,
                "generation_error": error if method == "template_fallback" else None,
                "controller_cs": sections["CONTROLLER"],
                "view_cshtml": sections["VIEW"],
                "viewmodel_cs": sections["VIEWMODEL"],
                "interop_cs": sections["INTEROP"],
                "behavioral_diff_md": sections["DIFF"],
            }
        )

    return {"modules": modules}


if __name__ == "__main__":
    import json

    from agents.discovery import run_discovery

    print(json.dumps(run_conversion(run_discovery()), indent=2))
