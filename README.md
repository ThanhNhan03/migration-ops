# MigrationOps — Harness-Driven Migration Desktop App

AI-agent pipeline that automates the VB4 + COBOL → ASP.NET MVC migration
pattern described in `requirment-hackathon.md`. Implements the **Hybrid
approach (C)**: deterministic parsers feed structured facts to an LLM code
generator, a rule-based validator checks the result, and a human reviews
before the pipeline continues — packaged as a React + Electron desktop app
over a local FastAPI backend, with a pluggable choice of LLM provider.

It covers a thin, real, end-to-end slice of all four competition tracks
(Discovery, Conversion, Validation, Orchestrator) on one sample module,
rather than a deep build of a single track.

## Setup

```bash
pip install -r requirements.txt
npm install
cp .env.example .env        # optional — add whichever provider key you want, see below
npm run build                # builds the React UI once into dist/
npm run electron             # launches the desktop app (auto-starts the backend)
```

Or for UI development with hot reload (two terminals):

```bash
npm run backend              # terminal 1 - FastAPI on :8765, --reload
npm run electron:dev         # terminal 2 - loads the Vite dev server in Electron
```

Or run the whole pipeline headless (used for the evaluation sheet, no UI):

```bash
python orchestrator.py
```

### Choosing an LLM provider

The rules allow any provider, so the Conversion Agent isn't locked to one.
`agents/llm_providers.py` supports **Anthropic (Claude), OpenAI (GPT),
Google (Gemini), and Ollama (local, no key needed)** — pick one from the
dropdown in the app, or set the matching key in `.env`:

| Provider | Env var | Notes |
|---|---|---|
| Anthropic | `ANTHROPIC_API_KEY` | default model `claude-sonnet-5` |
| OpenAI | `OPENAI_API_KEY` | default model `gpt-4.1` |
| Gemini | `GEMINI_API_KEY` | default model `gemini-2.5-flash` |
| Ollama | none (`OLLAMA_HOST`, default `http://localhost:11434`) | needs `ollama serve` running locally |

The provider picker shows live availability (key present / Ollama
reachable) before you hit "Run Conversion Agent". **Without any provider
configured, the pipeline still runs completely** — `agents/conversion.py`
falls back to a deterministic template generator built from the same
structured Discovery data, so the demo never breaks on a flaky network or
missing credentials. Every view labels which path produced each artifact
(`llm` + provider/model, vs. `template_fallback`), and the Validation
Agent's confidence scoring reflects the difference honestly.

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
Conversion Agent  (agents/conversion.py)  — LLM (any provider) or template fallback
        │  conversion.json + generated/<form>/*.cs *.cshtml *.md
        ▼
  ── Human checkpoint (Approve / Reject+feedback, in the UI) ──
        │
        ▼
Validation Agent  (agents/validation.py)  — rule-based checks, no LLM
        │  validation.json
        ▼
Report Agent      (agents/report.py)      — aggregates everything
        │  status.json + migration_report.md
        ▼
FastAPI backend (backend/main.py)  ⇄  React UI (src/)  ⇄  Electron shell (electron/)
```

- **Desktop app, not a sample script**: `electron/main.js` spawns the FastAPI
  backend as a child process, waits for `/api/health`, then loads the React
  UI (`dist/index.html` in production, the Vite dev server in
  `electron:dev`). The React UI is a real visual pipeline dashboard — stage
  stepper, live metrics, a dependency graph (SVG, not just a table),
  syntax-highlighted code viewers per generated artifact, confidence meters,
  and a provider/model picker — not the raw JSON or generated files.
- **Communication pattern**: the backend holds the current run's stage
  results in memory and exposes each stage as a REST endpoint
  (`POST /api/discovery`, `/api/conversion`, `/api/validation`,
  `/api/report`); it also mirrors every stage's output to `output/latest/`
  so `orchestrator.py` and the evaluation sheet stay consistent with
  whatever the desktop app last produced.
- **Dedicated agents**: one module per stage (`agents/discovery.py`,
  `conversion.py`, `validation.py`, `report.py`), each independently runnable
  (`python -m agents.discovery`, etc.) and independently testable, untouched
  by the move from the earlier Streamlit prototype to the React/Electron app.
- **Human-in-the-loop**: the UI pauses between Conversion and Validation. A
  reviewer can **Approve & Continue**, or **Reject with feedback**, which
  re-runs the Conversion Agent with that feedback appended to the LLM prompt
  (human feedback loop bonus).

## Design decisions

- **Electron + React over a browser-only app** because the brief asked for
  a desktop application; **FastAPI backend kept separate from the Electron
  main process** so the same agent code also runs headless
  (`orchestrator.py`) for the evaluation sheet, and so the UI can be
  iterated on on its own via `npm run dev` without relaunching Electron.
- **Provider-agnostic LLM layer** (`agents/llm_providers.py`) instead of a
  Claude-only integration — the hackathon rules explicitly allow any
  provider, and judges/users may not have an Anthropic key on hand. Each
  provider function returns `(text, error)`; a missing key or unreachable
  Ollama server degrades to the template fallback with the reason shown in
  the UI, never a silent failure.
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
  behavioral diff → Validation's warnings (Real-World Ready bonus) — and
  called out visually in the Discovery table as pills.
- **Confidence score per generated block** is a simple, explainable
  heuristic (base score by generation method, penalized per `TODO`/
  `NotImplementedException` found in that artifact) rather than an LLM
  self-rating — cheap, deterministic, and reruns identically.
- **File-based COBOL interop stub**, not a live Micro Focus/GnuCOBOL call —
  the generated `Interop.cs` has a clear `TODO` marking exactly where that
  integration goes. Actually running COBOL wasn't in scope for one day.

## What's cut (stretch, not attempted)

Batch conversion across a whole project, screenshot comparison, self-healing
/auto-retry, full EBCDIC↔UTF-8 handling, a packaged installer
(electron-builder), and a multi-agent framework (CrewAI/AutoGen/Semantic
Kernel) in place of the plain pipeline script — the rules allow "Custom",
and a script pipeline was faster to get working end-to-end than a framework
would have been in one day.

## Repo layout

```
agents/              discovery.py, conversion.py, validation.py, report.py,
                     llm_providers.py, common.py — the pipeline, UI-agnostic
backend/main.py       FastAPI REST wrapper around agents/
src/                  React UI (components/, api.js, App.jsx, styles.css)
electron/             main.js (spawns backend, opens the window), preload.js
orchestrator.py       headless CLI pipeline runner (no UI)
sample_data/          synthetic VB4 form + COBOL programs + copybook
output/latest/        generated artifacts from the last run (gitignored)
EVALUATION.md         recorded run: outputs, accuracy, success rate
```
