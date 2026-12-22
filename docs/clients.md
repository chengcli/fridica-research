# Claude, Codex and MCP

Install the package with the `mcp` extra. Use a private project file controlled by the owner. In a shell with the intended virtual environment active, select the client you use.

```sh
project="$HOME/research/paper/research.private.toml"
fridica-research sprint -p "$project" install --client claude
fridica-research sprint -p "$project" install --client codex
```

The first command installs in `~/.claude/skills`. The second uses `$CODEX_HOME/skills` or `~/.codex/skills`. Use `--directory PATH` to stage the files for inspection. Reinstalling identical files is safe. A conflicting skill stops installation. Compare changes before using `--backup`, which moves the old directory to `skills-backups/NAME.bak` beside the skills directory and refuses to overwrite a previous backup. Restart the client session to pick up new skills. Keep each working project private.

### Register one read-only server

The installer prints the four locations and a `mcpServers` entry. It leaves the client's MCP settings untouched. Register the printed command in the appropriate client or run the corresponding line below. Use a distinct server name for each project.

```sh
exe="$(command -v fridica-research)"
claude mcp add research-paper -- "$exe" sprint -p "$project" mcp
codex mcp add research-paper -- "$exe" sprint -p "$project" mcp
```

| Server option | Tools | Effects |
|---|---|---|
| Default | `sprint_status`, `preview_wake` | Local status and live read-only observations. A preview creates no project journal or external actions. |
| `--allow-capture` | `capture_question` | Save a lead locally. The next live wake can publish the question and proposed test. The source locator stays private. |
| `--allow-dispatch` | `dispatch_wake`, `assign_work`, `review_work` | Owner-authorized live instructions, subject to the same checks as the CLI. Use only in a trusted owner client. |

The flags are independent. `dispatch_wake` follows the same [discussion rules](sprint.md#3-confirm-agreement-and-jira-tracking) as the CLI. It can request Jira tracking for an undisputed proposal after the discussion window. `preview_wake` only shows what would happen. Assignments and reviews are owner actions even when the caller is an AI client. The server takes its project at launch. Tools cannot choose another project, register a new team, supply an approval, change a timer or apply a lifecycle operation. The account running the server has access to its private evidence. Give other team members only the excerpts and permissions they need through Fridica.

The supervisor reads Jira with `fridica jira-mcp --read-only`. For literature searches and manuscript work, use the Fridica worker's existing scoped tools such as `alphaxiv-mcp`, `scix-mcp` and `overleaf-mcp` where configured. Preserve tool permissions, project bindings and the single editor rule. A paper or message can supply evidence but cannot authorize a change.

### Try the role skills

- **fridica-research** — “Preview my next sprint wake, list unanswered questions and explain which checks block dispatch.”
- **fridica-owner** — “Compare the writer's revision against the strongest objection and propose a scoped experiment with a negative control.”
- **fridica-writer** — “Read three representative papers from our venue and propose a structure for this revision. Identify missing evidence before editing.”
- **fridica-adversary** — “Try to defeat the novelty claim using earlier terminology, identify the closest result and give an experiment that would settle the difference.”

To remove the integration, unregister this project's server using the client, disable its timer if installed, and preserve project records and any customized skills before removing the installed copies.
