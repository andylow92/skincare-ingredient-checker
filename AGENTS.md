# Agent Instructions (`AGENTS.md`)

Guidance for AI coding agents and contributors working in this repository.

## 1. Roadmap & Task Tracking (Required)

Before starting any feature or improvement work:

1. **Read [ROADMAP.md](ROADMAP.md)** to see what is already complete (`- [x]`) and what is next (`- [ ]`).
2. **Pick one scoped task** (unless the user explicitly requests something else or asks to batch items). Keep changes focused and reviewable.
3. **Check off the task in [ROADMAP.md](ROADMAP.md) when it is completed and merged**:
   - In the PR/branch that completes a roadmap item, flip `- [ ]` to `- [x]` and briefly summarize what was delivered if helpful.
   - Once merged to `main`, verify that the completed item is checked off (`- [x]`) on `main`.
   - Never check off a task that is only partially done; either finish all acceptance criteria first or split the remaining work into a separate `- [ ]` item.

## 2. Project Overview

**Skincare Agent** is a zero-dependency Python 3.10+ offline skincare ingredient checker, INCI decoder, product fit calculator, local stdio MCP server, and AI agent skill.

Key files:
- `scripts/skincare.py` — Core lookup engine, fit calculator (`score`), CLI entrypoint, and stdio MCP server (`mcp`).
- `scripts/build_snapshot.py` — Reproducible offline builder for `assets/ingredients.json` from 4 pinned EUR-Lex XHTML editions.
- `scripts/install.py` — Safe staged installer/verifier/updater/uninstaller for supported agent skill directories.
- `assets/ingredients.json` — SHA-256-pinned ingredient database snapshot.
- `assets/mascot.svg` — README mascot with CSS-only eye animation (no scripts; honors reduced motion), shipped in the installed bundle.
- `SKILL.md` — Runtime behavior and reporting rules for AI agents using the installed skill.
- `references/integration.md` — Authoritative CLI, MCP, report schema, and fit calculator contract.
- `DATA.md` & `SECURITY.md` — Provenance, EU reuse attribution, SHA-256 pin, and privacy/security rules.
- `tests/test_skincare.py` & `tests/test_install.py` — Isolated standard-library unit test suite.

## 3. Non-Negotiable Invariants

- **Zero external dependencies**: Python 3.10+ standard library only. All tests must pass under `python3 -I -S -B` (isolated mode, no site-packages, no bytecode writes).
- **CLI and MCP parity**: Any new lookup, scoring, or comparison capability in `scripts/skincare.py` must maintain strict parity between CLI and MCP (including `structuredContent` and `outputSchema` for MCP protocol `2025-06-18`+).
- **Reproducible database builds only**: **Never hand-edit `assets/ingredients.json`.** Always modify `scripts/build_snapshot.py`, rebuild from the verified EUR-Lex XHTML editions listed in `DATA.md` (checking SHA-256 digests), and update all coupled metadata together:
  - `scripts/skincare.py` (`SHA256`, `DB_VERSION`, `AS_OF`)
  - `DATA.md` (version, date, entry/shortcut/level counts)
  - `SECURITY.md` (SHA-256 database pin)
  - `README.md`, `SKILL.md`, and `references/integration.md` (version, date, counts, behavior notes)
  - `tests/test_skincare.py` (snapshot assertions)
- **Strict security & input bounds**:
  - Keep untrusted stdin and MCP frames strictly capped at `MAX_BYTES` (512 KiB), JSON depth ≤ 32, finite numeric tokens ≤ 64 chars, no duplicate keys, no unpaired surrogates or Unicode control/format chars.
  - Never interpolate label text into shell commands.
  - Never add heuristic fuzzy matching that silently guesses typos or strips arbitrary parenthetical qualifiers (explicitly verified allowlists like `PAIRED_LABELS` are fine when strictly bounded and tested).
- **Honest epistemic framing**: Never present screening levels, coverage counts, or subjective fit bands as safety scores, toxicity ratings, legal compliance, or medical advice.
- **Keep repo-only files out of installed skill bundles**: `scripts/install.py` installs only the explicit `FILES` tuple. Do **not** add `AGENTS.md`, `ROADMAP.md`, `tests/`, or `.github/` to `FILES`, and do not put relative links to repo-only files inside installed docs (`README.md`, `SKILL.md`, `DATA.md`, `SECURITY.md`, `references/integration.md`).

## 4. Verification Checklist

Run these from the repository root before committing or opening a PR:

```sh
# 1. Full isolated test suite (matches CI in .github/workflows/check.yml)
python3 -I -S -B -m unittest discover -s tests -v

# 2. Local offline demo sanity check
python3 -I -B scripts/skincare.py demo
```

If you modified `scripts/build_snapshot.py` or `assets/ingredients.json`, also verify exact byte-for-byte reproducibility against the verified EUR-Lex XHTML editions:

```sh
python3 -I -S -B scripts/build_snapshot.py /path/to/editions > /tmp/candidate.json
cmp /tmp/candidate.json assets/ingredients.json
```

And double-check `git diff` / `git status` to confirm no stray temporary files or secrets are present.
