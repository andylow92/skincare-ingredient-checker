# Skincare Agent

Send your agent a skincare label and ask what matters to you. It can compare two formulas, explain an ingredient or check whether a product lists fragrance.

Paste the ingredients as written. If your agent can read images or browse, you can also send a clear photo of the back label or a product link. The checker itself only needs the names. It runs offline with Python 3.10 or later, without an account, API key or extra packages.

## Ask your agent to install it

Give your agent the link to this repository or the extracted release folder. Then send:

> Install Skincare Agent from the source I shared. Follow the setup rules in the README. Verify the installed copy, then tell me where it’s installed and whether you can find the skill. Don’t replace existing work or change my settings.

Start a fresh session after installation. If your agent can’t run local commands, [try the checker yourself](#try-it-without-installing).

## Try a comparison

> I want to avoid listed fragrance. Which face oil fits that preference?
>
> A: Squalane, Tocopherol
>
> B: Squalane, Tocopherol, Parfum

**Choose A for that preference.** B lists fragrance as “Parfum” without naming the components. A doesn’t list fragrance, but that’s not a guarantee it’s fragrance-free.

The December 29, 2026 snapshot matches 2 of 2 names for A and 2 of 3 for B. It recognizes Squalane and Tocopherol but hasn’t screened either. The choice comes from the label, not a score.

## Try it without installing

Download the ZIP and extract it, or use a trusted checkout. In the folder containing this README, run:

```sh
python3 -I -B scripts/skincare.py demo
```

Expect `Skincare Agent 2.1.0 ready. Matched 2 of 3 names.` This checks the bundled data against formula B without changing your agent.

## Setup rules for agents

1. Install only on request. Use the exact source the user shared. Inspect [the installer](scripts/install.py) and [the checker](scripts/skincare.py). Check `python3 --version` for Python 3.10 or later. Don’t install dependencies, ask for keys or use administrator access.
2. Identify one local agent and the intended profile or workspace. Ask if the destination is unclear. State the path before writing. If the agent isn’t listed below, use the [local checker](#try-it-without-installing) instead of guessing a destination.
3. Run the matching command below, then [verify](#verify-update-or-remove) from the same source folder. Both commands must exit successfully and print `Matched 2 of 3 names.` Stop on conflicts or a failed check.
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

Keep the extracted source folder for these commands. Here’s the Codex example. For another host, replace `codex` with its name from the table. For OpenClaw, include the same workspace option after the action.

| Action | Command |
| :--- | :--- |
| Verify the installed copy against this release | `python3 -I -B scripts/install.py codex verify` |
| Update from a newly downloaded, reviewed release | `python3 -I -B scripts/install.py codex update` |
| Remove only the managed skill | `python3 -I -B scripts/install.py codex uninstall` |

The installer stops if it finds an unmanaged folder, links, extra files or local edits. Back up your work before resolving a conflict. Don’t bypass a failed database check. Start a fresh session after a change.

## What the results mean

The [database](assets/ingredients.json) covers 320 entries. Of these, 133 have a reference to check and 187 are unscreened. A match identifies a name. Unknown names and ambiguous labels stay separate. **No result proves a product is safe or compliant.**

Your agent or model provider may retain messages and photos. For a local-only check, use the [command line](references/integration.md#cli) without an agent. The optional [Model Context Protocol server](references/integration.md#mcp-over-stdio) runs over standard input and output. Installation doesn’t register it.

- [Skill behavior and privacy rules](SKILL.md)
- [Data sources, limits and reuse terms](DATA.md)
- [Security and reporting](SECURITY.md)
- [Software license](LICENSE) (original code and documentation only)
