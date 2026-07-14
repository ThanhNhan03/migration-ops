"""FastAPI backend for the MigrationOps desktop app.

Thin REST wrapper around the existing agents/ pipeline (unchanged agent
logic - only the UI moved from Streamlit to React/Electron). Holds the
current run's stage results in memory (single local user, no DB needed)
and mirrors every stage's output to output/latest/ so `orchestrator.py`
and the evaluation sheet stay consistent with whatever the desktop app
last produced.
"""
import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.common import BASE_DIR, OUTPUT_DIR, write_json
from agents.discovery import run_discovery
from agents.conversion import run_conversion
from agents.validation import run_validation
from agents.report import run_report
from agents import llm_providers

RUN_DIR = os.path.join(OUTPUT_DIR, "latest")


def _load_dotenv():
    path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

app = FastAPI(title="MigrationOps API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATE = {"discovery": None, "conversion": None, "validation": None, "report": None}


class ConversionRequest(BaseModel):
    provider: str = "anthropic"
    model: Optional[str] = None
    feedback: Optional[str] = None


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/providers")
def providers():
    return llm_providers.provider_status()


@app.get("/api/state")
def get_state():
    return STATE


@app.post("/api/reset")
def reset():
    STATE.update({"discovery": None, "conversion": None, "validation": None, "report": None})
    return STATE


@app.post("/api/discovery")
def discovery():
    result = run_discovery()
    STATE["discovery"] = result
    STATE["conversion"] = None
    STATE["validation"] = None
    STATE["report"] = None
    write_json(os.path.join(RUN_DIR, "discovery.json"), result)
    return result


@app.post("/api/conversion")
def conversion(req: ConversionRequest):
    if not STATE["discovery"]:
        raise HTTPException(400, "Run Discovery first")
    result = run_conversion(
        STATE["discovery"], feedback=req.feedback, provider=req.provider, model=req.model
    )
    STATE["conversion"] = result
    STATE["validation"] = None
    STATE["report"] = None
    write_json(os.path.join(RUN_DIR, "conversion.json"), result)
    _write_generated_files(result)
    return result


@app.post("/api/validation")
def validation():
    if not STATE["conversion"]:
        raise HTTPException(400, "Run Conversion first")
    result = run_validation(STATE["discovery"], STATE["conversion"])
    STATE["validation"] = result
    STATE["report"] = None
    write_json(os.path.join(RUN_DIR, "validation.json"), result)
    return result


@app.post("/api/report")
def report():
    if not STATE["validation"]:
        raise HTTPException(400, "Run Validation first")
    result = run_report(STATE["discovery"], STATE["conversion"], STATE["validation"])
    STATE["report"] = result
    write_json(os.path.join(RUN_DIR, "status.json"), result["status"])
    with open(os.path.join(RUN_DIR, "migration_report.md"), "w", encoding="utf-8") as f:
        f.write(result["markdown"])
    return result


def _write_generated_files(conversion_result):
    for module in conversion_result["modules"]:
        module_dir = os.path.join(RUN_DIR, "generated", module["form_name"])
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
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)
