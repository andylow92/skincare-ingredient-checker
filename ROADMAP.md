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

- [x] **Add `--help` / `-h` and `--version` flags** (`scripts/skincare.py`, `tests/test_skincare.py`): Added root and per-subcommand `--help` / `-h` plus `--version` / `-V` exiting `0` cleanly while keeping JSON error compatibility for invalid invocations.
- [x] **Add raw ingredient label parser** (`scripts/skincare.py`, `README.md`, `tests/test_skincare.py`): Added `parse_label_text()` and `check --text` / `--file` / `--label-stdin` / `--ingredient`, stripping optional `Ingredients:` / `INCI:` headers, handling commas/semicolons/bullets/wrapped and line-per-item lists, and preserving chemical locant commas (`1,2-Hexanediol`, `Benzene-1,4-diol`, `Diethylhexyl 2,6-Naphthalate`) and parenthesized commas while keeping strict stdin JSON as default.
- [x] **Add human-readable CLI output formatting** (`scripts/skincare.py`, `tests/test_skincare.py`): Added `--pretty` and `--format json|text|markdown` across lookup, `score`, and `compare` results, keeping unscreened matches clearly distinct from level 0 / safe.
- [x] **Add flag-based / interactive CLI mode for `score`** (`scripts/skincare.py`, `README.md`, `tests/test_skincare.py`): Added `score --text/--file/--label-stdin --complete/--incomplete --use --formula --fragrance --evidence` and guided `score --interactive` / `-i` prompts while keeping stdin JSON `score` 100% unchanged.
- [x] **Add side-by-side product comparison** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Added `compare_products` MCP tool and `compare` CLI subcommand (both JSON stdin and `--product` / `--product-file` flags) with shared `fragrance_preference`, competition ranking preserving ties, unranked withheld products, and strict CLI/MCP schema parity.

---

## Phase 3: Richer Output & Citations

- [x] **Include source citations directly in lookup `matches`** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Exposed `screening_reference`, `source_url`, and `source_entry` directly in every lookup match (report `schema_version` bumped to `2.1.0`) and displayed `ref:` citations in text/markdown CLI output so CLI users and MCP-only agents no longer need direct file access to `assets/ingredients.json`.
- [x] **Return actionable gap details from `calculate_product_fit` / `score`** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): Added `coverage` and `unresolved` (`unknown` names and non-fragrance `ambiguous` `{name, code}` entries) to `FIT_SCHEMA` and formatted them in text/markdown `score` and `compare` output.

---

## Phase 4: Better Ingredient Categorization & Data Quality

- [x] **Replace misleading 2006 single-category labels & classify modern actives** (`scripts/build_snapshot.py`, `assets/ingredients.json`, `DATA.md`, `tests/test_skincare.py`): Every record now carries `inventory_functions` (all 2006 roles) and a `category` chosen from a curated project table (UV filters cited in Annex VI, exfoliants, retinoids, barrier lipids, brighteners, peptides, solvents, oils, essential oils, botanical extracts, ferments), then a tuned 2006 role preference. Fixed `Panthenol`, `Zinc Oxide`, `Titanium Dioxide`, `Parfum` and `Salicylic Acid`; `unclassified` dropped from 318 to 13 (mostly banned or regulation-only names). Database `2.3.0`, report schema `2.2.0`.
- [x] **Clarify related glossary records** (`scripts/build_snapshot.py`, `DATA.md`): Added symmetric `related` links (`alternate_name`: Beeswax/Cera Alba, Cera Microcristallina/Microcrystalline Wax, Ceramide 1/EOP, 3/NP, 6 II/AP; `colorant_name`: Titanium Dioxide/CI 77891, Zinc Oxide/CI 77947), validated on load and shown in lookups with each record's own level.
- [x] **Expand cited EU regulatory review prompts** (`scripts/build_snapshot.py`, `DATA.md`, `tests/test_skincare.py`): Added 33 cited prompts, including Titanium Dioxide and CI 77891 (2021/850), Zinc Oxide (2016/621), the remaining Annex VI UV filters, Iodopropynyl Butylcarbamate, Polyaminopropyl Biguanide (2019/831), Climbazole (2019/698), alkyltrimethylammonium salts (2014/866), zinc salts and Sodium Hydroxymethylglycinate (2021/1902), and the Annex II prohibitions of Zinc Pyrithione (2021/1902) and 4-Methylbenzylidene Camphor (2024/996).

---

## Phase 5: Product Fit Calculator Guardrails & Nuance

- [x] **Surface declared fragrance allergens & essential oils under `fragrance_preference`** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `tests/test_skincare.py`): Every fit result now reports `fragrance_signals` (generic declarations, declared allergens, essential oils). New `prefer_fragrance_free` / `avoid_all_fragrance` preferences count all of them once (driver `fragrance_ingredients`); `prefer_unlisted` / `avoid_listed` keep their generic-declaration meaning, and text output says when allergens weren't counted.
- [x] **Add Level-4 (Annex II) screening alert / guardrail in `calculate_product_fit`** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): Every fit result lists `screening_alerts`, and any level-4 match withholds the band (`reason: screening_alert`) until the caller confirms review with `reviewed_gaps`, so `strong` can no longer silently return `9–10/10`. Levels still never add or remove points.
- [x] **Tighten `evidence: "reviewed_gaps"` behavior when no gaps exist** (`scripts/skincare.py`, `references/integration.md`, `tests/test_skincare.py`): With nothing to review, `reviewed_gaps` is applied as `supported` (no widening) and the result reports `evidence_applied`. Rubric bumped to `subjective-fit-v2`; comparison schema to `1.1.0`.

---

## Phase 6: Installer, MCP Polish & Agent Efficiency

- [x] **Support custom install targets & additional agent hosts** (`scripts/install.py`, `README.md`, `tests/test_install.py`): Added `custom --target <existing absolute skills dir>` plus presets for OpenCode (`~/.config/opencode/skills`), GitHub Copilot (`~/.copilot/skills`), Gemini CLI (`~/.gemini/skills`) and Cursor (`~/.cursor/skills`), each from the host's documentation, and Phantom (`~/.eigenoid/phantom/config/skills`). Windsurf has no preset because its documentation couldn't be confirmed; it reads `~/.agents/skills` via `codex`. All symlink, conflict, containment and checksum checks apply to every host.
- [x] **Tighten MCP protocol consistency & installer verification** (`scripts/skincare.py`, `scripts/install.py`, `tests/test_skincare.py`, `tests/test_install.py`): `initialize` rejects unknown parameters, `tools/list` rejects every cursor (none is ever issued), and pre-initialize requests are documented and tested as served with the newest protocol. `verify()` now also requires `Example fit: 6-7/10 (Caution)`.
- [x] **Reduce duplicate policy prompt overhead** (`SKILL.md`, `scripts/skincare.py`): The reporting policy now lives once in MCP `instructions` (tool descriptions are task-specific), comparison fields reuse the calculator's descriptions instead of repeating them, and SKILL.md's overlapping coverage and screening sections were merged. MCP context per session is 20% smaller (7,652 → 6,120 characters) with every rule kept, and a test enforces the budget.

---

## Phase 7: Partial Labels

- [x] **Score high-coverage partial labels on matched ingredients** (`scripts/skincare.py`, `references/integration.md`, `SKILL.md`, `README.md`, `tests/test_skincare.py`): Unreviewed unknown or ambiguous names no longer withhold every score. When at least 3 of every 4 distinct names resolve, the calculator scores the matched ingredients only, sets the new `score_basis` to `matched_only`, widens the band one step and lists the unresolved names; text and Markdown output add a "Score basis" line. It still withholds below that coverage (`unresolved_names`), and when an ambiguous name could be a level 3–4 record or the preference is `avoid_all_fragrance` (new reason `unresolved_high_concern`). Unresolved ambiguous items now report `candidate_max_level`. The Hydra Serum example (15 of 20 names resolved) now scores `7-9/10 (Likely fine)` instead of being withheld. Rubric `subjective-fit-v3`, comparison schema `1.2.0`.

---

## Follow-ups

- [x] **Add the Hydra Serum's missing glossary names** (`scripts/build_snapshot.py`, `assets/ingredients.json`, `DATA.md`, `SECURITY.md`, `scripts/skincare.py`, `tests/test_skincare.py`): Added Xylitylglucoside, Glycosaminoglycans, Anhydroxylitol, Malachite Extract and Glyceryl Acrylate/Acrylic Acid Copolymer from the 2025 EU glossary (`32025D1175`). Glycosaminoglycans keeps its 2006 role (`emollient`). The other four have no 2006 entry, so they get curated categories matching their EU CosIng functions: `humectant` for three and `antioxidant` for Malachite Extract. Rebuilt reproducibly with no other record or shortcut changed: database `2.4.0`, 1,117 entries (919 unscreened) and a new SHA-256 pin. The Hydra Serum example now resolves all 20 names and scores `8-9/10 (Likely fine)`; the partial-scoring test uses fictional names instead.
- [x] **Ship a release with rubric `subjective-fit-v3`** (`scripts/skincare.py`, `README.md`, release assets): Bumped `APP_VERSION` to `3.1.0`. It's a minor version because every input accepted by 3.0.0 is still accepted and no field was removed or renamed. The changes add `score_basis`, `candidate_max_level` and the reason `unresolved_high_concern`, revise the rubric (signalled by `rubric: subjective-fit-v3`) and add five database entries (`2.4.0`). Updated the README download links, demo text and `serverInfo.version` checks, and published release `v3.1.0` with a reproducible ZIP and `.sha256`.
- [x] **Ship the next release** (`scripts/skincare.py`, `README.md`, release assets): Bumped `APP_VERSION` to `3.0.0` (major, because strict integrators see new required report fields, rubric `subjective-fit-v2` and stricter MCP parameters). Updated the README download links, demo text and `serverInfo.version` checks, and published release `v3.0.0` with a reproducible ZIP and `.sha256`. The release also adds the animated README mascot (`assets/mascot.svg`), which is now part of the installed bundle.
