"""Validation Agent — Track 3.

Rule-based (not LLM) checks that the generated ViewModel actually matches the
COPYBOOK field mapping from Discovery, flags COBOL edge cases (COMP-3,
REDEFINES, 88-level) that the Conversion Agent's diff report didn't mention,
assigns a confidence score per generated artifact, and emits a minimal xUnit
regression suite.
"""
import re

from agents.conversion import _to_pascal

PROPERTY_RE = re.compile(r"public\s+([\w<>\[\]]+)\s+(\w+)\s*\{\s*get;\s*set;\s*\}")
TODO_RE = re.compile(r"TODO|NotImplementedException", re.IGNORECASE)


def _check_fields(copybook, viewmodel_cs):
    found = {name: dtype for dtype, name in PROPERTY_RE.findall(viewmodel_cs)}
    checks = []
    for f in copybook["fields"] if copybook else []:
        prop_name = _to_pascal(f["name"])
        actual_type = found.get(prop_name)
        checks.append(
            {
                "field": f["name"],
                "expected_type": f["dotnet_type"],
                "expected_size": f["size"],
                "property_name": prop_name,
                "found_in_viewmodel": actual_type is not None,
                "actual_type": actual_type,
                "match": actual_type == f["dotnet_type"],
            }
        )
    return checks


def _confidence(text, base):
    todo_count = len(TODO_RE.findall(text))
    return max(30, base - todo_count * 15)


def _edge_case_coverage(copybook, diff_md):
    warnings = []
    diff_lower = (diff_md or "").lower()
    for f in copybook["fields"] if copybook else []:
        flagged = f.get("notes") or f.get("redefines") or f.get("condition_names")
        if not flagged:
            continue
        if f["name"].lower() not in diff_lower:
            warnings.append(
                "Edge case on field '%s' (COMP-3/REDEFINES/88-level) is not mentioned in the "
                "behavioral difference report - needs manual review." % f["name"]
            )
    return warnings


def _generate_tests(form, module):
    controller_name = module["cobol_program"] and form["form_name"].replace("frm", "") or form["form_name"].replace("frm", "")
    class_name = controller_name or "Generated"
    lines = [
        "using Xunit;",
        "using MigrationOps.Controllers;",
        "using MigrationOps.Interop;",
        "",
        "namespace MigrationOps.Tests",
        "{",
        "    public class %sControllerTests" % class_name,
        "    {",
        "        [Fact]",
        "        public void Index_ReturnsView()",
        "        {",
        "            var interop = new %sCobolInterop();" % class_name,
        "            var controller = new %sController(interop);" % class_name,
        "            var result = controller.Index();",
        "            Assert.NotNull(result);",
        "        }",
        "    }",
        "}",
        "",
    ]
    return "\n".join(lines)


def run_validation(discovery, conversion):
    copybook = discovery["copybooks"][0] if discovery["copybooks"] else None
    results = []
    total_pass = 0

    for module in conversion["modules"]:
        form = next(f for f in discovery["vb_forms"] if f["form_name"] == module["form_name"])

        field_checks = _check_fields(copybook, module["viewmodel_cs"])
        edge_case_warnings = _edge_case_coverage(copybook, module["behavioral_diff_md"])

        base = 85 if module["generation_method"] == "llm" else 65
        confidence_scores = {
            "controller": _confidence(module["controller_cs"], base),
            "view": _confidence(module["view_cshtml"], base + 10),
            "viewmodel": _confidence(module["viewmodel_cs"], base + 10),
            "interop": _confidence(module["interop_cs"], base - 15),
        }

        field_mismatches = [c for c in field_checks if not c["match"]]
        tests_csharp = _generate_tests(form, module)

        status = "passed"
        if field_mismatches:
            status = "failed"
        elif edge_case_warnings:
            status = "passed_with_warnings"

        if status != "failed":
            total_pass += 1

        results.append(
            {
                "form_name": module["form_name"],
                "cobol_program": module["cobol_program"],
                "status": status,
                "field_checks": field_checks,
                "field_mismatches": field_mismatches,
                "edge_case_warnings": edge_case_warnings,
                "confidence_scores": confidence_scores,
                "generated_tests_csharp": tests_csharp,
            }
        )

    success_rate = (total_pass / len(results)) if results else 0.0
    return {"modules": results, "success_rate": success_rate}


if __name__ == "__main__":
    import json

    from agents.discovery import run_discovery
    from agents.conversion import run_conversion

    d = run_discovery()
    c = run_conversion(d)
    print(json.dumps(run_validation(d, c), indent=2))
