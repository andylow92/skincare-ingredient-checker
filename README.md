<p align="center">
  <img src="assets/mascot.svg" width="200" alt="Skincare Agent mascot: a mint droplet whose eyes look around behind a dark visor, next to a yellow star">
</p>

# Skincare score calculator and ingredient checker for AI agents

Use **Skincare Agent** to compare products like moisturizers, cleansers and face oils. Paste the full ingredient list and tell your agent how you’ll use the product. You get a **fit score out of 10**, a verdict and the reasons behind it.

In [this comparison](#try-a-comparison), one face oil scores **8–9/10** and the other **6–7/10** because only one lists fragrance. If fragrance doesn’t matter to you, they tie. The range describes fit for your routine, not safety.

[Install the skill](#ask-your-agent-to-install-it) · [Use the calculator](#how-to-use-the-calculator) · [Compare two products](#try-a-comparison) · [Run it in a terminal](#try-it-without-installing)

The [skincare-agent skill](SKILL.md) works with Codex, Claude Code, OpenCode, GitHub Copilot, Gemini CLI, Cursor, Phantom, Hermes, OpenClaw and any agent that reads a skills directory. It combines an offline skincare ingredient checker, an [INCI decoder](#what-the-results-mean) and a product fit calculator. You can also look up cosmetic ingredients or check a label for fragrance without scoring it.

The [Python CLI](references/integration.md#cli) (`score`) and [local MCP server](references/integration.md#mcp-over-stdio) (`calculate_product_fit`) use the same [scoring rules](references/integration.md#product-fit-calculator). Both run on Python 3.10 or later without an account, API key or extra packages.

**Privacy:** Your agent or model provider may retain messages and photos. To keep your check on your device, [run the CLI without an agent](#try-it-without-installing).

## How to use the calculator

If you’ve [installed the skill](#ask-your-agent-to-install-it), paste this into a fresh chat:

> Use Skincare Agent to score this leave-on face oil out of 10. I use it every night and it’s been comfortable. I prefer no listed fragrance, but it’s not a dealbreaker. The full label is Squalane, Tocopherol, Parfum. What affects the score?

**Example result: 6–7/10, Caution.** The oil lists fragrance as “Parfum”. Assuming the oil otherwise fits your routine, that’s the only tradeoff. Here’s what changes when you keep the formula fixed and change only your preference:

| Your preference for the same face oil | Fit score | Verdict |
| :--- | :--- | :--- |
| I don’t mind listed fragrance. | **8–9/10** | Likely fine |
| I’d prefer to avoid it. | **6–7/10** | Caution |
| I won’t use products with listed fragrance. | **0–2/10** | Avoid |

For your own product, paste the full ingredient list. Say where and how often you use it, whether you rinse it off and what matters to you. If your agent can read photos or browse, you can send a clear label photo or product link instead.

Your agent checks the label and assesses the formula and intended use. The calculator gives the same range for the same inputs. If the label is incomplete or the evidence is too weak, your agent explains what’s missing instead of guessing a score. You don’t need to write JSON or set up a server.

## Ask your agent to install it

Copy this request into your agent:

> Install Skincare Agent from <https://github.com/andylow92/skincare-ingredient-checker> using the setup rules in the README. Verify the installed copy, then tell me where it’s installed and whether you can find the skill. Don’t replace existing work or change my settings.

If you already extracted the [release ZIP](https://github.com/andylow92/skincare-ingredient-checker/releases/tag/v3.0.0), substitute the folder path for the repository URL. Start a fresh session after installation. If your agent can’t run local commands, [try the calculator yourself](#try-it-without-installing).

## Try a comparison

Ask your agent to score both products for the same use:

> Score these two leave-on face oils for nightly use. I’ve used both comfortably. I prefer no listed fragrance, but it’s not a dealbreaker. These are the full labels.
>
> A: Squalane, Tocopherol
>
> B: Squalane, Tocopherol, Parfum

| Oil | Fit score | Verdict | What made the difference |
| :--- | :--- | :--- | :--- |
| A | **8–9/10** | Likely fine | No generic fragrance declaration on the label |
| B | **6–7/10** | Caution | Lists “Parfum”, a tradeoff for your preference |

**Pick A for this routine.** The example assumes both oils otherwise fit your needs. If you don’t mind listed fragrance, both score **8–9/10**.

The December 31, 2026 database matches 2 of 2 names for A and 2 of 3 for B. It recognizes Squalane and Tocopherol but hasn’t screened either. “Parfum” doesn’t identify the mixture. Its absence doesn’t prove A is fragrance-free.

## Try it without installing

Download and extract [skincare-agent-3.0.0.zip](https://github.com/andylow92/skincare-ingredient-checker/releases/download/v3.0.0/skincare-agent-3.0.0.zip) or use a trusted checkout. Open a terminal in the folder containing this README. With Python 3.10 or later, run:

```sh
python3 -I -B scripts/skincare.py demo
```

Expect `Skincare Agent 3.0.0 ready. Matched 2 of 3 names.` and `Example fit: 6-7/10 (Caution)`. If you see an older version, switch to the 3.0.0 folder. If you also installed the skill, [update it](#verify-update-or-remove).

### Calculate a product score

`demo` runs a fixed example. Run `python3 -I -B scripts/skincare.py --help` (or `--version`) to see all subcommands and formatting options (`--format text`, `--format markdown`, `--pretty`).

To score [oil B](#try-a-comparison) quickly from a terminal with flags (or use `--interactive` for guided prompts):

```sh
python3 -I -B scripts/skincare.py score \
  --text "Squalane, Tocopherol, Parfum" \
  --complete --use match --formula match --fragrance prefer_unlisted \
  --format text
```

For programmatic callers or scripts (recommended when keeping label text out of command-line arguments), pass one JSON object on stdin:

```sh
python3 -I -B scripts/skincare.py score <<'JSON'
{
  "ingredients": ["Squalane", "Tocopherol", "Parfum"],
  "label_complete": true,
  "evidence": "supported",
  "use_fit": "match",
  "formula_fit": "match",
  "fragrance_preference": "prefer_unlisted"
}
JSON
```

Read `"band":[6,7]` as **6–7/10**. The `verdict` is `Caution`, and `drivers` identifies `listed_fragrance`. To reproduce the [other two results](#how-to-use-the-calculator), change `prefer_unlisted` to `none` for **8–9/10** or `avoid_listed` for **0–2/10**. To score oil A instead, keep `prefer_unlisted` and remove `, "Parfum"`.

### Compare products side-by-side

Use `compare` to check, score and rank 2–10 products under the same fragrance preference (preserving ties and leaving incomplete or unsupported formulas unranked):

```sh
python3 -I -B scripts/skincare.py compare \
  --product "Oil A=Squalane, Tocopherol" \
  --product "Oil B=Squalane, Tocopherol, Parfum" \
  --complete --fragrance prefer_unlisted --format markdown
```

You can also pass `--product-file "Name=label.txt"` or send a structured comparison JSON object on stdin (matching the `compare_products` MCP tool).

### How scoring works

**To score your own product**, [check its ingredients](#check-ingredients-without-a-score) first. Then choose all six inputs for that product. The calculator applies the same rules to the same inputs. It can’t infer your goals from a label.

| Field | What to enter |
| :--- | :--- |
| `ingredients` | Copy the same list from your ingredient check, one quoted name per item. |
| `label_complete` | `true` only if you have the full label for this product. Otherwise use `false`. |
| `evidence` | Use `supported` if you can justify your choices, `limited` for minor uncertainty or `insufficient` if gaps could change the result. Use `reviewed_gaps` only if you’ve independently checked all unresolved names and they don’t affect the decision. |
| `use_fit` | Compare where, how often and how long you use it with the directions: `match`, `tradeoff`, `conflict` or `unknown`. |
| `formula_fit` | Use the same choices for how the formula fits your goals. Use `strong` only with specific evidence in its favor. |
| `fragrance_preference` | `none` for no preference, `prefer_unlisted` if you’d prefer no listed fragrance (such as “Parfum”), or `avoid_listed` if it’s a dealbreaker. If essential oils and declared allergens such as Limonene matter too, use `prefer_fragrance_free` or `avoid_all_fragrance`. Don’t count it again in `formula_fit` or `use_fit`. |

`"band":null` means **no score**, not zero. Check `reason` to see why. For example, `incomplete_label` means you need the full ingredient list, and `screening_alert` means an ingredient has an EU Annex II (prohibited-list) reference you should verify first. A few unrecognized names don’t block the score: if at least 3 of every 4 names are recognized and none of the unrecognized ones could be a flagged ingredient, you get a slightly wider range marked `"score_basis":"matched_only"`, with the unrecognized names listed. Ingredient counts and screening levels don’t earn or lose points. Every result also lists `fragrance_signals` and `screening_alerts`, so they stay visible even when they don’t change the score. See the [scoring rules and reasons](references/integration.md#product-fit-calculator).

### Check ingredients without a score

Paste a raw label directly with `check` (commas inside chemical names like `1,2-Hexanediol` are preserved automatically; use `--file path.txt` or `--label-stdin` to keep labels out of command-line arguments):

```sh
python3 -I -B scripts/skincare.py check \
  --text "Aqua, Glycerin, 1,2-Hexanediol, Parfum" \
  --format text
```

Or pass strict JSON on standard input (the default for scripts and agents):

```sh
python3 -I -B scripts/skincare.py <<'JSON'
{"ingredients":["Aqua","Glycerin","Parfum"]}
JSON
```

The [JSON report](references/integration.md#read-a-report) shows two matches (`Aqua` and `Glycerin`) and one ambiguous name (`Parfum`). The label declares fragrance without identifying its components. Add `--pretty` for indented JSON or `--format text` / `--format markdown` for readable summaries. Agents and automated callers should always pass JSON through standard input, never by interpolating untrusted labels into shell commands.

## Setup rules for agents

1. Install only on request. Use the exact source the user shared. Inspect [the installer](scripts/install.py) and [the checker](scripts/skincare.py). Check `python3 --version` for Python 3.10 or later. Don’t install dependencies, ask for keys or use administrator access.
2. Identify one local agent and the intended profile or workspace. Ask if the destination is unclear. State the path before writing. If the agent isn’t listed below, ask for its documented skills directory and use `custom --target`, or use the [local checker](#try-it-without-installing). Never guess a destination.
3. Run the matching command below, then [verify](#verify-update-or-remove) from the same source folder. Both commands must exit successfully and print `Matched 2 of 3 names.` and `Example fit: 6-7/10 (Caution)`. Stop on conflicts or a failed check.
4. Report the version, path and verification result. Check whether the host lists `skincare-agent` in a fresh session if possible. Report discovery separately from the local test. Don’t enable MCP or change settings.
5. Update or remove only on explicit request. Use the same host and destination. Verify after updating. After removal, check that the managed folder is gone. Leave the source folder and other skills alone.

## Install by hand

Choose **one** command below. Run it from the extracted folder, outside your skills directory. Review the [installer](scripts/install.py) before running it as your normal user.

| Agent | Command | Skill directory |
| :--- | :--- | :--- |
| Codex | `python3 -I -B scripts/install.py codex` | `~/.agents/skills/skincare-agent` |
| Claude Code | `python3 -I -B scripts/install.py claude` | `~/.claude/skills/skincare-agent` |
| OpenCode | `python3 -I -B scripts/install.py opencode` | `~/.config/opencode/skills/skincare-agent` |
| GitHub Copilot | `python3 -I -B scripts/install.py copilot` | `~/.copilot/skills/skincare-agent` |
| Gemini CLI | `python3 -I -B scripts/install.py gemini` | `~/.gemini/skills/skincare-agent` |
| Cursor | `python3 -I -B scripts/install.py cursor` | `~/.cursor/skills/skincare-agent` |
| Phantom | `python3 -I -B scripts/install.py phantom` | `~/.eigenoid/phantom/config/skills/skincare-agent` |
| Hermes | `python3 -I -B scripts/install.py hermes` | `$HERMES_HOME/skills/skincare-agent` or `~/.hermes/skills/skincare-agent` by default |
| OpenClaw | `python3 -I -B scripts/install.py openclaw --workspace "$HOME/.openclaw/workspace"` | `skills/skincare-agent` inside the specified workspace |
| Any other agent | `python3 -I -B scripts/install.py custom --target "/absolute/path/to/skills"` | `skincare-agent` inside that existing skills directory |

Use your actual OpenClaw workspace if it differs. For Hermes, check that the shell targets the intended profile. OpenCode, Copilot, Gemini CLI, Cursor and many other agents also read the shared Codex directory `~/.agents/skills`, so one `codex` install often serves several agents. If an agent reads more than one of these directories, install into only one of them to avoid duplicate skills. If you need isolation, [run the checker in place](#try-it-without-installing).

The installer checks the copy, prints its path and exits successfully only if the demo passes. Start a new session and ask the agent to use `skincare-agent` for the comparison above. The demo checks the local files, not whether your agent has loaded them.

## Verify, update or remove

Keep the extracted source folder for verification and removal. The examples use `codex` for Codex; substitute the host name you installed with. For OpenClaw, include the same `--workspace` option after the action, and for `custom`, the same `--target`.

To update, extract the new release into a separate folder outside your skills directory and review it. From that new folder, run `update` and then `verify` for the same host and destination.

| Action | Command |
| :--- | :--- |
| Verify the installed copy against this release | `python3 -I -B scripts/install.py codex verify` |
| Update from a newly downloaded, reviewed release | `python3 -I -B scripts/install.py codex update` |
| Remove only the managed skill | `python3 -I -B scripts/install.py codex uninstall` |

The installer stops if it finds an unmanaged folder, links, extra files or local edits. Back up your work before resolving a conflict. Don’t bypass a failed database check. Start a fresh session after a change.

## What the results mean

INCI is the standard naming system for cosmetic ingredients. For example, “Aqua” on a label means water.

The [database](assets/ingredients.json) covers 1,117 entries. Of these, 198 have a reference to check and 919 are unscreened. Each match shows a simplified category (such as `uv_filter`, `emollient` or `exfoliant`), its historical EU functions and related names such as `CI 77891` for titanium dioxide. A match identifies a name. Unknown names and ambiguous labels stay separate. **No result proves a product is safe or compliant.**

## Use the calculator with an MCP server

The optional [local Model Context Protocol (MCP) server](references/integration.md#mcp-over-stdio) runs over standard input and output. Installing the skill doesn’t register it. Once you verify the connection, choose the tool for your task:

| Task | MCP tool |
| :--- | :--- |
| Look up a single ingredient | `get_ingredient_info` |
| Check an INCI list for matches, ambiguities and unknown names | `analyze_ingredients` |
| Calculate a product’s fit score and see what affected it | `calculate_product_fit` after `analyze_ingredients` |
| Compare 2–10 products side-by-side under the same preference | `compare_products` after `analyze_ingredients` |

For a comparison, inspect each formula first, then use `compare_products` (or score each formula separately) using the same routine and preferences.

## Skill, data and licensing

- [Skill behavior and privacy rules](SKILL.md)
- [Data sources, limits and reuse terms](DATA.md)
- [Security and reporting](SECURITY.md)
- [Software license](LICENSE) (original code and documentation only)
