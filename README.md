# mstack

A small collection of agent skills, kept harness- and model-independent: careful document revision, conversation mining, and coordination of agents in [Orca](https://github.com/stablyai/orca).

mstack is one folder of skills in the open [Agent Skills](https://agentskills.io) format. Each skill is a folder with a `SKILL.md` (YAML frontmatter with `name` and `description`, then plain-language instructions) and the scripts it needs. Any agent harness that reads skills can use them, on any model: Claude Code, Codex, Cursor, Gemini CLI, Antigravity, OpenCode, Pi and others.

Two rules keep them portable:

- The body of a skill says what to do, never which tool of one harness to call, and names model tiers (small, mid, top), never models.
- What one harness really needs differently is in a short **Harness notes** section at the end of the skill.

Every skill follows one template: a one-line purpose, when to use it, steps, output, failure handling. `scripts/check.sh` enforces the template and both rules on every `SKILL.md`. The full rules are in [docs/authoring.md](docs/authoring.md), which also defines the terms the skills share: **L1 harness** (the coding agent that runs the model), **L2 harness** (the layer that runs and coordinates L1 agents; here, Orca), sub-agent, worker, lead, and the three tiers.

## Skills

| Skill | What it does |
| --- | --- |
| [clueless](skills/clueless/SKILL.md) | When the user is lost, says the agent's last message or question again so that it stands on its own: what this is about, where things stand, what just happened, what is needed from them, in plain words. |
| [orca-close-worker](skills/orca-close-worker/SKILL.md) | A lead closes one of its workers safely: the user's word, the recap, nothing open, nothing running, then close. |
| [orca-mine-conversation](skills/orca-mine-conversation/SKILL.md) | Answers a question about one or several whole agent conversations. Given an Orca tab id, terminal handle or session id, or an L1 session id, it asks Orca which harness runs the conversation and where, explores for the transcript and confirms it on the session id or a known message; then reader agents over chunks of the transcript, and one grader that replies with the answer only. A transcript path works directly. |
| [curate-doc](skills/curate-doc/SKILL.md) | Writes or tidies a document so it states the subject as it stands (context, solution, gotchas) and leaves out how the conversation got there, then shows old and new to the user before the new one replaces the old. |
| [orca-reorder-tabs](skills/orca-reorder-tabs/SKILL.md) | Lists or reorders the tabs of an Orca workspace. |
| [orca-replace-agent](skills/orca-replace-agent/SKILL.md) | Replaces a running Orca agent with a new one on another harness or model, which takes over its work from a graded handover. |
| [orca-report](skills/orca-report/SKILL.md) | Sends a short status to the parent agent in Orca, then carries on working. |
| [orca-request-close](skills/orca-request-close/SKILL.md) | A worker sends its parent a recap and asks to be closed, after checking that nothing is left open. |
| [orca-revise-doc-heavy](skills/orca-revise-doc-heavy/SKILL.md) | Rewrites, enriches or merges a long or important document with a writer and a separate judge, so that nothing is lost or changed unnoticed. |
| [revise-doc-lite](skills/revise-doc-lite/SKILL.md) | Makes one precise edit to an important document: new version beside the old one, three independent reviewers on the diff, replace only if all three agree. |
| [orca-watch-workers](skills/orca-watch-workers/SKILL.md) | One inspection tick of an orchestrator: binds every change in the repo to an agent session and reports what needs acting on. |

The `orca-` skills are about [Orca](https://github.com/stablyai/orca) and cannot do their job without its `orca` command. They do not assume which agent runs them. They also refer to Orca's own skills (`orca-cli`, `orchestration`), which Orca installs itself. A skill has the prefix only then: `curate-doc` and `revise-doc-lite` work without Orca and name it only in their Harness notes, for what it adds when the session runs in it (workers for the separate agents, a side-by-side diff tab); `clueless` uses nothing of it. `orca-mine-conversation` has the prefix by the owner's choice: it finds a conversation through Orca first, and only a transcript given by its path needs no Orca. The reasons for each name are in [docs/naming.md](docs/naming.md).

Some skills use a file of another. Install them together:

| Skill | Needs |
| --- | --- |
| `orca-replace-agent` | `orca-mine-conversation` (its `condense.py` and `resolve.py`) |
| `curate-doc`, `revise-doc-lite` | Nothing. In Orca, `orca-revise-doc-heavy` adds the side-by-side review (its `review_in_orca.py` and `review-in-orca.md`) |
| `orca-close-worker` | `orca-request-close` (it sends the worker that skill's path) |

The three document skills end the same way: before a new version replaces a document, the user sees the old and the new, and keeps the new one or has the old one put back. In Orca that is a side-by-side diff tab; elsewhere, for the two skills that work without Orca, a `diff -u` in the conversation. A document outside Orca's workspaces is shown from a scratch git folder, which Orca must know as a project: the skill asks before it adds it.

## Requirements

| What | Needed for |
| --- | --- |
| An agent harness that reads skills in the Agent Skills format | Everything. A harness without skills support can still be told to read a `SKILL.md` (see [AGENTS.md](AGENTS.md)). |
| A POSIX shell | `install.sh` and the shell wrappers. On Windows: Git Bash or WSL. |
| `git` | Cloning the repo; `orca-watch-workers`, and the side-by-side review of `orca-revise-doc-heavy`. |
| Python 3, standard library only (`python3`, or `python` when that is Python 3) | The scripts of `orca-mine-conversation`, `orca-replace-agent`, `orca-reorder-tabs`, `orca-revise-doc-heavy` and `orca-watch-workers`, and `scripts/check.sh`. |
| [Orca](https://github.com/stablyai/orca) and its `orca` command | The `orca-` skills. Two scripts use internal interfaces of Orca and were written for Orca 1.4.x (`orca_tabs.py`, `resolve.py`): on another version the first refuses and the second goes on without that part, and each says so. |
| The GitHub command-line tool `gh`, signed in | Optional: the list of open pull requests in `orca-watch-workers`. |

`clueless`, `curate-doc` and `revise-doc-lite` need nothing but the harness.

## Install

```sh
git clone https://github.com/mwamedacen/mstack.git
cd mstack
./install.sh --dry-run    # shows what it would do
./install.sh              # links the skills into every harness it finds
```

`install.sh` links each skill into the skills folder of every harness found on the machine, and prints which harnesses it set up. It is safe to run again.

| Option | Effect |
| --- | --- |
| `--dry-run` | Prints what would be done and changes nothing. |
| `--harness a,b` | Only these harnesses. A harness named here is set up even when it was not detected. |
| `--skill a,b` | Only these skills. |
| `--copy` | Copies the skills instead of linking them, for a harness or sandbox that does not follow symlinks. Run it again to refresh the copies. |
| `--uninstall` | Removes the links and copies this installer made, under the current names, under the names skills had before and under the names of skills that left mstack, and nothing else. |
| `--force` | Replaces a skill folder that mstack did not install. The existing one is moved to `~/.mstack/backup/<time>/`, never deleted. The same goes for such a folder under a skill's earlier name. |
| `--list` | Shows the harnesses, their folders and the skills. |

Without `--force`, a folder that mstack did not install is never touched: the installer skips it and says so (in an interactive terminal it asks first).

### Renamed and removed skills

Some skills had another name in earlier versions of mstack, and one was removed; [docs/naming.md](docs/naming.md) lists them. On a machine that was installed before, run `./install.sh` again: it links the current names and removes what it had installed under the old ones (its own links and copies, and links left dangling), in every harness folder. A folder under an old name that mstack did not install stays, unless `--force` moves it to the backup; under the name of a removed skill it always stays. Sessions that were already running keep the old name in their skill list until they start again.

### Per harness

| Harness | `--harness` name | Skills folder |
| --- | --- | --- |
| Claude Code | `claude` | `~/.claude/skills` |
| Codex and other harnesses that read the shared folder | `agents` | `~/.agents/skills` |
| Codex, its own folder | `codex` | `$CODEX_HOME/skills` (default `~/.codex/skills`) |
| Cursor | `cursor` | `~/.cursor/skills` |
| Gemini CLI | `gemini` | `~/.gemini/skills` |
| Antigravity | `antigravity` | `~/.gemini/antigravity/skills` |
| OpenCode | `opencode` | `~/.config/opencode/skills` |
| Pi | `pi` | `~/.pi/agent/skills` |
| Factory | `factory` | `~/.factory/skills` |
| Kiro | `kiro` | `~/.kiro/skills` |

With no `--harness`, every harness whose folder exists is set up. Codex's own folder is skipped when `~/.agents` exists, because Codex reads the shared folder and would list each skill twice.

A harness that is not in the table: link or copy the folders of `skills/` into the place it reads skills from. A harness with no skills support at all can still be told to read `skills/<name>/SKILL.md` and follow it; [AGENTS.md](AGENTS.md) lists them.

### As a plugin

The repo also carries plugin manifests, for harnesses that install from a Git repository:

- Claude Code: `/plugin marketplace add mwamedacen/mstack`, then `/plugin install mstack@mstack`. Plugin skills are namespaced: `orca-report` becomes `mstack:orca-report`.
- Cursor: `.cursor-plugin/plugin.json` declares `skills/`.
- `plugin.json` at the root follows the open plugin schema.

Prefer `install.sh` when skills refer to each other by plain name, which the Orca skills do.

### Companion skills

mstack has no skill for Obsidian. Use Obsidian's own: [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (`obsidian-cli`, `obsidian-markdown`, `obsidian-bases`, `json-canvas`, `obsidian-headless`, `defuddle`, `knap`). Its `obsidian-cli` skill opens, reads and searches notes through the `obsidian` command. It is a vendor skill set: it is not copied here, and `install.sh` neither installs nor removes it. Install it the way its README says for your harness. For the folders mstack links into:

```sh
npx skills add https://github.com/obsidianmd/obsidian-skills -g -a claude-code -a codex
```

That puts the skills in `~/.agents/skills` and links them into `~/.claude/skills`. `npx skills update -g` refreshes them. In Claude Code the same repo is also a plugin (`claude plugin marketplace add obsidianmd/obsidian-skills`, then `claude plugin install obsidian@obsidian-skills`): pick one of the two, or each skill is listed twice.

## Switching a machine to mstack

On a machine that already has skills under these names as plain folders, the installer leaves them alone by default. To make mstack the source:

1. Clone the repo where it will stay, and run `./install.sh --dry-run`. Lines marked `skip` are the folders already there.
2. Compare any of those with the repo if you changed them since: `diff -r ~/.agents/skills/<name> skills/<name>`. Copy over what you want to keep, and commit it.
3. Run `./install.sh --force`. Each existing folder moves to `~/.mstack/backup/<time>/<harness>/<name>` and a link to the repo takes its place.
4. Start a new agent session and check that the skills are listed.

To go back: `./install.sh --uninstall`, then move the folders back from `~/.mstack/backup/`.

From then on, edit skills in the repo, run `scripts/check.sh`, commit and push. Linked harnesses see the change at once.

## Contributing

Issues and pull requests are welcome: a fix to a skill or a script, a Harness notes line for a harness you use, a row in the installer's table. A change keeps the rules of [docs/authoring.md](docs/authoring.md), and `sh scripts/check.sh` passes before it is committed. The check also refuses anything personal or machine-specific: an email address, a home path, an id taken from a real run. Examples use placeholders such as `<session-id>`. To report a security problem, see [SECURITY.md](SECURITY.md).

### Add a skill

1. Create `skills/<name>/SKILL.md`. The folder name is the skill's name: lowercase letters, digits and hyphens, with the `orca-` prefix only if the skill cannot do its job without Orca.
2. Write the frontmatter (`name`, `description`), then the instructions. The description says when to use the skill; it is the only part every session loads.
3. Follow [docs/authoring.md](docs/authoring.md): the template's sections in order, the glossary's terms, a neutral body, tiers for models, paths relative to the skill folder, a closing **Harness notes** section only if a harness needs something different.
4. Put scripts beside `SKILL.md`. POSIX shell or Python 3 standard library (a shell wrapper takes `python3`, or `python` when that is Python 3); a script finds its own folder and takes machine-specific values from arguments, environment variables or a local file that is not versioned.
5. Run `sh scripts/check.sh`, and `sh scripts/test-install.sh` if you touched the installer.
6. Add the skill to the table above and to `AGENTS.md`, then run `./install.sh` to link it.

## Not in mstack

mstack ships skills only: no agent definitions, hooks or automations. Skills that a vendor publishes are not copied here: Orca's own (`orca-cli`, `orca-computer-use`, `orchestration`), which Orca installs itself, and Obsidian's (see « Companion skills »).

## More

- [docs/authoring.md](docs/authoring.md): the glossary, the skill template and the portability rules.
- [docs/inspiration.md](docs/inspiration.md): what mstack took from five other skill collections, and what it did not.
- [docs/comparison.md](docs/comparison.md): how these skills compare with theirs, what was improved, and what could be next.
- [docs/naming.md](docs/naming.md): the name each skill should have, and why.
- [docs/decisions.md](docs/decisions.md): the choices made while building mstack.

## Licence

[MIT](LICENSE).
