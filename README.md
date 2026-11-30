# Kyle Chalmers Skills

Reusable AI agent skills by [Kyle Chalmers](https://kclabs.ai), with public tutorials on [Kyle Chalmers Data Plus AI](https://www.youtube.com/@kylechalmersdataai).

Pick the task you want help with. Each skill is a folder containing `SKILL.md` and any scripts or references it needs.

## Choose a skill

| Category | Skill | What it helps you do |
|---|---|---|
| Session management | [Next Session Prompt](skills/next-session-prompt/) | Capture unfinished work in a prompt for the next session. |
| Coding workflows | [AI Friend Review](skills/ai-friend-review/) | Ask other locally available AI coding agents to review work. |
| Coding workflows | [Git Ship](skills/git-ship/) | Commit and open a pull request, with merging only when requested. |
| Coding workflows | [Encourage](skills/encourage/) | Reset a stalled agent around a concrete next experiment. |
| Coding workflows | [Message Codex](skills/message-codex/) | From Claude Code, message a running Codex session on the same machine and read its reply. Pairs with Message Claude. |
| Coding workflows | [Message Claude](skills/message-claude/) | From Codex, message a running Claude Code session on the same machine and read its reply. Pairs with Message Codex. |
| Workflow design | [Skill Chain](skills/skill-chain/) | Design a repeatable workflow and scaffold the skills for its steps. |
| Meetings | [Meeting to Tickets](skills/meeting-to-tickets/) | Draft scoped tickets from a transcript using an editable template. |
| Data engineering | [Data Pipeline Diagram](skills/data-pipeline-diagram/) | Turn a short JSON spec into an interactive diagram of how a table is built from its sources, in build order. |
| Analytics | [Metric View Dashboard](skills/metric-view-dashboard/) | Build a live Claude Dashboard on a Databricks metric view and prove its numbers. |

The folders stay directly under `skills/` so agents can discover them consistently. Categories are browsing metadata in [the catalog](catalog/skills.json). Each skill keeps one maintained source.

## Install

With the [Skills CLI](https://github.com/vercel-labs/skills), choose the skills and agents interactively:

```bash
npx skills add kyle-chalmers/kyle-chalmers-skills
```

To select one skill:

```bash
npx skills add kyle-chalmers/kyle-chalmers-skills --skill next-session-prompt
```

Or clone this repository and use the included Python 3.10+ installer:

```bash
git clone https://github.com/kyle-chalmers/kyle-chalmers-skills.git
cd kyle-chalmers-skills
python3 scripts/install.py --skill next-session-prompt --agent codex
```

Use `--agent claude` for Claude Code. `--all` selects all nine portable skills. `--dest /path/to/skills` supports other folder-based loaders. The installer copies each complete skill and refuses to overwrite an existing file, folder, or symlink. Back up and remove an older installation deliberately before replacing it.

For Claude Code's plugin loader:

```text
/plugin marketplace add kyle-chalmers/kyle-chalmers-skills
/plugin install kyle-chalmers-skills@kyle-chalmers-skills
```

Start a new agent session after installation. Claude Code exposes plugin skills under the plugin namespace; a copied skill uses its own name. For example, invoke a copied skill with `/next-session-prompt` in Claude Code or `$next-session-prompt` in Codex. Agents without a skill loader can read the selected `SKILL.md` directly.

## Larger suites

These are maintained with their implementation, tests, and release process in their own repositories. The same marketplace lists them, so you can discover and install them from one entry point.

| Category | Suite | Purpose |
|---|---|---|
| Data engineering | [Ticketwright](https://github.com/kyle-chalmers/ticketwright) | Ticket-driven analysis and quality checks. |
| Data engineering | [Jobwright](https://github.com/kyle-chalmers/jobwright) | Govern and safely deploy orchestration jobs. |
| Data engineering | [Healwright](https://github.com/kyle-chalmers/healwright) | Build and audit self-healing data jobs. |
| Analytics | [StreamSnow](https://github.com/kyle-chalmers/streamsnow) | Build and ship governed Streamlit apps in Snowflake. |
| Security | [AI Data Security](https://github.com/kyle-chalmers/ai-data-security) | Audit secrets, AI configuration, and data access. |

For example, install `/plugin install streamsnow@kyle-chalmers-skills` after adding this marketplace. Refer to each suite's README for its runtime and setup requirements. AI Friend Review also needs configured reviewer CLIs; installing its skill does not install those programs. Meeting to Tickets drafts for human review and does not write to a tracker. Message Codex needs a signed-in Codex CLI that has `codex queue`; Message Claude needs Claude Code 2.1.224 or later with cross-session messaging, and the receiving session decides whether to accept peer messages. Both run on macOS or Linux with Python 3.11+. Install Message Codex where Claude Code loads skills and Message Claude where Codex does, for example `--skill message-codex --agent claude` and `--skill message-claude --agent codex`.

AI Friend Review has an [inherited CLI compatibility report](https://github.com/kyle-chalmers/kyle-chalmers-skills/issues/1) to verify. Offline tests exercise fake CLIs and do not establish compatibility with every installed reviewer version.

## Tutorial guides

[Setup guides, diagrams and examples](tutorials/README.md) from the channel live here alongside the installable skills. Start with [Snowflake CLI and MCP](tutorials/integrating_ai_and_snowflake/README.md), [Jira](tutorials/integrating_jira_and_ticket_taking/README.md), or [Databricks](tutorials/integrating_claude_and_databricks/README.md). Ticket-driven analysis continues in [Ticketwright](https://github.com/kyle-chalmers/ticketwright).

## Tutorials and migration

- [Related videos and the links affected by consolidation](docs/videos.md)
- [Inventory of all 36 public repositories inspected](docs/inventory.md)
- [Migration and retirement status](docs/migration.md)
- [Original sources and revisions](catalog/provenance.json)

Existing repository URLs remain useful for historical material. This repository is the maintained home for the nine portable skills above.

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed; see [LICENSE](LICENSE).

