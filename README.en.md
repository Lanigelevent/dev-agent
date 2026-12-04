# dev-agent · Governance-First Code Agent

![CI](https://github.com/Lanigelevent/dev-agent/actions/workflows/self-check.yml/badge.svg)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)
![Python](https://img.shields.io/badge/python-3.11%2B%20shell%20%2F%203.12%20engine-3776AB)
![MCP](https://img.shields.io/badge/MCP-stdio%20JSON--RPC-6E56CF)

[简体中文](README.md) | [English](README.en.md)

## Project Overview

dev-agent turns "AI reviews code" into a pipeline that can be inspected, signed off and rolled back: a diff enters and goes through intent parsing, risk scoring, multi-dimensional review, evidence verification and a report; a finding can continue into a ticket → patch → human approval → five gates → behavior regression, and any failed write verification rolls back automatically.

Technically it is a Python governance shell + reusable engine adapters + a headless MCP server (stdio). Review, repair, approval, retrospective and release all carry machine-recomputable evidence. Core properties:

- **Determinism first**: the read-only review chain needs no LLM key; mechanical facts and LLM opinions come from separate sources.
- **Controlled writes**: writes to the reviewed repo converge on one entry and require an approver's authorization (sha256 binding the patch bytes).
- **Proposer ≠ approver**: RACI fixes a single accountable signer; repair branches are never auto-merged.
- **Evidence is recomputable**: log sha256 reconciles with gate records; evaluation conclusions always carry sample size and scoring caliber.


## Table of Contents

- [Project Overview](#project-overview)
- [Use Cases](#use-cases)
- [Core Features](#core-features)
- [Installation & Usage](#installation--usage)
- [Configuration](#configuration)
- [Usage Examples](#usage-examples)
- [Repository Layout](#repository-layout)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

## Use Cases

- Read-only, reproducible code review of a feature branch with conclusions usable for decisions.
- Controlled repair flows that require "human approval before write, automatic rollback on failure".
- Chaining review/repair/approval/retrospective/release into a governance pipeline with machine evidence.
- Calling review capabilities as a stdio MCP server from MCP clients (Claude Desktop, etc.).

Not suitable for: unattended "auto-merge repairs"; treating n≤20 evaluation observations as a general capability ceiling; scenarios requiring third-party security audit or SLA commitments.

## Core Features

| Capability | Description | Entry |
|---|---|---|
| Read-only review (CLI) | Intent parsing → data fetch → risk scoring → parallel review → streaming verification → multi-round checks → negative verification → summary | `skills/orchestrator/scripts/runner.py` |
| Deterministic rule scan | Deterministic rules output reproducible, redacted facts without an LLM | `skills/multi-agent-review/scripts/deterministic-rules.py` |
| MCP stdio server | Synchronous review/scan/plan/feedback/approval/repair/apply/retro/schedule/test-gen/coding/refactor + async job submit/status/cancel/purge | `mcp/review_mcp.py`; job artifacts via `review://jobs/{job_id}` |
| Controlled repair | Ticket → patch → approval (sha256) → five gates → behavior regression; failure becomes `ROLLED_BACK` | `skills/repair/scripts/fix-apply.py` |
| Engineering gates | session-probe / doc-structure / doc-freshness / secret-scan / license-check / coverage / precision / latency / release-gate | `skills/self-iteration/scripts/` |
| Evaluation drivers | SWE-bench gold/agent/Pro/Live, DeepSWE, ReviewBench, SWRBench, CVEfixes; conclusions carry sample size, scoring bridge, blocked and partial calibers | `skills/eval-harness/scripts/` |

### Known Limitations

| Limitation | Nature | How to verify |
|---|---|---|
| No auto-merge of repair branches; no write without approval | By design | Five gates and sha256 approval binding in `fix-apply.py` |
| Host review arm unavailable externally (SWRBench n=1000 recall=0; D-053 attributes it to unguaranteed execution quality) | By design | `swrenbench-import.py judge` |
| Evaluation conclusions with n≤20 do not extrapolate a capability ceiling | By design | Trust boundary in [architecture](docs/ARCHITECTURE.md) |
| Docker / remote SSH profiles need the target environment | External prerequisite | Run with `--workspace container:<image>` / `remote:<target>` |
| Missing public corpora cause explicit skips | External prerequisite | Script exit code 2 + `blocked_source` keeping samples |
| Real LLM endpoint behavior is observed by running it | External prerequisite | Allowlist validation is not model evaluation |
| Large Chinese edits via host tools on Windows may silently fail | Real defect/workaround | Scripted patches + anchor count==1 + read-back verification |

## Installation & Usage

### Requirements

| Layer | Requirement |
|---|---|
| Governance shell | Python ≥3.11, standard library only, zero-dependency distributable |
| Engine and full tests | Python 3.12 project `.venv`, dependencies locked with `uv` |
| Platform | Windows / Linux (CI matrix: ubuntu / windows × Python 3.11 / 3.12 / 3.13) |
| Network | The deterministic chain runs offline; LLM arms need a reachable OpenAI-compatible endpoint |

### Getting started

```bash
git clone https://github.com/Lanigelevent/dev-agent.git
cd dev-agent
uv sync

# Read-only review (deterministic path, no LLM key needed)
python skills/orchestrator/scripts/runner.py --repo <target-repo> --range main..feature

# MCP stdio server
.venv/Scripts/python.exe mcp/review_mcp.py      # Windows
python mcp/review_mcp.py                        # Linux/macOS
```

MCP client configuration:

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

Success: `runner.py` produces a severity-descending report on the target repo, each item carrying location, evidence, reason, repair steps and evidence level; `review_mcp.py` responds to a JSON-RPC 2.0 initialize request over stdio. Tool count and protocol version come from `serverInfo` in `mcp/review_mcp.py`, not from this document.

## Configuration

- Runtime parameters have a single source: `args` in `agent.json`, read by scripts through `manifest_args.py`.
- Version single source: `version` in `.zcode-plugin/plugin.json`, synced by `bump-version.py` to `pyproject.toml`, MCP `serverInfo.version` and other locations.
- Data locations: `runs/` (jobs, checkpoints, ledgers), `reports/` (committed evidence + gitignored `_work/` temporaries), `datasets/` (gitignored evaluation corpora and caches), `retro/` (ledgers and round reports). Cleaning historical run artifacts must not delete controlled evidence.

| Environment variable | Purpose | Default |
|---|---|---|
| `CRA_LLM_PROVIDER` | LLM backend: `host` / `openai` / `none` | `host` |
| `REVIEW_LLM_BASE_URL` | OpenAI-compatible endpoint (public https or local loopback only) | empty |
| `REVIEW_LLM_API_KEY` | Endpoint key, environment only, never in artifacts | empty |
| `REVIEW_LLM_MODEL` | Model name | empty |
| `REVIEW_LLM_JSON_MODE` | Request JSON response format | off |
| `CRA_MEMORY_FILE` | few-shot memory file | off |
| `CRA_TEST_IMAGE` | Container test image | unset skips device cases |
| `PYTHONUTF8` / `PYTHONIOENCODING` | Windows decoding baseline | usually cleared in suite chains |

Full configuration and risk tiers: [operations manual](docs/OPERATIONS.md) and [usage and configuration](docs/USAGE.md).

### Write safety model

| Guarantee | Mechanism |
|---|---|
| Write requires approval | Ticket → `approval.json` (sha256 binding the patch) → `fix-apply.py` |
| Five gates | Approval, clean worktree, HEAD vs `base_sha`, `git apply` precheck, behavior regression |
| Automatic rollback | Pre-write precheck + `ROLLED_BACK` on verification failure (written to apply-log) |
| Proposer/approver separation | RACI single accountable role; neither side may self-approve |
| No plaintext credentials | Snippets matching key shapes are redacted to `<redacted>` |
| Network allowlist | LLM endpoints: public https / local loopback only; redirects revalidated hop-by-hop; response size cap |
| Dependency compliance | MIT/Apache/BSD importable; MPL test-only; LGPL via subprocess; GPL forbidden |
| Audit chain | Unified JSONL event ledger + sha256 hash chain + release-gate evidence |

## Usage Examples

**Example 1: read-only review of a branch range**

```bash
python skills/orchestrator/scripts/runner.py --repo ../my-project --range main..feature
```

**Example 2: deterministic rule scan**

```powershell
.venv/Scripts/python.exe skills/multi-agent-review/scripts/deterministic-rules.py --help
```

Outputs mechanical facts from 38 hard rules, 11 boundary shapes and cross-file taint; snippets are always redacted.

**Example 3: run the full contract suite and gates**

```powershell
.venv/Scripts/python.exe -m pytest tests -n 2 -q
.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text
.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync
```

**Example 4: pre-commit self-checks**

```powershell
.venv/Scripts/python.exe skills/self-iteration/scripts/session-probe.py --root .
.venv/Scripts/python.exe skills/self-iteration/scripts/secret-scan.py --root .
.venv/Scripts/python.exe skills/self-iteration/scripts/license-check.py --root .
```

## Repository Layout

```text
dev-agent/
├─ skills/                     Governance-shell skills: review / repair / approval / iteration / director / gates
│   ├─ orchestrator/           Review orchestration and runner.py
│   ├─ multi-agent-review/     Multi-dimensional review and deterministic rules
│   ├─ repair/                 Patch generation and fix-apply.py (sole write entry)
│   ├─ self-iteration/         Docs, secrets, license, release gate
│   └─ eval-harness/           Evaluation drivers and precision baseline
├─ mcp/                        stdio JSON-RPC 2.0 server and job resources
├─ llm/                        OpenAI-compatible endpoint and host-file protocol (keys via env only)
├─ engines/                    Ruff / LibCST / ast-grep adapters + testgen
├─ agent/                      Repo map, edit format, coding loop, trace, SWE-bench orchestration
├─ tests/                      Contract tests and negative verification
├─ docs/                       Overview, architecture, decisions, progress, operations, troubleshooting
├─ reports/                    Committed evidence (temporaries in gitignored _work/)
├─ retro/                      Pitfall ledger and round reports
└─ .github/workflows/          GitHub Actions (self-check.yml / review.yml)
```

## Testing

| Layer | Command | Notes |
|---|---|---|
| Full contract | `.venv/Scripts/python.exe -m pytest tests -n 2 -q` | Windows/Linux; includes negative verification |
| Doc freshness | `.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text` | Count/version drift |
| Release gate | `.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync` | Six version locations; the full gate requires all seven checks green |
| Secret scan | `.venv/Scripts/python.exe skills/self-iteration/scripts/secret-scan.py --root .` | Credential shapes |
| License check | `.venv/Scripts/python.exe skills/self-iteration/scripts/license-check.py --root .` | License allowlist |

Passing criteria: pytest exit code 0; no drift from gate scripts; release-gate's seven items (version sync across six locations, doc truth, secrets, licenses, dual run, clean tree, tag precheck) all green. CI: push/PR run smoke and basic gates; nightly runs the full suite, CVE, coverage and latency SLO (see [self-check.yml](.github/workflows/self-check.yml)).

Not covered (honest list): capability claims of the host-file protocol, extrapolation from benchmark observations to general capability, real vendor model quality/macOS, Docker/remote SSH device behavior, third-party security audit and SLA. Three red lines: never change criteria to get green, never silently swallow review failures, never present observations or sample ceilings as capability.

## Contributing

- Development and commit flow: [CONTRIBUTING.md](docs/CONTRIBUTING.md); code of conduct: [CODE_OF_CONDUCT.md](docs/CONTRIBUTING.md); report security issues privately per [SECURITY.md](docs/CONTRIBUTING.md), never in public issues.
- Use Conventional Commits; run the gates and negative verification from the "Testing" section before committing.
- Structural changes (governance-shell dependency policy, write channel, tool contract, security model) require an ADR in [docs/DECISIONS.md](docs/DECISIONS.md) first.
- Behavior-level optimizations must pass negative verification and the precision baseline; new dependencies need director approval and registration in `pyproject.toml` and [open-source dependency tracking](docs/OPERATIONS.md).
- Before starting, read [AGENTS.md](AGENTS.md) (hard constraints) and [BASELINE.md](BASELINE.md) (fixed contracts); development flow in [docs/DEVELOPMENT.md](docs/OPERATIONS.md).

Engineering approach references SWE-agent's ACI design, Aider's repo map and edit format, OpenHands event streams, Ruff / LibCST / ast-grep engine capabilities, and public evaluations such as SWE-bench, DeepSWE, ReviewBench and SWRBench.

## License

**Apache-2.0**, full text in [LICENSE](LICENSE). Anyone may use, modify and distribute under the license terms; contributions are submitted under Apache-2.0 by default. Runtime dependency licenses and scopes are listed in [open-source dependency tracking](docs/OPERATIONS.md); dependency declarations live in `pyproject.toml`, resolved versions in `uv.lock` and `requirements-lock.txt`.