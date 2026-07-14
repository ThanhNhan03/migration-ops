# Harness-Driven Migration
## AI-Powered Legacy Modernization

---

# Background & Problem Statement

## The Real Problem

FHM.Q9 is executing a migration project:

> **VB4 + COBOL → ASP.NET MVC (.NET)**

### Migration Architecture

```text
VB4 UI
    │
    ▼
.NET MVC Layer
    │
    ▼
COBOL Business Logic
```

> COBOL remains unchanged. Only a modern .NET MVC layer is built on top.

This is one of the most common enterprise modernization patterns:

- Business logic is too valuable to rewrite.
- Rewriting COBOL is expensive and risky.
- Clients prefer UI modernization and integration while preserving proven business rules.

---

# Why AI Agents?

Every migration project follows nearly the same repetitive workflow.

| Stage | Manual Effort | AI Agent Capability |
|---------|--------------|--------------------|
| Read & understand VB Forms | 2–4 weeks | ✅ Parse AST, extract controls & bindings |
| Map VB events → .NET actions | 3–6 weeks | ✅ Pattern matching + code generation |
| Build COBOL Interop layer | 2–4 weeks | ✅ Analyze COPYBOOK + generate wrapper |
| Generate MVC Controllers / Views | 4–8 weeks | ✅ Template + LLM generation |
| Generate test cases | 2–4 weeks | ✅ Behavior extraction |
| Code review & fixes | Continuous | ✅ Automated review agents |

---

## Expected Value

If AI agents automate only **20–30%** of repetitive work:

- Developers focus on business validation.
- Faster migration.
- More consistent code.
- Lower project cost.

---

# Hackathon Theme

# MigrationOps
### Agent Harness for Legacy Modernization

---

# Central Challenge

Build an **AI Agent System** capable of automating **at least one stage** of the:

```
VB4
      \
       \
        → Migration Pipeline → ASP.NET MVC
       /
COBOL
```

The system must:

- Process real migration input
- Produce usable developer output
- Be reviewable by engineers

---

# Technical Approaches

Teams may choose one of the following approaches.

---

## A. Build Your Own Harness

Create a brand-new migration framework.

Example:

- Custom Orchestrator
- tree-sitter Parser
- Dependency Graph
- Workflow Engine

---

## B. Compose Existing AI Tools

Leverage existing AI systems.

Examples

- Claude
- GPT
- Copilot
- EvoFlux
- MCP Servers

Use:

- Prompt Chains
- Tool Calling
- Workflow Automation

---

## C. Hybrid (Recommended)

Combine deterministic parsing with AI.

Example architecture

```
VB Parser
        │
        ▼
Structured AST
        │
        ▼
LLM Code Generator
        │
        ▼
Review Agent
        │
        ▼
Human Checkpoint
```

---

# Competition Tracks

---

# Track 1 — Discovery Agent

## Understand Before You Convert

### Problem

Automatically analyze an existing legacy project.

### Input

- VB4 `.frm`
- `.bas`
- `.cls`
- COBOL `.cbl`
- COPYBOOK `.cpy`

---

## Required Outputs

### VB Analysis

- List all Forms
- Controls
- Event Handlers
- Data Bindings

---

### COBOL Analysis

- Program Dependency Graph
- Paragraph Graph

---

### Mapping

VB Form

↓

COBOL Program

Determine which VB screens invoke which COBOL modules.

---

### COPYBOOK Documentation

Extract

- Field Names
- Data Types
- Field Size
- Corresponding .NET Type

---

### Complexity Analysis

Generate

- Lines of Code
- Cyclomatic Complexity
- Dependency Count

---

### Migration Planning

Suggest migration order based on:

- Dependency
- Complexity
- Risk

---

## Bonus

- Risk Assessment
- Duplicate Business Logic Detection

---

# Track 2 — Conversion Agent

## Generate .NET MVC from VB + COBOL

### Input

- One VB Form
- One COBOL Program
- COPYBOOK

---

## Required Outputs

### MVC Controller

Generate Controller Actions from VB Events.

---

### Razor View

Recreate the VB Form UI.

---

### ViewModel / DTO

Generate strongly typed models from COPYBOOK.

---

### COBOL Interop Layer

Possible implementations:

- Micro Focus
- gRPC
- MQ
- File-based
- Custom Wrapper

---

### Behavioral Difference Report

Explain:

- Changed behaviors
- Breaking changes
- Unsupported features

---

## Bonus

Generate:

- Unit Tests
- Interop Tests
- Batch Conversion

---

# Track 3 — Validation Agent

## Prove the Migration Works

### Input

- Original VB Source
- Migrated .NET Source
- COBOL Source

---

## Required Outputs

### Test Generation

Generate tests automatically from VB business logic.

---

### Behavioral Diff

Compare:

- VB
- .NET

Per:

- Function
- Event
- Business Rule

---

### Data Flow Comparison

Compare

VB Data Flow

↓

COBOL

↓

.NET Data Flow

---

### Edge Case Detection

Detect

- Null handling
- Date formats
- Numeric precision
- EBCDIC ↔ UTF-8 conversion

---

### COPYBOOK Validation

Verify:

- Field Size
- Precision
- .NET Type Mapping

---

## Bonus

Generate

- xUnit / NUnit regression suite
- Screenshot comparison

---

# Track 4 — Orchestrator Agent

## End-to-End Migration Pipeline

### Problem

Build a complete multi-agent migration workflow.

---

## Input

Entire VB + COBOL project directory.

---

## Required Outputs

### End-to-End Pipeline

```
Discovery
      │
      ▼
Conversion
      │
      ▼
Validation
      │
      ▼
Report
```

Runs without manual intervention.

---

### Dedicated Agents

Each stage must have its own agent.

Example

- Discovery Agent
- Conversion Agent
- Validation Agent
- Report Agent

---

### Communication

Support one of:

- Message Passing
- Shared State
- Agent Handoff

---

### Dashboard

Display

- Modules processed
- Success rate
- Failures
- Warnings

---

### Human-in-the-loop

Allow developers to review before continuing.

---

## Bonus

- Self-healing
- Auto Retry
- Incremental Re-run

---

# Evaluation Criteria

| Criteria | Weight | Description |
|----------|-------:|------------|
| Practicality | 30 | Can developers actually use it? |
| Accuracy | 25 | Correct mappings and generated code |
| Agent Design | 20 | Architecture, prompts, tool usage |
| Demo & UX | 15 | Working demo, usability |
| Creativity | 10 | Innovative solution |

---

# Real-World Ready Bonus (+15)

| Bonus | Score |
|--------|------:|
| Handle COBOL edge cases (COMP-3, REDEFINES, 88-Level) | +5 |
| Confidence score per generated code block | +5 |
| Human feedback loop | +5 |

---

# Technical Rules

## Allowed

- OpenAI
- Anthropic
- Gemini
- Ollama
- Local Models

Frameworks

- LangChain
- Semantic Kernel
- CrewAI
- AutoGen
- EvoFlux
- Custom

Languages

- Any

Libraries

- tree-sitter
- Roslyn
- ANTLR
- Other Open Source Libraries

Development Tools

- Cursor
- Claude Code
- GitHub Copilot

Using AI to build AI agents is allowed.

---

## Not Allowed

- Copying an external solution with minimal changes
- Uploading real client code to public APIs
- Hardcoded outputs
- Fake demonstrations

Agents must process actual input.

---

# Required Deliverables

## Source Code

Internal Git Repository

---

## Documentation

README.md containing

- Setup
- Architecture
- Design Decisions
- Approach

---

## Demo Video

Maximum

**5 minutes**

Use as backup if live demo fails.

---

## Evaluation Sheet

Run the agent on provided sample data and record:

- Outputs
- Accuracy
- Success Rate

---

# Suggested Technology Stack

## Approach A — Build Harness

```text
Parser
    tree-sitter VB
    ANTLR

COBOL Parser
    tree-sitter COBOL
    GnuCOBOL
    Regex

Orchestrator
    Python Async
    FastAPI
    Mailbox Pattern

Generation
    Jinja2
    Handlebars
    LLM Refinement

Storage
    SQLite
    Filesystem
```

---

## Approach B — Use Existing AI

```text
LLM
    Claude 4 Sonnet
    GPT-4.1
    Gemini 2.5

Workflow
    Claude Code
    Cursor

Validation
    AST Comparison
    LLM Judge

Output
    Generated Source Files
```

---

## Approach C — Hybrid (Recommended)

```text
VB Parser (Deterministic)
        │
        ▼
COPYBOOK Parser
        │
        ▼
LLM Code Generation
        │
        ▼
LLM Review Agent
        │
        ▼
Human Review
```

Advantages

- Accurate parsing
- Flexible generation
- Human oversight
- Better reliability

---