# Checker integration

The CLI and stdio MCP server share one [Python checker](../scripts/skincare.py) and [pinned database](../assets/ingredients.json). Run an ingredient lookup first. For a product assessment, follow it with the [fit calculator](#product-fit-calculator). The two results have separate formats. Both use Python 3.10 or later, the standard library and the database next to the skill.

Use the same trusted working copy for the skill, CLI and MCP server. See [SKILL.md](../SKILL.md) for interpretation, [SECURITY.md](../SECURITY.md) for privacy and [DATA.md](../DATA.md) for the review priorities, sources and reuse notices. Run `python3 -I -B scripts/skincare.py demo` for an offline check.

## CLI

Run these fixed examples from the repository root in a POSIX shell.

### One formula

This example sends a complete JSON request through stdin.

```sh
python3 -I -B scripts/skincare.py <<'JSON'
{"ingredients":["SLS","Sodium Lauryl Sulfate","Aqua","BHA"]}
JSON
```

### One name

```sh
python3 -I -B scripts/skincare.py <<'JSON'
{"ingredient":"Lilial"}
JSON
```

Supply exactly one UTF-8 JSON object. Success writes one JSON line to stdout and exits with status zero. Invalid requests and database failures return an object containing `error` and a nonzero exit status.

Run `python3 -I -B scripts/skincare.py --help` (or `<subcommand> --help`) for usage and `--version` for the checker, database and schema versions. All lookup, scoring and comparison commands support `--format json|text|markdown` (default: `json`, or `text` for `score --interactive`) and `--pretty` (indented JSON).

### Raw label parsing (`check`, `score`, `compare`)

For direct human terminal use, `check`, `score` and `compare` accept raw pasted ingredient lists via `--text`, `--file` or `--label-stdin` (and `--ingredient` on `check`, `--interactive` on `score`, `--product NAME=LABEL` / `--product-file NAME=PATH` on `compare`). The parser strips optional `Ingredients:` / `INCI:` headers, handles commas, semicolons, bullets and line-separated lists, and preserves commas inside parentheses and chemical locants such as `1,2-Hexanediol` and `Benzene-1,4-diol`.

Applications and agents should still use a subprocess argument vector, a JSON serializer and stdin. Keep untrusted ingredient values out of shell commands and command-line arguments.

## Request limits

Ingredient lookups accept exactly one property. The calculator takes six fields, with the same name and transport limits.

- `ingredients` requires an array of 1–200 strings for one formula.
- `ingredient` requires one string for an individual lookup.

Each name must contain 1–200 characters and be nonblank. Unicode control, format, surrogate, line separator and paragraph separator characters are prohibited. A validation error identifies the rejected item by its 1-based position.

The input limit is 512 KiB (524,288 bytes), including whitespace. For MCP this applies to each frame, including the JSON-RPC envelope and newline.

JSON nesting is limited to depth 32 with the root at depth zero. Numeric tokens must be finite and at most 64 characters. Parsing rejects duplicate keys, malformed UTF-8, invalid Unicode and nonstandard numeric constants.

Never truncate a formula or combine separate batches. Explain the limit and request corrected input when appropriate.

## Product fit calculator

Run `python3 -I -B scripts/skincare.py score` with one JSON object on stdin, or call `calculate_product_fit` with that object as its arguments. The [worked example](../README.md#try-it-without-installing) scores a face oil. Use a separate request per product, with these six required fields and no extras:

| Field | Values | How to choose |
| :--- | :--- | :--- |
| `ingredients` | Array of names | Reuse the exact list from `analyze_ingredients`. The calculator repeats the lookup locally. |
| `label_complete` | Boolean | Confirm that you have the full label for this variant. Database coverage can’t establish this. |
| `evidence` | `supported`, `limited`, `reviewed_gaps`, `insufficient` | Use `limited` for nondecisive uncertainty. Reserve `reviewed_gaps` for after you independently check every unresolved name and every screening alert. Use `insufficient` if missing facts could change the decision. |
| `use_fit` | `match`, `tradeoff`, `conflict`, `unknown` | Compare the intended site, duration and frequency with the directions. |
| `formula_fit` | Same as `use_fit`, plus `strong` | Judge the formula against the stated goals. Reserve `strong` for specific positive evidence, never the absence of a flag. |
| `fragrance_preference` | `none`, `prefer_unlisted`, `avoid_listed`, `prefer_fragrance_free`, `avoid_all_fragrance` | No preference; a preference against (`prefer_unlisted`) or firm exclusion of (`avoid_listed`) a generic fragrance declaration; or the same two strengths covering declared fragrance allergens and essential oils too. |

Choose `tradeoff` for a compromise and `conflict` for a known trigger or substantial mismatch. Count each issue once. If a preference concerns fragrance, don’t repeat it in `formula_fit` or `use_fit`. A generic declaration is the `fragrance` ambiguity code, including Parfum and its aliases. Declared fragrance allergens are matches with category `fragrance`; essential oils are matches with category `essential_oil`. Whatever the preference, fragrance exposure counts once per product, regardless of how many names appear. The calculator never infers a mixture’s contents or treats a fragrance category as proof of added perfume.

### Read the result

The twelve result fields are:

- `rubric`: `subjective-fit-v3`.
- `band`: an inclusive integer pair out of 10, or `null`.
- `verdict`, `reason` and `drivers`.
- `score_basis`: `complete` (every name resolved), `reviewed` (the caller independently reviewed the unresolved names with `reviewed_gaps`), `matched_only` (unresolved names weren't assessed; the score covers matched ingredients only), or `null` when withheld.
- `coverage`: the same shape as an ingredient report’s `coverage`.
- `unresolved`: `unknown` name strings and non-fragrance `ambiguous` `{name, code, candidate_max_level}` items. `candidate_max_level` is the strongest screening level among that name’s candidates, or `null`.
- `evidence_applied`: the evidence level actually used. `reviewed_gaps` with nothing to review is applied as `supported`, so it never widens the range.
- `fragrance_signals`: `generic_declarations` (submitted names), `declared_allergens` and `essential_oils` (INCI names). It is reported whether or not the preference counted them.
- `screening_alerts`: `{key, inci_name, screening_reference}` for each matched level-4 (Annex II) record.
- `limitation`.

The calculator trusts the caller’s categories. The same inputs produce the same result, but the categories involve judgment. This is an editorial rubric, not a validated safety measure.

First check for a withheld result. `band` and `verdict` are both `null`, `drivers` is empty and `reason` explains the gap:

- `incomplete_label`: the caller hasn’t confirmed the full label.
- `no_matches` or `single_match`: fewer than two distinct database records resolved. Duplicates and aliases don’t qualify.
- `insufficient_evidence`: evidence is insufficient or either fit judgment is `unknown`.
- `screening_alert`: a matched record has an Annex II (level 4) reference. Verify its identity, exceptions and current local rules independently. Only then use `reviewed_gaps`, and report the alert with the result.
- `unresolved_high_concern`: an unresolved ambiguous name could be a level 3 or 4 record (for example `paraben`, `D4` or `Kathon CG`), or the preference is `avoid_all_fragrance` and an unresolved name could be an undeclared fragrance ingredient. Resolve or independently check the names, then use `reviewed_gaps`.
- `unresolved_names`: fewer than 3 of every 4 distinct names resolved. Use `reviewed_gaps` only after checking each gap independently. If the fragrance composition matters, mark evidence `insufficient` even when all other names resolve.

Unresolved names don’t always withhold the score. When no reason above applies and at least 3 of every 4 distinct names resolve, the calculator scores the matched ingredients only. It sets `score_basis` to `matched_only`, widens the band by one step and lists the unresolved names. Unknown names and non-fragrance ambiguous names count as unresolved; a generic fragrance declaration counts as resolved because `fragrance_preference` handles it. `fragrance_signals` and `screening_alerts` can only describe resolved names.

Screening levels still never add or remove points. An alert only withholds the band until it is reviewed.

Otherwise, use the first applicable row. `prefer_unlisted` and `avoid_listed` add one tradeoff or conflict (driver `listed_fragrance`) for a generic declaration. `prefer_fragrance_free` and `avoid_all_fragrance` add one tradeoff or conflict (driver `fragrance_ingredients`) for a generic declaration, a declared allergen or an essential oil. `none` has no effect.

| Condition | `reason` | Base `band` | `verdict` |
| :--- | :--- | :--- | :--- |
| Any conflict | `conflict` | 0–2 | Avoid |
| At least two independent tradeoffs | `multiple_tradeoffs` | 4–5 | Caution |
| One tradeoff | `tradeoff` | 6–7 | Caution |
| Strong formula fit | `strong` | 9–10 | Likely fine |
| Both assessments match | `match` | 8–9 | Likely fine |

For an applied `limited` or `reviewed_gaps`, the lower bound drops by one, and a `matched_only` basis drops it by one more; for example, a match scored on matched ingredients with limited evidence becomes 6–9. At zero, the upper bound rises by one instead. The verdict doesn’t change. `drivers` lists the factors behind the winning rule (`use_fit`, `formula_fit`, `listed_fragrance` or `fragrance_ingredients`), or none for a plain match. `limitation` states that the result describes subjective fit, not safety or medical advice.

Report the band unchanged, explain the decisive factors and keep the ingredient findings separate. Always report `screening_alerts`, and report `fragrance_signals` whenever fragrance matters to the user, even if they didn’t change the band. For a `matched_only` basis, say the score covers matched ingredients only and name the unresolved ones. A withheld result is a successful call, not a score of zero. If the request fails or the result is inconsistent, omit the rating and ranking. Never estimate a replacement.

## Side-by-side comparison (`compare` / `compare_products`)

Run `python3 -I -B scripts/skincare.py compare` with one JSON object on stdin, or call `compare_products` over MCP with that object as its arguments. Supply exactly two top-level fields (`additionalProperties: false`):

- `fragrance_preference`: one of the five calculator preferences, applied to every product in the comparison.
- `products`: array of **2 to 10** product objects, each requiring unique nonblank `name` (1–100 chars), `ingredients`, `label_complete`, `evidence`, `use_fit` and `formula_fit`.

The response (`schema_version: "1.2.0"`) returns `rubric`, `database`, `fragrance_preference`, `results` (per-product `coverage`, `screening`, `fit`, `rank` and `tied` in input order), `ranking` (sorted best-to-worst by rule and then the band’s lower bound, using competition ranking `1, 1, 3` on ties and never breaking ties by coverage or screening level; a band widened by limited evidence or a `matched_only` basis can therefore rank just below an equally good, more certain one), `unranked` (`{name, reason}` for products whose `fit.band` is `null`) and `limitation`.

## Read a report

**Response excerpt for the four-name formula above.** Only selected top-level fields are shown.

```json
{
  "schema_version": "2.2.0",
  "database": {
    "version": "2.4.0",
    "last_updated": "2026-12-31",
    "entry_count": 1117
  },
  "distinct_inputs": 4,
  "coverage": {
    "status": "partial",
    "matched_inputs": 3,
    "unknown_inputs": 0,
    "ambiguous_inputs": 1,
    "unique_matches": 2
  },
  "screening": {
    "highest_level": null,
    "unresolved_max_level": null,
    "unscreened_matches": 2,
    "driver_keys": [],
    "level_counts": [0, 0, 0, 0, 0]
  },
  "unknown": []
}
```

SLS and Sodium Lauryl Sulfate resolve to one record. Both that record and Aqua are unscreened. BHA is ambiguous and its candidate has no level either.

### Report fields

Every successful ingredient lookup contains exactly these nine top-level fields.

- `schema_version` is the string `"2.2.0"`.
- `database` contains `version` (`"2.4.0"`), `last_updated` (`"2026-12-31"`) and `entry_count` (1117). The database, ingredient report and server have independent versions. Do not compare levels or rely on record keys across snapshots.
- `distinct_inputs` is the number of distinct submitted names after trimming and lowercasing.
- `coverage` contains the status and four counts defined below.
- `screening` is the [screening summary](#screening-summary) for resolved records and ambiguous candidates.
- `matches` is an array of resolved records grouped by canonical key, ordered by the first input resolving to each key.
- `ambiguous` is an array of unresolved mappings in input order.
- `unknown` is an array of unrecognized name strings in input order.
- `limitations` is an array of short strings describing interpretation limits.

Duplicate detection retains the first original spelling, including surrounding spaces. For database lookup, runs of whitespace (including non-breaking spaces) collapse before exact INCI matching and explicit bilingual pair checks (`Aqua (Water)`, `Water (Aqua)`, `Parfum (Fragrance)`, `Fragrance (Parfum)`, `Dibutyl Phthalate (DBP)`, `Diethyl Phthalate (DEP)`). For key normalization, a single trailing period is stripped and whitespace, hyphens and dashes (including the non-breaking hyphen and Unicode minus), slashes and commas become underscores after duplicate detection. Distinct spellings and aliases can therefore resolve to one record. The checker does not guess, translate or split arbitrary names.

Exact record names take precedence. `Lilial` and `Butylphenyl Methylpropional` resolve to the same key. Short codes, grouped mercury terms and generic fragrance declarations remain ambiguous even when a record uses that spelling. Display names can include chemical names and family terms, not just INCI names.

### Coverage

`coverage` contains exactly `status`, `matched_inputs`, `unknown_inputs`, `ambiguous_inputs` and `unique_matches`. All counts are nonnegative integers.

- `matched_inputs` counts distinct names that resolved, including recognised but unscreened records.
- `unknown_inputs` equals the length of `unknown`.
- `ambiguous_inputs` equals the length of `ambiguous`.
- `unique_matches` equals the length of `matches`.

The first three counts sum to `distinct_inputs`. The lengths of all `original_names` arrays sum to `matched_inputs`. Each distinct input appears in exactly one outcome.

`status` is `none` when no names resolve, `partial` when some resolve and `complete` when all resolve. An entirely ambiguous list has status `none`.

### Screening summary

`screening` summarizes unique resolved records and the candidate records of ambiguous names, not the entire product. It has five fields:

- `highest_level`: maximum `screening_level` among unique resolved records that have a level, or `null` when no matched record is screened.
- `unresolved_max_level`: maximum `screening_level` among the candidate records listed in `ambiguous` that have a level, or `null` when no candidate has a level.
- `unscreened_matches`: number of unique resolved records with `screening_level` `null` (recognised but unscreened). These records count as matches for coverage and never contribute to `highest_level`, `driver_keys` or `level_counts`.
- `driver_keys`: sorted canonical keys of screened resolved records tied at `highest_level` when that level is positive. Empty if no screened resolved level exceeds zero.
- `level_counts`: five counts for screened resolved records at levels 0 through 4 in that order. Their sum plus `unscreened_matches` equals `coverage.unique_matches`.

Unknown names affect coverage only. Ambiguous names affect coverage and `unresolved_max_level`; they never enter `matches`, `highest_level`, `driver_keys` or `level_counts`. A level-0 `highest_level` can therefore coexist with a positive `unresolved_max_level`. Never present such a result as unflagged. `screening_level: null` means recognised but unscreened, never level 0 or safe. Aliases never add a second record, and a lower-level match cannot offset a stronger flag. A single level-2 record and three level-2 records both yield `highest_level` 2, but the counts and drivers distinguish them. This avoids inventing cumulative effects from a label without doses or exposure data.

If only level-0 records resolve, `highest_level` is 0 even if most inputs are unknown. If only unscreened records match, `highest_level` is `null` while coverage can still be `complete`. Use coverage, `unscreened_matches`, `unresolved_max_level` and the actual findings, not a headline grade. Levels are not safety percentages. Do not use them to rank products, infer clinical safety or calculate the agent’s subjective fit range.

### Matches

Each item in `matches` contains exactly eleven fields.

- `key` is the canonical database key string. Each key occurs once.
- `original_names` is a nonempty array of distinct submitted names resolving to that key, in input order.
- `inci_name` is a string from the record. `category` is one simplified display role, such as `uv_filter`, `emollient`, `exfoliant` or `unclassified` (see [DATA.md](../DATA.md#categories-and-functions)).
- `inventory_functions` is an array of the historical functions the 2006 EU inventory lists for that exact name, in source order. It is empty when the name is not in that inventory. A function is a possible role, not the role in a specific product.
- `screening_level` is the record’s unverified integer level from 0 to 4, or `null` when the record is recognised but unscreened.
- `screening_reference` is the dated CELEX document and provision behind the review prompt (for example, `"32024R0996 III/376"`), or `null` when `screening_level` is `null`.
- `source_url` and `source_entry` identify the source document URL and glossary/annex entry locating the ingredient name.
- `related` is an array of linked records, each with exactly `key`, `inci_name`, `relation` (`alternate_name` for another glossary name of the same material, or `colorant_name` for the colour index name of the same substance) and that record’s own `screening_level`. Related records are not matches: they never change coverage or screening counts, and a level never transfers between them.
- `unverified_snapshot` contains exactly `as_of` (the string `"2026-12-31"`) and `concerns` (an array of strings). Empty `concerns` means unassessed, not proven absent. The snapshot omits jurisdiction and concentration fields; never infer them from a match.

### Ambiguity codes

Each item in `ambiguous` contains exactly four fields. `name` preserves the submitted wording, `code` identifies the ambiguity, `reason` explains it and `candidates` lists the possible candidate records. Use the stable code for program decisions.

`candidates` is a nonempty array sorted by canonical key. Each item contains exactly `key` (the canonical record key) and `screening_level` (an integer from 0 to 4 or `null`). Candidates are possible associations, not confirmed identities; never count them as matches or drivers.

- `fragrance` covers generic declarations such as Parfum and Fragrance. Composition and origin remain unresolved; the candidate is `parfum`.
- `abbreviation` covers ambiguous short names or codes such as BHA, TEA and D4. Candidates are possible matches only; confirm the full label name.
- `family` covers families or mixtures such as paraben, Kathon CG and PEG. Candidates list the mapped records.
- `inexact` covers terms such as Mercury compounds that cannot establish exact identity. Disodium EDTA, Tetrasodium EDTA and Calcium Disodium EDTA have distinct records.

Show coverage and the snapshot date separately from the fit score. Never rank products by coverage or counts. Snapshot claims are unverified and cannot establish concentration, exposure, safety or compliance. Follow [SKILL.md](../SKILL.md) when choosing the calculator inputs.

## MCP over stdio

Run `pwd -P` from the repository root and substitute that absolute directory for `/absolute/path/to/skincare-agent` in this example. Adjust the configuration format to your client.

```json
{
  "mcpServers": {
    "skincare-agent": {
      "command": "python3",
      "args": ["-I", "-B", "/absolute/path/to/skincare-agent/scripts/skincare.py", "mcp"]
    }
  }
}
```

The transport is newline-delimited UTF-8 JSON-RPC 2.0 over stdin and stdout. Send one object per line. Requests use string or integer IDs. Notifications receive no response. Closing stdin ends the server.

`initialize` accepts only `protocolVersion` (required), `capabilities` and `clientInfo` (plus `_meta`); unknown parameters return `-32602`. `tools/list` returns every tool on one page and never issues a cursor, so any supplied `cursor` returns `-32602`. The server answers `ping`, `tools/list` and `tools/call` sent before `initialize` using the newest protocol behaviour, and a repeated `initialize` renegotiates the protocol for later calls. Clients should still initialize first.

The server also sends policy `instructions` from `initialize` once per session. Tool descriptions stay short and task-specific instead of repeating that policy.

### Discover and verify the server

1. Verify the executable and absolute script path against the trusted working copy.
2. Send `initialize`. Supported protocol versions are `2025-11-25`, `2025-06-18`, `2025-03-26` and `2024-11-05`. An unsupported version receives `2025-11-25`. Continue only if the client supports the negotiated version.
3. Verify `serverInfo.name` is `skincare-agent` and `serverInfo.version` is `3.1.0`. Send `notifications/initialized`, then `tools/list`.
4. Verify that `analyze_ingredients` requires `ingredients` and `get_ingredient_info` requires `ingredient`, with the types and bounds in [request limits](#request-limits). Check `calculate_product_fit` against the [calculator contract](#product-fit-calculator) and `compare_products` against the [comparison contract](#side-by-side-comparison-compare--compare_products). All four input schemas require `additionalProperties: false`.
5. From protocol `2025-06-18` onward, verify the `outputSchema` for each tool: the ingredient report for lookups, the fit result for `calculate_product_fit` and the comparison result for `compare_products`.

From protocol `2025-03-26` onward, all four tools advertise `readOnlyHint: true` and `openWorldHint: false`. These hints do not authenticate the server. If verification fails, withhold the request and use the trusted CLI when available.

### Exercise the transport

This example initializes the server, lists tools, checks oil B from the README and scores it. Call 4 should return `[6,7]` and `Caution`.

```sh
python3 -I -B scripts/skincare.py mcp <<'JSONL'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"local-check","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"analyze_ingredients","arguments":{"ingredients":["Squalane","Tocopherol","Parfum"]}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"calculate_product_fit","arguments":{"ingredients":["Squalane","Tocopherol","Parfum"],"label_complete":true,"evidence":"supported","use_fit":"match","formula_fit":"match","fragrance_preference":"prefer_unlisted"}}}
JSONL
```

The server also supports `ping`. Check for a JSON-RPC `error` first. For `tools/call`, require `result.isError` to be false and parse `result.content[0].text` as JSON. Validate the same report contract as the CLI. From protocol `2025-06-18` onward, successful calls also return the same report in `result.structuredContent`, which conforms to the tool’s `outputSchema`; prefer it when available and require it to equal the parsed text block. Tool failures return `isError: true` with an error object encoded in the text and no `structuredContent`.

Malformed or oversized frames produce `-32700`. The server discards the remainder of an oversized frame before reading the next one. Other errors include `-32600` for invalid requests, `-32601` for unknown methods and `-32602` for invalid parameters or unknown tools.

## Troubleshooting

- **Missing skill or script.** Check the [skill folder](../README.md#install-by-hand), Python version and working directory. Use an absolute interpreter path if the client cannot find `python3`.
- **Silent MCP server.** Check the `mcp` argument and send a newline-terminated request with an ID.
- **Unexpected server or schema.** Stop before sending names. Verify the configuration, reconnect and inspect `tools/list`.
- **Invalid input.** Check encoding, JSON shape, name lengths and frame size. Send a corrected request.
- **Database error.** Restore the trusted matching script and asset with their exact bytes. Never bypass verification.
- **Failed or malformed report.** Report the check as unavailable. Do not infer unknown names or other findings.
- **Valid report with no matches.** Explain the coverage gap. Ask for fuller names if transcription or abbreviations are uncertain. Withhold ratings and rankings.

Run the isolated test suite from the repository root.

```sh
python3 -I -S -B -m unittest discover -s tests -v
```
