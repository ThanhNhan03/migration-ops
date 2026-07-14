# Evaluation Sheet

Run against the sample data in `sample_data/` via `python orchestrator.py`
(no `ANTHROPIC_API_KEY` configured for this recorded run, so Conversion used
the template fallback path — see README "LLM vs. template fallback"; with a
key configured, Conversion uses Claude instead and this sheet should be
re-recorded).

## Command

```
python orchestrator.py
```

## Outputs

| Stage | Artifact | Location |
|---|---|---|
| Discovery | forms/controls/events, COBOL paragraph+dependency graph, copybook field docs, complexity, migration order, risk assessment | `output/latest/discovery.json` |
| Conversion | Controller, Razor View, ViewModel, COBOL interop stub, behavioral diff | `output/latest/generated/frmCustomerInquiry/*` |
| Validation | field-by-field COPYBOOK/type checks, edge-case warnings, confidence scores, generated xUnit test | `output/latest/validation.json` |
| Report | aggregated markdown + dashboard status | `output/latest/migration_report.md`, `output/latest/status.json` |

## Accuracy

- **COPYBOOK → ViewModel field mapping: 7/7 fields matched (100%)** — every
  field in `CUSTREC.cpy` (`CUST-ID`, `CUST-NAME`, `CUST-BALANCE`,
  `CUST-VIP-FLAG`, `CUST-LAST-ORDER-DATE`, `CUST-REGION-CODE`,
  `CUST-CREDIT-LIMIT`) round-trips through Discovery's `.NET` type mapping
  into the generated ViewModel with the expected C# type
  (`string`/`decimal`/`DateTime`), verified by the Validation Agent's
  deterministic type-check, not by inspection.
- **COBOL edge cases detected: 3/3** — `COMP-3` (on `CUST-BALANCE` and
  `CUST-CREDIT-LIMIT`), one `REDEFINES` (`CUST-REGION-CODE` over
  `CUST-LAST-ORDER-DATE`), and `88`-level condition names
  (`CUST-IS-VIP`/`CUST-IS-NOT-VIP`) were all flagged by Discovery and
  explicitly called out in the Conversion Agent's behavioral diff report —
  confirmed present by the Validation Agent's edge-case coverage check
  (0 warnings, meaning nothing was missed).
- **VB → COBOL mapping: 1/1 event correctly linked**, `cmdSearch_Click` →
  `CUSTINQ`, confidence "high" (exact program-name match against a parsed
  COBOL program, not a guess).
- **Dependency graph: 1/1 CALL correctly resolved** — `CUSTINQ` → `CUSTVAL`,
  reflected in both the paragraph-level graph and the migration order.

## Success rate

- **Modules processed**: 1
- **Success rate**: 100% (1/1 modules passed Validation)
- **Failures**: 0
- **Warnings**: 0

Confidence scores per generated artifact for this run (template-fallback
path — expect higher scores with a real LLM call):

| Artifact | Confidence |
|---|---|
| Controller | 35% |
| Razor View | 75% |
| ViewModel | 75% |
| COBOL Interop | 30% |

The low Controller/Interop scores are intentional and accurate: the
template fallback leaves explicit `TODO`s where VB event bodies need manual
porting and where the real COBOL runtime call needs to be wired in — the
confidence heuristic penalizes exactly those markers rather than
overstating completeness.

## Known limitations of this MVP

- Sample size is one VB form / two COBOL programs / one copybook, not a
  full project — see README "What's cut" for explicitly out-of-scope items.
- Parsers are regex-based; unusual VB/COBOL formatting outside the patterns
  in `sample_data/` may not parse correctly without extending
  `agents/discovery.py`.
