# Roadmap

Planned improvements to make **Skincare Agent** more accurate on real-world labels, easier to use directly from a terminal, and smoother for AI agents.

## How to use this roadmap

- Pick one scoped unchecked (`- [ ]`) item per branch or PR.
- Keep all repository invariants intact (see [AGENTS.md](AGENTS.md)): Python 3.10+ standard library only, reproducible EU snapshot builds, CLI/MCP parity, and strict security/epistemic boundaries.
- **Mark completed items `- [x]` in the PR that finishes them, and verify they are checked off once merged to `main`.** Do not check off partially completed items—split any remaining work into a new unchecked item instead.

---

## Phase 1: Core Coverage & Label Matching

- [x] **Expand curated INCI database & common synonyms** (`scripts/build_snapshot.py`, `assets/ingredients.json`): Expanded from 320 to 1,111 EU-verified entries (1,108 from `32025D1175` + 3 from `32009R1223`) and 171 shortcuts, including all 77 grouped fragrance allergens across entries `III/327`–`III/371` of `32023R1545` (with normalized display capitalization).
- [x] **Fix label normalization edge cases** (`scripts/skincare.py`): Collapse whitespace before exact INCI and explicit bilingual pair lookups (fixes `Alcohol  Denat.`, `Alcohol\u00a0Denat.`, and spaced punctuation), normalize Unicode minus `\u2212`, strip a single trailing period (fixes end-of-label periods such as `Tocopherol.`), and explicitly recognize standard bilingual water/fragrance pairs (`Aqua (Water)`, `Water (Aqua)`, `Parfum (Fragrance)`, `Fragrance (Parfum)`, `Fragrance/Parfum`, `Aqua/Water/Eau`, etc.) without stripping arbitrary qualifiers.
- [x] **Decouple stdin and database decode limits** (`scripts/skincare.py`): Keep untrusted stdin/MCP frames capped at 512 KiB (`MAX_BYTES`) while giving the SHA-256-pinned database its own `DB_MAX_BYTES` limit so the snapshot can scale safely.
- [x] **Add real-world product coverage & scoring tests** (`tests/test_skincare.py`): Verify complete resolution and `supported` fit scoring across mainstream cleansers, moisturizers, serums, exfoliants, and sunscreens, plus grouped fragrance allergens and family aliases.

---

## Phase 2: Human-Friendly CLI Ergonomics

- [ ] **Add `--help` / `-h` and `--version` flags** (`scripts/skincare.py`, `tests/test_skincare.py`): Return clear usage and version text with exit code `0` instead of a JSON error.
- [ ] **Add raw ingredient label parser** (`scripts/skincare.py`, `README.md`, `tests/test_skincare.py`): Support pasting plain comma- or semicolon-separated label text (e.g., `check --text "..."` or `--file path` / `--label-stdin`) while preserving internal chemical commas such as `1,2-Hexanediol` and `1,3-Benzenediol` and keeping strict JSON mode as the default for programmatic callers.
- [ ] **Add human-readable CLI output formatting** (`scripts/skincare.py`, `tests/test_skincare.py`): Add `--pretty` and `--format text` (or `markdown`) output modes alongside default single-line JSON so terminal users can read coverage, matches, flags, and scores comfortably.
- [ ] **Add flag-based / interactive CLI mode for `score`** (`scripts/skincare.py`, `README.md`, `tests/test_skincare.py`): Let local users score a product with CLI options (e.g., `--use`, `--formula`, `--fragrance`, `--evidence`, `--complete`) or interactive prompts without hand-writing a 6-field JSON payload.
- [ ] **Add side-by-side product comparison** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Add a `compare` CLI subcommand and `compare_products` MCP tool that evaluate and score two or more formulas against shared routine/preference criteria and highlight meaningful differences and ties.

---

## Phase 3: Richer Output & Citations

- [ ] **Include source citations directly in lookup `matches`** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Expose `screening_reference`, `source_url`, and `source_entry` in each matched record (updating report schema version cleanly if needed) so CLI users and MCP-only agents do not have to read `assets/ingredients.json` directly.
- [ ] **Return actionable gap details from `calculate_product_fit` / `score`** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): When a score is withheld for `unresolved_names` (or in general), surface the specific unresolved/ambiguous names (and optionally a compact coverage/screening summary) so callers do not have to cross-reference two separate responses.

---

## Phase 4: Better Ingredient Categorization & Data Quality

- [ ] **Replace misleading 2006 single-category labels & classify modern actives** (`scripts/build_snapshot.py`, `assets/ingredients.json`, `DATA.md`, `tests/test_skincare.py`): Move beyond `32006D0257`-only single roles—fix confusing legacy labels (`Panthenol` → `antistatic`, `Zinc Oxide` → `bulking`, `Titanium Dioxide` → `opacifying`, `Parfum` → `deodorant`, `Salicylic Acid` → `preservative` only) and classify modern skincare ingredients currently labeled `unclassified` (ceramides, `Alcohol Denat.`, `Propanediol`, `1,2-Hexanediol`, `Retinal`, `Alpha-Arbutin`, modern Annex VI UV filters), ideally supporting multiple `functions` per record.
- [ ] **Clarify related glossary records** (`scripts/build_snapshot.py`, `DATA.md`): Document or link paired glossary entries such as `Beeswax` vs `Cera Alba` and `Titanium Dioxide` vs `CI 77891` so users get consistent role/screening guidance.
- [ ] **Expand cited EU regulatory review prompts** (`scripts/build_snapshot.py`, `DATA.md`, `tests/test_skincare.py`): Review Annex VI mineral UV filters (`Zinc Oxide`, `Titanium Dioxide`), additional Annex V preservatives (e.g., `Iodopropynyl Butylcarbamate`, `Polyaminopropyl Biguanide`), and recent EU Cosmetics Regulation amendments with exact dated CELEX citations.

---

## Phase 5: Product Fit Calculator Guardrails & Nuance

- [ ] **Surface declared fragrance allergens & essential oils under `fragrance_preference`** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Prevent fragrance-sensitive users from seeing an unwarned `8–9/10 Likely fine` when a formula omits generic `Parfum` but contains `category == "fragrance"` allergens (`Limonene`, `Linalool`, `Lavandula Angustifolia Oil`, etc.), either via an explicit allergen indicator/warning or an optional preference mode.
- [ ] **Add Level-4 (Annex II) screening alert / guardrail in `calculate_product_fit`** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): Surface high-priority screening alerts (or prevent `formula_fit: "strong"` from silently returning `9–10/10 Likely fine`) when matched records carry `screening_level == 4` (e.g., `Benzene`, `Formaldehyde`, `Mercury and its compounds`).
- [ ] **Tighten `evidence: "reviewed_gaps"` behavior when no gaps exist** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): Avoid silently widening `[8, 9]` to `[7, 9]` (or explicitly document/report why) when a caller passes `reviewed_gaps` for a formula with zero unknown or non-fragrance ambiguous names.

---

## Phase 6: Installer, MCP Polish & Agent Efficiency

- [ ] **Support custom install targets & additional agent hosts** (`scripts/install.py`, `README.md`, `tests/test_install.py`): Add `--target <dir>` (and optional presets for OpenCode, Cursor, Windsurf, Copilot, Gemini CLI, Phantom, etc.) while preserving all symlink, conflict, and checksum safety checks.
- [ ] **Tighten MCP protocol consistency & installer verification** (`scripts/skincare.py`, `scripts/install.py`, `tests/test_skincare.py`, `tests/test_install.py`): Reject unexpected extra keys in `initialize`, validate `tools/list` cursors consistently, decide/test pre-initialize request behavior, and assert the `Example fit:` line in `install.py`'s `verify()`.
- [ ] **Reduce duplicate policy prompt overhead** (`SKILL.md`, `scripts/skincare.py`): Trim repeated policy wording across `SKILL.md`, MCP `INSTRUCTIONS`, and tool descriptions so agents spend fewer context tokens without losing any safety or reporting rules.
