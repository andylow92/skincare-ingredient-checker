# Skincare Agent

**Get a skincare product score out of 10.** Give your agent the full ingredient list and tell it how you’ll use the product. You can compare products side by side and see what changes the score.

In [this comparison](#try-a-comparison), a preference against listed fragrance puts one face oil at **8–9/10** and another at **6–7/10**. The range describes fit for your routine, not safety. If the evidence falls short, you’ll see what’s missing instead of a score.

Skincare Agent is an offline skincare ingredient checker and INCI decoder for AI agents. The [skincare-agent skill](SKILL.md) works with Codex, Claude Code, Hermes and OpenClaw. It can also look up cosmetic ingredients or check a label for fragrance.

The [Python CLI](references/integration.md#cli) and optional [local MCP server](references/integration.md#mcp-over-stdio) (Model Context Protocol) use the same checker. It runs on Python 3.10 or later with no account, API key or extra packages.

**Privacy:** Your agent or model provider may retain messages and photos. To keep your check on your device, [run the CLI without an agent](#try-it-without-installing).

Paste the ingredient list as written. Your agent can also use a label photo if it can read images, or a product URL if it can browse.

## Ask your agent to install it

Give your agent the link to this repository or the extracted release folder. Then send:

> Install Skincare Agent from the source I shared. Follow the setup rules in the README. Verify the installed copy, then tell me where it’s installed and whether you can find the skill. Don’t replace existing work or change my settings.

Start a fresh session after installation. If your agent can’t run local commands, [try the checker yourself](#try-it-without-installing).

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

**Pick A for this routine.** The example assumes both oils otherwise fit your use and goals. B’s lower score reflects your preference, not a finding that it’s harmful. If you have no fragrance preference, the two tie.

The December 29, 2026 database matches 2 of 2 names for A and 2 of 3 for B. It recognizes Squalane and Tocopherol but hasn’t screened either. “Parfum” doesn’t identify the mixture. Its absence doesn’t prove A is fragrance-free.

## How scoring works

Your agent checks the label and assesses how the formula fits your intended use. The [calculator](references/integration.md#product-fit-calculator) applies the same rules to those inputs every time. Different assessments can produce different ranges. Ingredient counts and screening levels never earn or lose points.

You don’t need a separate skill or server. For a question like “Does this list fragrance?”, the agent answers directly without scoring the product.

## Try it without installing

Download the ZIP and extract it, or use a trusted checkout. In the folder containing this README, run:

```sh
python3 -I -B scripts/skincare.py demo
```

Expect `Skincare Agent 2.2.0 ready. Matched 2 of 3 names.` and `Example fit: 6-7/10 (Caution)` for oil B. The demo checks the bundled data and calculator without changing your agent.

To reproduce B’s score, run this in a POSIX shell. Remove `"Parfum"` and its preceding comma to score A instead.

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

The result includes `"band":[6,7]`, `"verdict":"Caution"` and `"drivers":["listed_fragrance"]`. For another product, reassess [all six inputs](references/integration.md#product-fit-calculator). Don’t reuse the example judgments by default.

To see a full report, run this example in a POSIX shell from the same folder.

```sh
python3 -I -B scripts/skincare.py <<'JSON'
{"ingredients":["Aqua","Glycerin","Parfum"]}
JSON
```

The [JSON report](references/integration.md#read-a-report) shows two matches (`Aqua` and `Glycerin`) and one ambiguous name (`Parfum`). The label declares fragrance without identifying its components.

To check your own label, replace the names in the JSON. Put each ingredient in its own pair of quotes. Keep commas within a name, as in `1,2-Hexanediol`. Pass the JSON through standard input, never as part of a shell command.

## Setup rules for agents

1. Install only on request. Use the exact source the user shared. Inspect [the installer](scripts/install.py) and [the checker](scripts/skincare.py). Check `python3 --version` for Python 3.10 or later. Don’t install dependencies, ask for keys or use administrator access.
2. Identify one local agent and the intended profile or workspace. Ask if the destination is unclear. State the path before writing. If the agent isn’t listed below, use the [local checker](#try-it-without-installing) instead of guessing a destination.
3. Run the matching command below, then [verify](#verify-update-or-remove) from the same source folder. Both commands must exit successfully and print `Matched 2 of 3 names.` and `Example fit: 6-7/10 (Caution)`. Stop on conflicts or a failed check.
4. Report the version, path and verification result. Check whether the host lists `skincare-agent` in a fresh session if possible. Report discovery separately from the local test. Don’t enable MCP or change settings.
5. Update or remove only on explicit request. Use the same host and destination. Verify after updating. After removal, check that the managed folder is gone. Leave the source folder and other skills alone.

## Install by hand

Choose **one** command below. Run it from the extracted folder, outside your skills directory. Review the [installer](scripts/install.py) before running it as your normal user.

| Agent | Command | Skill directory |
| :--- | :--- | :--- |
| Codex | `python3 -I -B scripts/install.py codex` | `~/.agents/skills/skincare-agent` |
| Claude Code | `python3 -I -B scripts/install.py claude` | `~/.claude/skills/skincare-agent` |
| Hermes | `python3 -I -B scripts/install.py hermes` | `$HERMES_HOME/skills/skincare-agent` or `~/.hermes/skills/skincare-agent` by default |
| OpenClaw | `python3 -I -B scripts/install.py openclaw --workspace "$HOME/.openclaw/workspace"` | `skills/skincare-agent` inside the specified workspace |

Use your actual OpenClaw workspace if it differs. For Hermes, check that the shell targets the intended profile. Other agents can also read the Codex skills directory. If you need isolation, [run the checker in place](#try-it-without-installing).

The installer checks the copy, prints its path and exits successfully only if the demo passes. Start a new session and ask the agent to use `skincare-agent` for the comparison above. The demo checks the local files, not whether your agent has loaded them.

## Verify, update or remove

Keep the extracted source folder for verification and removal. The examples use `codex` for Codex. Substitute `claude` for Claude Code, `hermes` for Hermes or `openclaw` for OpenClaw. For OpenClaw, include the same workspace option after the action.

To update, extract the new release into a separate folder outside your skills directory and review it. From that new folder, run `update` and then `verify` for the same host and destination.

| Action | Command |
| :--- | :--- |
| Verify the installed copy against this release | `python3 -I -B scripts/install.py codex verify` |
| Update from a newly downloaded, reviewed release | `python3 -I -B scripts/install.py codex update` |
| Remove only the managed skill | `python3 -I -B scripts/install.py codex uninstall` |

The installer stops if it finds an unmanaged folder, links, extra files or local edits. Back up your work before resolving a conflict. Don’t bypass a failed database check. Start a fresh session after a change.

## What the results mean

INCI is the standard naming system for cosmetic ingredients. For example, “Aqua” on a label means water.

The [database](assets/ingredients.json) covers 320 entries. Of these, 133 have a reference to check and 187 are unscreened. A match identifies a name. Unknown names and ambiguous labels stay separate. **No result proves a product is safe or compliant.**

The [local MCP server](references/integration.md#mcp-over-stdio) runs over standard input and output. Installing the skill doesn’t register it. Once you verify the connection, use `get_ingredient_info` for one name or `analyze_ingredients` for one formula. For a product review, follow the formula check with `calculate_product_fit`. Repeat separately for each product.

- [Skill behavior and privacy rules](SKILL.md)
- [Data sources, limits and reuse terms](DATA.md)
- [Security and reporting](SECURITY.md)
- [Software license](LICENSE) (original code and documentation only)
