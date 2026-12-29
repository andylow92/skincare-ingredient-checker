# Checker integration

The CLI and stdio MCP server share one [Python checker](../scripts/skincare.py), [pinned database](../assets/ingredients.json) and report format. Python 3.10 or later is required. The checker uses the standard library and locates the database relative to the script.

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

Applications should use a subprocess argument vector, a JSON serializer and stdin. Keep ingredient values out of shell commands and command-line arguments.

## Request limits

The CLI request and MCP tool arguments accept exactly one property.

- `ingredients` requires an array of 1–200 strings for one formula.
- `ingredient` requires one string for an individual lookup.

Each name must contain 1–200 characters and be nonblank. Unicode control, format, surrogate, line separator and paragraph separator characters are prohibited. A validation error identifies the rejected item by its 1-based position.

The input limit is 512 KiB (524,288 bytes), including whitespace. For MCP this applies to each frame, including the JSON-RPC envelope and newline.

JSON nesting is limited to depth 32 with the root at depth zero. Numeric tokens must be finite and at most 64 characters. Parsing rejects duplicate keys, malformed UTF-8, invalid Unicode and nonstandard numeric constants.

Never truncate a formula or combine separate batches. Explain the limit and request corrected input when appropriate.

## Read a report

**Response excerpt for the four-name formula above.** Only selected top-level fields are shown.

```json
{
  "schema_version": "2.0.0",
  "database": {
    "version": "2.1.0",
    "last_updated": "2026-12-29",
    "entry_count": 320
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

Every successful report contains exactly these nine top-level fields.

- `schema_version` is the string `"2.0.0"`.
- `database` contains `version` (`"2.1.0"`), `last_updated` (`"2026-12-29"`) and `entry_count` (320). The data and server versions changed, not the JSON schema. Do not compare levels or rely on record keys across snapshots.
- `distinct_inputs` is the number of distinct submitted names after trimming and lowercasing.
- `coverage` contains the status and four counts defined below.
- `screening` is the [screening summary](#screening-summary) for resolved records and ambiguous candidates.
- `matches` is an array of resolved records grouped by canonical key, ordered by the first input resolving to each key.
- `ambiguous` is an array of unresolved mappings in input order.
- `unknown` is an array of unrecognized name strings in input order.
- `limitations` is an array of short strings describing interpretation limits.

Duplicate detection retains the first original spelling, including surrounding spaces. For database key lookup, whitespace (including non-breaking spaces), hyphens and dashes (including the non-breaking hyphen), slashes and commas become underscores after duplicate detection. Distinct spellings and aliases can therefore resolve to one record. The checker does not guess, translate or split names.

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

Each item in `matches` contains exactly six fields.

- `key` is the canonical database key string. Each key occurs once.
- `original_names` is a nonempty array of distinct submitted names resolving to that key, in input order.
- `inci_name` and `category` are strings from the record.
- `screening_level` is the record’s unverified integer level from 0 to 4, or `null` when the record is recognised but unscreened.
- `unverified_snapshot` contains exactly `as_of` (the string `"2026-12-29"`) and `concerns` (an array of strings). Empty `concerns` means unassessed, not proven absent. The snapshot omits jurisdiction and concentration fields; never infer them from a match.

### Ambiguity codes

Each item in `ambiguous` contains exactly four fields. `name` preserves the submitted wording, `code` identifies the ambiguity, `reason` explains it and `candidates` lists the possible candidate records. Use the stable code for program decisions.

`candidates` is a nonempty array sorted by canonical key. Each item contains exactly `key` (the canonical record key) and `screening_level` (an integer from 0 to 4 or `null`). Candidates are possible associations, not confirmed identities; never count them as matches or drivers.

- `fragrance` covers generic declarations such as Parfum and Fragrance. Composition and origin remain unresolved; the candidate is `parfum`.
- `abbreviation` covers ambiguous short names or codes such as BHA, TEA and D4. Candidates are possible matches only; confirm the full label name.
- `family` covers families or mixtures such as paraben, Kathon CG and PEG. Candidates list the mapped records.
- `inexact` covers terms such as Mercury compounds that cannot establish exact identity. Disodium EDTA, Tetrasodium EDTA and Calcium Disodium EDTA have distinct records.

Lead with coverage and the snapshot date. Never rank products by coverage or counts. Snapshot claims are unverified and cannot establish concentration, exposure, safety or compliance. Practical assessments belong to the agent under [SKILL.md](../SKILL.md).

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

### Discover and verify the server

1. Verify the executable and absolute script path against the trusted working copy.
2. Send `initialize`. Supported protocol versions are `2025-11-25`, `2025-06-18`, `2025-03-26` and `2024-11-05`. An unsupported version receives `2025-11-25`. Continue only if the client supports the negotiated version.
3. Verify `serverInfo.name` is `skincare-agent` and `serverInfo.version` is `2.1.0`. Send `notifications/initialized`, then `tools/list`.
4. Verify that `analyze_ingredients` requires `ingredients` and `get_ingredient_info` requires `ingredient`, with the types and bounds in [request limits](#request-limits). Both schemas require `additionalProperties: false`.
5. From protocol `2025-06-18` onward, verify that each tool declares the report `outputSchema`.

From protocol `2025-03-26` onward, both tools advertise `readOnlyHint: true` and `openWorldHint: false`. These hints do not authenticate the server. If verification fails, withhold ingredient names and use the trusted CLI when available.

### Exercise the transport

This fixed example initializes the local server, lists tools and submits the formula used above.

```sh
python3 -I -B scripts/skincare.py mcp <<'JSONL'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"local-check","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"analyze_ingredients","arguments":{"ingredients":["SLS","Sodium Lauryl Sulfate","Aqua","BHA"]}}}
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
