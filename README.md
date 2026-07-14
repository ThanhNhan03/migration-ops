# MigrationOps — Harness-Driven Migration MVP

AI-agent pipeline that automates the VB4 + COBOL → ASP.NET MVC migration
pattern described in `requirment-hackathon.md`. This MVP implements the
**Hybrid approach (C)**: deterministic parsers feed structured facts to an
LLM code generator, a rule-based validator checks the result, and a human
reviews before the pipeline continues.

It covers a thin, real, end-to-end slice of all four competition tracks
(Discovery, Conversion, Validation, Orchestrator) on one sample module,
rather than a deep build of a single track.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env        # optional — see "LLM vs fallback" below
streamlit run app.py
```

Or run the whole pipeline headless (used for the evaluation sheet):

```bash
python orchestrator.py
```

### LLM vs. template fallback

Set `ANTHROPIC_API_KEY` in `.env` to have the Conversion Agent call Claude
(`CONVERSION_MODEL`, default `claude-sonnet-5`) for code generation. **Without
a key, the pipeline still runs completely** — `agents/conversion.py` falls
back to a deterministic template generator built from the same structured
Discovery data, so the demo never breaks on a flaky network or missing
credentials. The dashboard and report both label which path produced each
module (`llm` vs `template_fallback`), and the Validation Agent's confidence
scoring is aware of the difference (template output scores lower, honestly).

Sample/synthetic data only — nothing here is real client source, so it's
safe to send to a public LLM API.

## Architecture

```
sample_data/{vb,cobol,copybook}
        │
        ▼
Discovery Agent   (agents/discovery.py)   — regex-based parsers, no LLM
        │  discovery.json
        ▼
Conversion Agent  (agents/conversion.py)  — LLM (or template fallback)
        │  conversion.json + generated/<form>/*.cs *.cshtml *.md
        ▼
  ── Human checkpoint (Streamlit: Approve / Reject+feedback) ──
        │
        ▼
Validation Agent  (agents/validation.py)  — rule-based checks, no LLM
        │  validation.json
        ▼
Report Agent      (agents/report.py)      — aggregates everything
        │  status.json + migration_report.md
        ▼
Streamlit Dashboard (app.py)
```

- **Communication pattern**: filesystem shared state. Every stage reads the
  previous stage's output and writes its own JSON to `output/latest/`
  (`orchestrator.py` for headless runs, `app.py` for the interactive demo —
  same functions underneath).
- **Dedicated agents**: one module per stage (`agents/discovery.py`,
  `conversion.py`, `validation.py`, `report.py`), each independently runnable
  (`python -m agents.discovery`, etc.) and independently testable.
- **Human-in-the-loop**: the dashboard pauses between Conversion and
  Validation. A reviewer can **Approve & Continue**, or **Reject with
  feedback**, which re-runs the Conversion Agent with that feedback appended
  to the LLM prompt (human feedback loop bonus).

## Design decisions

- **Regex/line-based parsers, not tree-sitter/ANTLR grammars.** Building a
  correct VB4/COBOL grammar in a day isn't realistic; targeted patterns
  (`Begin VB.<Type> <Name>`, `Private Sub X_Y()...End Sub`, COBOL paragraph
  headers, `PIC` clauses) cover everything the required outputs ask for on
  real, non-trivial sample input. Swapping in tree-sitter grammars later is a
  drop-in replacement for `agents/discovery.py`'s parse functions — nothing
  downstream needs to change.
- **One VB form + two COBOL programs + one copybook** as sample input
  (`sample_data/`), not a full project. `CUSTINQ` calls `CUSTVAL`, so the
  dependency graph, migration-order, and risk-assessment logic all have a
  real (if small) graph to operate on instead of a single trivial node.
- **COBOL edge cases are deliberately in the sample data**: `COMP-3` packed
  decimals, a `REDEFINES`, and `88`-level condition names all appear in
  `CUSTREC.cpy` and are explicitly flagged through Discovery → Conversion's
  behavioral diff → Validation's warnings (Real-World Ready bonus).
- **Confidence score per generated block** is a simple, explainable
  heuristic (base score by generation method, penalized per `TODO`/
  `NotImplementedException` found in that artifact) rather than an LLM
  self-rating — cheap, deterministic, and reruns identically.
- **File-based COBOL interop stub**, not a live Micro Focus/GnuCOBOL call —
  the generated `Interop.cs` has a clear `TODO` marking exactly where that
  integration goes. Actually running COBOL wasn't in scope for one day.
- **Streamlit over a custom web app** for the dashboard — fastest path to a
  UI with tables, code viewers, and a real approve/reject gate.

## What's cut (stretch, not attempted)

Batch conversion across a whole project, screenshot comparison, self-healing
/auto-retry, full EBCDIC↔UTF-8 handling, and a multi-agent framework
(CrewAI/AutoGen/Semantic Kernel) in place of the plain pipeline script — the
rules allow "Custom", and a script pipeline was faster to get working
end-to-end than a framework would have been in one day.

## Repo layout

```
agents/            discovery.py, conversion.py, validation.py, report.py, common.py
orchestrator.py     headless CLI pipeline runner
app.py              Streamlit dashboard (interactive demo)
sample_data/         synthetic VB4 form + COBOL programs + copybook
output/latest/       generated artifacts from the last run (gitignored)
EVALUATION.md        recorded run: outputs, accuracy, success rate
```
