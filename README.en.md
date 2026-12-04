# dev-agent

[![Version](https://img.shields.io/badge/version-see%20plugin.json-green.svg)](.zcode-plugin/plugin.json)
[![CI](https://github.com/Lanigelevent/dev-agent/actions/workflows/self-check.yml/badge.svg)](https://github.com/Lanigelevent/dev-agent/actions/workflows/self-check.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[简体中文](README.md) | [English](README.en.md)

> **Created**: 2026-10-24 ｜ **Status**: Maintenance
> **Owners**: Director + Iteration Officer ｜ **Mode**: Reference
> **In scope**: project intro, positioning & boundaries, quick start, architecture summary, usage entries & doc map
> **Not authoritative**: fixed contracts [BASELINE.md](BASELINE.md), hard constraints [AGENTS.md](AGENTS.md),
> development flow [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md), command risks [docs/06-operations/README.md](docs/06-operations/README.md)
> **Review due**: 2026-12-31 ｜ **Last reviewed**: 2026-12-04

<a id="sec-1"></a>
## Project Overview

Turn "AI code review" into a pipeline that is inspectable, signable, and rollback-safe: a diff goes through intent parsing, risk scoring, multi-dimensional review, evidence verification and reporting; findings can continue through work order → patch → human approval → five gates → behavior regression, and any failed write verification rolls back automatically.

Technically it is a Python governance shell + engine adapters + a headless MCP server (stdio).

<details><summary>Current snapshot (point-in-time values; code & CI win on drift)</summary>

| Dimension | Value | Authoritative source |
|---|---|---|
| Version (single source) | **see [.zcode-plugin/plugin.json](.zcode-plugin/plugin.json)** `version` | [.zcode-plugin/plugin.json](.zcode-plugin/plugin.json); `pyproject.toml` / MCP `serverInfo.version` / DEVELOPMENT line kept in sync by `bump-version.py` — **no literal version on this page** |
| Contract tests | **917** (this repo's discover truth; public mirror is a subset, missing internal pipeline scripts and their tests) | `python -m unittest discover -s tests` |
| Governance shell | **13 skills × 94 scripts** | `skills/`, reconciled by `doc-freshness.py` |
| MCP server | **16 tools** (incl. async `submit/status/cancel/purge`) | `mcp/review_mcp.py`, stdio JSON-RPC 2.0 (protocol 2025-06-18) |
| Engine matrix | Ruff **973/482/250**, ast-grep **29/2/2**, LibCST **2/2/2** | `engines/*-matrix.json`, verified artifact-by-artifact |
| Pitfall ledger | **287 entries, open 0 / closed 263 / archived 24** | `retro/pitfalls.json`, maintained by `retro-ledger.py` |
| Review precision baseline | ReviewBench deterministic precision **0.6667** (floor 0.65, n=12 small sample) | `skills/eval-harness/precision-baseline.json` |
| Eval calibers | agent side **20/20**; external deterministic-rules arm **0.42%**; host review arm **recall 0.8182 / precision 0.8182** (DeepSeek flash, n=12, r249); partial calibers and blocked listed separately | [docs/PROGRESS.md](docs/PROGRESS.md), [docs/DECISIONS.md](docs/DECISIONS.md) |
| Latest release | see git tags and `reports/release-gate/` evidence dir (no tag pinned here) | `git tag`, `reports/release-gate/` |
| License | **Apache-2.0** (directed 2026-11-28; dependency licenses per whitelist doc) | [LICENSE](LICENSE), [open-source deps & upstream tracking](docs/06-operations/开源依赖与上游跟踪.md) |

> This page keeps evergreen calibers and the current snapshot only — no per-release changelog, no per-round pitfalls, no live machine state. Version history in
> [docs/BASELINE-HISTORY.md](docs/BASELINE-HISTORY.md), roadmap and per-round records in
> [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md), current values and how to fetch them in
> [docs/PROGRESS.md](docs/PROGRESS.md).

</details>

> Read by role: **to use it** → [3. Use Cases](#sec-3) → [5. Installation & Usage](#sec-5) → [FAQ](#faq) when needed; **to modify it** → [10. Contributing](#sec-10) → [8. Repository Layout](#sec-8); **to evaluate it** → the "not applicable" boundaries in [3. Use Cases](#sec-3) + the uncovered list in [9. Testing](#sec-9).

<a id="sec-2"></a>
## Table of Contents

- [1. Project Overview](#sec-1)
- [2. Table of Contents](#sec-2)
- [3. Use Cases](#sec-3)
- [4. Core Features](#sec-4)
- [5. Installation & Usage](#sec-5)
- [6. Configuration](#sec-6)
- [7. Usage Examples](#sec-7)
- [8. Repository Layout](#sec-8)
- [9. Testing](#sec-9)
- [10. Contributing](#sec-10)
- [11. License](#sec-11)

<a id="sec-3"></a>
## Use Cases

The problem with ordinary AI code review is not "no opinions", it is **conclusions that cannot drive decisions**. This project turns three repeatedly failing things into checkable actions:

1. **"Where is the evidence for this conclusion?"** — deterministic rules emit only redacted, reproducible facts (38 hard rules, 11 boundary shapes, cross-file taint); LLM opinions and mechanical facts are sourced separately, and seven-element findings pass `findings-check.py` before entering the report.
2. **"Can the patch land, will it break modules?"** — patches are staged first (artifact dir only); landing requires the approver's signed authorization (sha256-bound patch bytes), passes five gates, re-scans each file for rule disappearance with no new hits, and runs repo tests; any failure rolls back.
3. **"Are the reviewer and the approver the same model?"** — RACI fixes a single signer, proposer ≠ approver; fix branches are never auto-merged; release tags are human-signed, scripts only run a read-only release gate.

**Not applicable (explicit boundaries)**:

- Without an LLM key only the deterministic review chain is available; the host-file protocol produced all-empty responses on SWRBench corpus (n=1000, recall=0), attributed by D-053 to execution quality, and marked externally as unavailable.
- Missing corpus, environment failures, `blocked` and `NEED_HUMAN` are recorded explicitly — never dressed up as capability failures or resolved.
- No auto-release to package registries, no auto tag publishing, no auto-merge of feature branches.

<a id="sec-4"></a>
## Core Features

| Feature | Description | Entry |
|---|---|---|
| Read-only review (CLI) | intent → fetch → score → parallel review → streaming verification → multi-round verification → reverse validation → report | `python skills/orchestrator/scripts/runner.py --repo <repo> --range main..feature` |
| Deterministic quick scan | 38 hard rules + 11 boundary shapes + cross-file taint; snippets redacted | `deterministic-rules.py` |
| MCP stdio server | 16 tools: review/scan/plan/feedback/approve/fix/apply/retro/schedule/testgen/codereview/refactor + async jobs | `mcp/review_mcp.py` |
| Patch landing | work order → patch → approval (sha256-bound) → five gates → behavior regression; auto rollback on failure | `repair/scripts/fix-apply.py` |
| Evaluation drivers | SWE-bench gold/agent/Pro/Live, DeepSWE, ReviewBench, SWRBench, CVEfixes — with sample sizes and honest denominators | `skills/eval-harness/scripts/` |
| Gates & reconciliation | session-probe / doc-freshness / secret-scan / license-check / coverage-gate / release-gate, etc. | `skills/self-iteration/scripts/` |

**Key design decisions (ADR digest)**:

| Decision | One-line conclusion |
|---|---|
| Single write entry (D-001) | writes to reviewed repos only via `fix-apply.py` five gates; failure rolls back |
| Layered deps (D-002 / hard constraint 1) | governance shell zero-dep; MPL test-only; LGPL subprocess-only; GPL banned |
| Precision guardrail (D-042) | fixed-corpus precision ≥0.65 + baseline trend; corpus not committed |
| Precision attribution fix (D-053) | all-empty host responses attributed to execution quality, not protocol defect; external number is the deterministic arm 0.42% |
| Release boundary (D-035) | humans sign annotated `v<version>` tags on main; release-gate seven checks green first |
| Hang guardrail (D-041 / D-052) | 300s → observe, 600s hard-hang red line, escalation trigger 540s (double-run median) |
| Layered suites (D-049) | CI/PR run smoke; release gate and nightly run full |
| Fetch-don't-handwrite (house rule) | volatile numbers get re-runnable commands, never pasted into docs |

Full decisions, status and proposals in [docs/DECISIONS.md](docs/DECISIONS.md); hard constraints and maintenance red lines in [AGENTS.md](AGENTS.md).

<a id="sec-5"></a>
## Installation & Usage

Requirements:

| Item | Requirement |
|---|---|
| Governance shell | Python **≥3.11, stdlib only** (zero-dep distributable) |
| Engine layer & full tests | project `.venv` Python **3.12** (uv-locked) |
| Dependency lock | `uv sync` |
| Deterministic review chain | no LLM key needed; host/LLM arms need your own endpoint |

Minimal working path (read-only review, deterministic):

```bash
git clone https://github.com/Lanigelevent/dev-agent.git
cd dev-agent
uv sync
python skills/orchestrator/scripts/runner.py --repo <target-repo> --range main..feature
```

Success marker: report sorted by severity, every item carrying location, evidence, cause, fix steps and evidence grade; conclusions without evidence never appear.

### FAQ

<a id="faq"></a>

1. **Do I need a real model key?** No for the deterministic chain; host/LLM arms and report generation need your own endpoint.
2. **Can it auto-merge fixes?** No — fix branches are never auto-merged; landing requires a human approval plus five gates.
3. **What is the 0.42% on SWRBench?** point_recall of the 38-rule deterministic arm (3/713) — the only external number; the host arm was proven available in r249 (ReviewBench n=12 recall/precision 0.8182, DeepSeek flash), evidence in the archive repo `../dev-agent-archive/reports/host-arm-r249/report.md` (see [reports/INDEX.md](reports/INDEX.md)).
4. **Are evaluation numbers fabricated?** They must carry n, scoring caliber, blocked and partial-caliber notes; sample ceilings are never extrapolated into capability.
5. **Windows and Linux both supported?** Dual-platform matrix in place; Docker / remote profiles need the target environment — locally only interface contracts are verified.

### Troubleshooting

| Symptom (as reported) | Action |
|---|---|
| cp936 / UnicodeDecodeError in the Windows suite | run with `PYTHONUTF8= PYTHONIOENCODING=` prefix (pit 8cfbcaf7d227; probe sanitizes built-in) |
| `git apply` fails / patch won't land | patch files must be LF; CRLF breaks it (pit bb6ebd590d5e) |
| Mimosa commit gate blocks third-party clones | move eval data out of the workspace, three separate calls: out → commit → back (pit 022913d6c6a4) |
| Large Chinese edits via host Edit/Write silently fail | script patch + anchor count==1 + read-back; never `git checkout` as reset (pit daf1a5fc2f9f) |
| Docker Desktop not found | use `swe_run.py find_docker`: explicit > PATH > `%LOCALAPPDATA%\Programs\DockerDesktop` |
| `.venv` scripts die after moving the tree | `uv pip install --reinstall <pkg>` fixes uv trampoline |
| Gitee mirror 401 | not every upstream has a Gitee mirror; verify per repo, fall back to prebuilt with a recorded reason |
| release-gate refuses same version | a signed tag requires a version bump; sync README/BASELINE history |
| Double-run flakes red | check concurrent cleanup / machine load first, rerun same tree; keep failure logs, never bypass gates |
| Corpus missing or code=2 | eval scripts report `blocked` / `unavailable` honestly; never fake PASS |

<a id="sec-6"></a>
## Configuration

- Runtime args single source: `args` in `agent.json`, read via `manifest_args.py`; six-way version truth synced by `bump-version.py`.
- Data landing: `runs/` (jobs, checkpoints, ledgers), `reports/` (committed evidence + gitignored `_work/` scratch), `datasets/` (gitignored eval corpus & cache), `retro/` (ledger & round reports). Cleaning historical run artifacts must not delete controlled evidence.
- Image & model downloads: probe domestic mirrors online first; run `docker-mirror-probe.py` per hard constraint 8; slow means dead.

| Env var | Purpose | Default |
|---|---|---|
| `CRA_LLM_PROVIDER` | LLM backend: `host` / `openai` / `none` | `host` |
| `REVIEW_LLM_BASE_URL` | OpenAI-compatible endpoint (public https or loopback only) | empty |
| `REVIEW_LLM_API_KEY` | endpoint key; env var only, never in artifacts | empty |
| `REVIEW_LLM_MODEL` | model name | empty |
| `REVIEW_LLM_JSON_MODE` | request JSON response format | off |
| `CRA_MEMORY_FILE` | few-shot memory file (off by default) | off |
| `CRA_TEST_IMAGE` | container-profile test image | skip real-machine cases if unset |
| `PYTHONUTF8` / `PYTHONIOENCODING` | Windows decode baseline | suite chain usually blanks them |

Full config and risk profiles in [docs/06-operations/README.md](docs/06-operations/README.md) and [docs/06-operations/使用说明与配置.md](docs/06-operations/使用说明与配置.md).

### Data & Security

| Guarantee | Mechanism | Authority |
|---|---|---|
| Writes require approval | work order → `approval.json` (sha256-bound patch) → `fix-apply.py` | [AGENTS.md](AGENTS.md) hard constraint 7 |
| Five gates | approval, clean tree, HEAD vs base_sha, `git apply` precheck, behavior regression | [BASELINE.md](BASELINE.md) |
| Auto rollback on failure | pre-landing precheck + failed verification `ROLLED_BACK` (logged in apply-log) | `skills/repair/scripts/fix-apply.py` |
| Proposer/approver separation | RACI single A; nobody self-approves | `skills/director/org.json` |
| No plaintext credentials | secret-shaped snippets redacted to `<redacted>` | [AGENTS.md](AGENTS.md) hard constraint 5 |
| Network allowlist | LLM endpoints public https / loopback only, hop-by-hop redirect re-verified, response body cap | `llm/provider.py` |
| Dependency compliance | MIT/Apache/BSD importable; MPL test-only; LGPL subprocess; GPL banned | `license-check.py`, [BASELINE.md](BASELINE.md) |
| Audit chain | unified event ledger JSONL + sha256 hash chain + release-gate evidence | `event-ledger.py`, `release-gate.py` |
| Eval trust boundary | public-corpus `setup_cmds` run only inside the eval worktree; env failure never impersonated as task failure | `skills/eval-harness/scripts/` |

<a id="sec-7"></a>
## Usage Examples

**Example 1 — read-only review (CLI, deterministic, no key)**

```bash
python skills/orchestrator/scripts/runner.py --repo <target-repo> --range main..feature
```

**Example 2 — MCP stdio (client-spawned; process boundary is the trust boundary)**

```bash
.venv/Scripts/python.exe mcp/review_mcp.py     # Windows
python mcp/review_mcp.py                        # Linux/macOS
```

MCP client config:

```json
{
  "mcpServers": {
    "dev-agent": {
      "command": ".venv/Scripts/python.exe",
      "args": ["mcp/review_mcp.py"]
    }
  }
}
```

Tool surface: sync review/scan/plan/feedback/approve/fix/apply/retro/schedule/testgen/codereview/refactor (12) + async jobs `code_review_submit` / `code_review_status` / `code_review_cancel` / `code_review_purge` (4). Job artifacts are read via `review://jobs/{job_id}` and `review://jobs/{job_id}/ledger` resources.

**Example 3 — developer local gates**

```bash
.venv/Scripts/python.exe -m pytest tests -n 2 -q                      # full contracts + reverse checks
.venv/Scripts/python.exe skills/self-iteration/scripts/session-probe.py --root .   # startup probe
.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text  # counts/version drift
.venv/Scripts/python.exe skills/self-iteration/scripts/secret-scan.py --root .      # secret shapes
.venv/Scripts/python.exe skills/self-iteration/scripts/license-check.py --root .    # dependency licenses
.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync  # six-way version sync
```

**Example 4 — full validation & evaluation**

```bash
.venv/Scripts/python.exe -m pytest tests -n 2 -q
.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text
.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync
```

Evaluation drivers in `skills/eval-harness/scripts/` (SWE-bench gold / agent / Pro / Live, DeepSWE, ReviewBench, SWRBench, CVEfixes, precision & cost normalization); every conclusion carries sample size, scoring bridge, blocked and partial calibers.

<a id="sec-8"></a>
## Repository Layout

```text
Governance shell (Python ≥3.11, stdlib only; zero-dep distributable)
  skills/   13 skills: review / repair / approval / iteration / director / gates
  mcp/      stdio JSON-RPC 2.0 server, 16 tools + jobs resources
  llm/      OpenAI-compatible endpoint + host-file protocol (key via env only)
Engine layer (project .venv, Python 3.12; per license whitelist)
  engines/  Ruff / LibCST / ast-grep adapters + testgen
  agent/    repo map / edit formats / coding loop / trace / SWE-bench orchestration
Write entry to reviewed repos
  repair/scripts/fix-apply.py  approval → five gates → behavior regression → auto rollback
```

Dependency direction is one-way: governance shell → engine layer (subprocess + JSON only); every write to a reviewed repo converges on `fix-apply.py`. Review chain: intent → fetch → score → parallel review → streaming verification → multi-round verification → reverse validation → report; repair chain: work order → patch → approval → five gates → regression. Layering details and architectural limits in [docs/02-architecture/README.md](docs/02-architecture/README.md).

<a id="sec-9"></a>
## Testing

- **Mechanical facts**: 38 hard rules, 11 boundary shapes, cross-file taint; snippets redacted; diff scans never anchored at line start.
- **Review loop**: dimension planning + parallel review + six-question verification + high-risk multi-rounds + hunk coverage / six-perspective reverse validation.
- **Engineering gates**: `session-probe` / `doc-structure` / `doc-freshness` / `secret-scan` / `license-check` / `coverage-gate` / `precision-gate` / `latency-bench` / `release-gate`.
- **Behavior regression**: after a fix, re-scan each file for rule disappearance with no new hits, and run repo tests; test failure equals verification failure.
- **Reproducible evidence**: log sha256 reconciled against gate records; round close appends a round-summary to the event ledger.

Pass criteria and commands:

```bash
.venv/Scripts/python.exe -m unittest discover -s tests   # full contracts (truth counts)
.venv/Scripts/python.exe -m pytest tests -n 2 -q          # CI/PR fast path
```

**Uncovered (honest list)**:

1. Host-file protocol capability claims on SWRBench corpus (n=1000 recall=0, marked unavailable, see D-053).
2. Extrapolation of any benchmark observation to general code-review capability (only n, calibers and scoring bridges are reported).
3. Real vendor model service quality (rate limits / refusals / cost) and macOS measurements; passing public CI smoke does not imply all-platform availability.
4. Docker / remote-SSH profile real-machine behavior (locally only interface and fake-shell contracts verified).
5. No third-party security audit; no general SLA provided.

Three red lines: **no loosening criteria to go green**, **no silently swallowing review failures**, **no dressing observations or sample ceilings as capability**.

### CI, Signing & Delivery

- GitHub Actions: push / PR run smoke and basic gates; nightly runs full, CVE, coverage and latency SLO; matrix ubuntu / windows × Python 3.11 / 3.12 / 3.13 (see [self-check.yml](.github/workflows/self-check.yml)).
- Release gate `release-gate.py` is **read-only**: seven checks (version sync, doc truth, secrets, license, double-run, clean tree, tag precheck) all green before it clears release; it never tags or pushes.
- Tags are human-signed on main (`v<version>` annotated); evidence committed under `reports/release-gate/<version>/release-gate.json` (version in plugin.json, not pinned here).

<a id="sec-10"></a>
## Contributing

Development and submission flow in [CONTRIBUTING.md](CONTRIBUTING.md) (env setup, local verification, commit conventions, governance boundaries); code of conduct in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md); security vulnerabilities never via public issues — report channel in [SECURITY.md](SECURITY.md). Commits use Conventional Commits; run the developer gates from "Usage Examples" plus reverse verification before committing; structural changes (governance-shell dependency calibers, write channels, tool contracts, security model) need an ADR first, recorded in [docs/DECISIONS.md](docs/DECISIONS.md); new dependencies require director approval, then registration in `pyproject.toml` and [open-source deps & upstream tracking](docs/06-operations/开源依赖与上游跟踪.md). Development flow, double-run and round close in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

### Document Map

| Doc | Content |
|---|---|
| [docs/01-overview/README.md](docs/01-overview/README.md) | capability list & use cases |
| [docs/02-architecture/README.md](docs/02-architecture/README.md) | layering, data flow, architectural limits |
| [docs/DECISIONS.md](docs/DECISIONS.md) | ADRs and proposal status |
| [docs/PROGRESS.md](docs/PROGRESS.md) | current state & count snapshot |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | env, tests, round close |
| [docs/06-operations/README.md](docs/06-operations/README.md) | commands, config, risk profiles |
| [docs/06-operations/开源依赖与上游跟踪.md](docs/06-operations/开源依赖与上游跟踪.md) | dependency & license tracking |
| [docs/05-troubleshooting/README.md](docs/05-troubleshooting/README.md) | troubleshooting & pitfall ledger entry |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | glossary |
| [docs/INDEX.md](docs/INDEX.md) | authoritative doc mapping |
| [reports/INDEX.md](reports/INDEX.md) | archive-repo entry & whitelist |
| [retro/INDEX.md](retro/INDEX.md) | ledger/round-report retention rules |
| [BASELINE.md](BASELINE.md) | fixed contracts & eval calibers |
| [AGENTS.md](AGENTS.md) | main flow, hard constraints, maintenance red lines, org |

<a id="sec-11"></a>
## License

Released under **Apache-2.0** (full text in [LICENSE](LICENSE)): anyone may use, modify and distribute under the license terms; contributions to the project default to Apache-2.0 (see the LICENSE appendix). Runtime dependency licenses and usage scope in [open-source deps & upstream tracking](docs/06-operations/开源依赖与上游跟踪.md); dependency declarations in `pyproject.toml`, resolved versions in `uv.lock` and `requirements-lock.txt`.

Methodologically it builds on SWE-agent's ACI design, Aider's repo map and edit formats, OpenHands' event flow, the engine capabilities of Ruff / LibCST / ast-grep, and public evaluation work such as SWE-bench, DeepSWE, ReviewBench and SWRBench. Accurate versions and licenses of external projects per [open-source deps & upstream tracking](docs/06-operations/开源依赖与上游跟踪.md) and `license-check.py`.
