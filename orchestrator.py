"""Orchestrator Agent — Track 4.

Runs the full Discovery -> Conversion -> Validation -> Report pipeline
unattended and writes every stage's artifacts to output/latest/ as the
shared state (filesystem-based agent communication). Used both for batch
runs (the evaluation sheet deliverable) and as the engine the Streamlit
dashboard (app.py) drives interactively with a human checkpoint.
"""
import argparse
import os

from agents.common import OUTPUT_DIR, write_json
from agents.discovery import run_discovery
from agents.conversion import run_conversion
from agents.validation import run_validation
from agents.report import run_report

RUN_DIR = os.path.join(OUTPUT_DIR, "latest")


def run_pipeline(feedback=None, run_dir=RUN_DIR):
    discovery = run_discovery()
    write_json(os.path.join(run_dir, "discovery.json"), discovery)

    conversion = run_conversion(discovery, feedback=feedback)
    write_json(os.path.join(run_dir, "conversion.json"), conversion)
    _write_generated_files(conversion, run_dir)

    validation = run_validation(discovery, conversion)
    write_json(os.path.join(run_dir, "validation.json"), validation)

    report = run_report(discovery, conversion, validation)
    write_json(os.path.join(run_dir, "status.json"), report["status"])
    with open(os.path.join(run_dir, "migration_report.md"), "w", encoding="utf-8") as f:
        f.write(report["markdown"])

    return {
        "discovery": discovery,
        "conversion": conversion,
        "validation": validation,
        "report": report,
    }


def _write_generated_files(conversion, run_dir):
    for module in conversion["modules"]:
        module_dir = os.path.join(run_dir, "generated", module["form_name"])
        os.makedirs(module_dir, exist_ok=True)
        files = {
            "Controller.cs": module["controller_cs"],
            "View.cshtml": module["view_cshtml"],
            "ViewModel.cs": module["viewmodel_cs"],
            "Interop.cs": module["interop_cs"],
            "BehavioralDiff.md": module["behavioral_diff_md"],
        }
        for name, content in files.items():
            with open(os.path.join(module_dir, name), "w", encoding="utf-8") as f:
                f.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the MigrationOps pipeline end-to-end.")
    parser.parse_args()

    result = run_pipeline()
    status = result["report"]["status"]
    print("Modules processed: %d" % status["modules_processed"])
    print("Success rate: %.0f%%" % (status["success_rate"] * 100))
    print("Failures: %d" % status["failures"])
    print("Warnings: %d" % status["warnings"])
    print("Artifacts written to: %s" % RUN_DIR)
