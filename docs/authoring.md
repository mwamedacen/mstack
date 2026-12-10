# Authoring rules

A skill in mstack must work the same from any agent harness and on any model. These rules make that true. `scripts/check.sh` enforces the ones a script can check.

## Glossary

These terms are defined here once. A skill uses them and never defines them again.

| Term | Meaning |
| --- | --- |
| **L1 harness** | The coding-agent harness that runs the model: Claude Code, Codex, Cursor, Gemini CLI, Antigravity, OpenCode, Pi and so on. « Your L1 harness » is the one running the agent that reads the skill. |
| **L2 harness** | The layer that runs and coordinates L1 agents: Orca, T3 Code and so on. In mstack the L2 harness is Orca, and a skill that needs it says « Orca » and gives the `orca` command. |
| **user** | The person the agent works for. |
| **session** | One conversation of one agent in its L1 harness. A **tab** is what Orca shows it in. |
| **sub-agent** | An agent that your L1 harness starts inside your own session, to do one bounded piece of work and return its result to you. It has no session of its own in Orca. |
| **worker** | An agent with a session of its own in Orca, started to do part of your work. |
| **lead**, **parent** | A lead is an agent that has workers. A worker's parent is the agent it reports to: its lead, whatever that agent is called elsewhere (orchestrator, coordinator). |
| **small tier**, **mid tier**, **top tier** | A model by capability, never by name: a small fast model, a mid model, the strongest model available. |

## Format

- A skill is a folder `skills/<name>/` with a `SKILL.md`.
- `SKILL.md` starts with YAML frontmatter holding `name` and `description`. `name` equals the folder name: lowercase letters, digits and single hyphens, at most 64 characters. `description` is at most 1024 characters and says when to use the skill.
- The rest is plain-language instructions.
- Scripts and reference files sit beside `SKILL.md`. Links between them are relative.

## Template

Every `SKILL.md` has these parts, in this order. `scripts/check.sh` checks the sections and their order.

```markdown
---
name: <the folder's name>
description: <when to use the skill>
---

# <Title: what the skill does>

<One line: what the skill does and what comes out of it.>

Usage: `<name> <arguments>`

## When to use

## Inputs

## Steps

## Output

## Failure handling

## Reference

## Harness notes
```

| Part | Holds | Required |
| --- | --- | --- |
| Purpose | One line under the title: a single paragraph, no list. | Yes |
| `Usage:` | The arguments, when the skill takes any. | No |
| `## When to use` | The cases that call for the skill, then what it is not for, with the sibling skill to use instead. | Yes |
| `## Inputs` | What the skill needs before it starts: commands, scripts, sibling skills, parameters with their defaults, the model tier of each role. | No |
| `## Steps` | What to do, in order. Numbered steps, or one `###` heading per step when a step is long. A rule that holds through every step is stated once, at the top of this section. | Yes |
| `## Output` | What the skill leaves behind and the shape of what it reports: to the user, to a parent, in files. | Yes |
| `## Failure handling` | What to do when a step cannot be done: a command fails, a tool is missing, a helper does not answer, the user says no. One line per case. | Yes |
| `## Reference` | Tables and definitions that a step points to: roles, file formats, binding rules, gotchas. | No |
| `## Harness notes` | What one harness needs differently (see below). Always last. | No |

No other `##` section. A skill that needs more room puts it in a file beside `SKILL.md` and links to it.

## Common wording

The same word for the same thing, in every skill.

| For | Write | Not |
| --- | --- | --- |
| The coding agent's own program | « your L1 harness » | « level 1 harness », « the level 1 coding-agent harness », « this harness » |
| Orca | « Orca », with the `orca` command where one is run | « the L2 harness » or « level 2 » alone |
| The person | « the user » | « the operator », « the owner », « the person », a role name of one team |
| An agent started inside your session | « sub-agent » | « helper », « native agent », « in-session agent » |
| An agent with its own Orca session, doing part of your work | « worker » | « sub-agent » for it, « child » |
| The agent a worker reports to | « parent » from the worker's side, « lead » for an agent that has workers | « orchestrator » or « coordinator » as if every lead were one |
| A model choice | « small tier », « mid tier », « top tier » | a model name; « lightweight », « strong » alone |
| A script of the skill | « `script.py` is in this skill's folder: give its full path when you run it. » | a path under a harness's folder; « beside this file » |
| A script of another skill | « `script.py` is in the folder of the `<skill>` skill, beside this skill's folder. » | a relative path with no skill name |
| Scratch files | « `/tmp/<skill name>/` », and once per skill: « where there is no `/tmp`, or it cannot be written, the same folder under the OS temp folder » | another temporary folder per skill; `/tmp` as if every system had one |
| Python | « Python 3 (`python3`; where that command does not exist, `python`, when it is Python 3) » under Inputs; `python3 script.py` in the commands | `python3` as if it were the command on every system |

A skill that names a tier also carries the rule for resolving it, in one sentence under Inputs: resolve the tier to a model your L1 harness offers when the skill runs, let an explicit choice of the user come first, never replace a tier silently, and never claim an independent review that did not run.

## The body is neutral

The body is everything except the closing Harness notes section. The description counts as body.

| Do not write | Write |
| --- | --- |
| The name of a harness tool (a shell tool, a file-reading tool, a sub-agent tool, a workflow tool, a question tool) | What to do: « run this command », « read the file », « ask the user » |
| « Start a sub-agent with the X tool » | « Start a sub-agent if your harness can; otherwise do it yourself in sequence », or the fallback the skill really needs |
| A model name or family | A tier: **small** (a small fast model), **mid** (a mid model), **top** (the strongest model available) |
| A harness name as the one that runs the skill | « your harness », « the level 1 harness » |
| A path under a harness's folder in the home directory, or any absolute home path | A path relative to the skill folder: « `script.py`, in this skill's folder » |
| How one harness invokes a skill (a slash, a dollar sign) | « invokes `<name>` by name » |

Tiers are selection hints. The agent resolves each tier to a model the harness offers when it runs, honours an explicit user choice, and never claims a separate reviewer ran when none did.

## Harness notes

When one harness really needs something different, add a section `## Harness notes` as the last section of `SKILL.md`, with one line per harness:

```markdown
## Harness notes

- **Claude Code:** the session id is in `$CLAUDE_CODE_SESSION_ID`.
- **Codex:** the session id is in `$CODEX_THREAD_ID`.
- **Other harnesses:** use whatever identifier lets the session be resumed.
```

Harness names, tool names, model names and home paths are allowed there and nowhere else. The body points to it (« see Harness notes ») and stays readable without it. Do not branch through the body by harness.

Leave the section out when there is nothing to say.

## A feature only one harness has

Keep the path that uses it, and describe a fallback for the others. Example: two skills ship their agent graph as `workflow.js`, which one harness can run directly. The body describes the graph in plain words, says « when your harness has a workflow runner that can execute it », and then tells how to run the same graph with sub-agents or separate agent sessions. Harness notes names the runner.

Never weaken what a skill does to make it portable. When a behaviour cannot be made portable, keep it, mark it in Harness notes, and list it in the README.

## Orca skills

A skill takes the `orca-` prefix when it cannot do its job without the `orca` command, and only then. It names Orca in its text and gives the `orca` commands it runs: « Orca », never « the L2 harness » alone. It must not assume which agent runs it, or which agent it talks to: a worker, a parent or a replacement may run in another L1 harness.

A skill whose tie to Orca is optional, a fallback or a convenience has no prefix, and its body does not name Orca or the `orca` command: it says what it needs in plain words (« a separate agent session », « a side-by-side view when there is one ») and points to Harness notes. What Orca adds goes there, in one line that starts with « **Orca (the L2 harness)** » and says first that the skill works without it. The names of sibling skills (`orca-report`) can appear anywhere. The check enforces both halves: an `orca-` skill must name Orca, and a skill without the prefix must not, outside Harness notes.

The test for the prefix: take Orca away. If the skill still delivers what its first line promises, by another route that the skill itself describes, it has no prefix.

## Scripts

- POSIX shell (`#!/bin/sh`) or Python 3 with the standard library only. A shell wrapper around a Python script does not assume `python3`: it takes `python3`, else `python` when that is Python 3, and says so when neither is there. A Python script that prints a command to run itself prints its own interpreter (`sys.executable`).
- A temporary path is not written as `/tmp` in code: a script keeps `/tmp` where there is one that can be written, so that nothing changes on a POSIX system, and takes the OS temp folder elsewhere (`tempfile.gettempdir()` in Python). A throwaway folder of a test goes through `mktemp`.
- A check that only means something on POSIX (owner, mode bits) is skipped elsewhere, not failed.
- A script finds its own folder (`dirname "$0"`, `os.path.dirname(os.path.realpath(__file__))`). It never holds an absolute home path.
- A value that differs per machine comes from an argument, an environment variable, or a local file listed in `.gitignore`.
- A script may know where a given harness keeps its files, as one entry in a table that other harnesses can extend, with an environment variable for the rest.
- A script says what it needs and fails with a clear message when it is missing. When what is missing is only part of what it reports, it reports the rest and marks the missing part UNKNOWN. A script built on an internal interface of another program checks that program's version and the interface before it acts, and refuses on a version it does not know.

## Before committing

```sh
sh scripts/check.sh           # every SKILL.md, the scripts, the manifests, secrets and paths
sh scripts/test-install.sh    # the installer, in a temporary home folder
```

The check fails on: missing frontmatter, a name that differs from the folder, a missing purpose line, a missing, unknown or misplaced `##` section, a definition of the glossary's terms inside a skill, « L2 » on a line that does not name Orca, an `orca-` skill that never names Orca, a skill without the prefix that names Orca outside Harness notes, a tool, model or harness name or a home path in the body, a Harness notes section that is not last, a broken local link, a script that does not parse or uses a non-POSIX shell, a hard-coded home path in a script, and, anywhere in the repo, anything that looks like a token or another secret, an email address, a phone number, an IP address, a machine-specific path, a session or task id taken from a real run, or an authoring signature.

The check also refuses the words listed in `.privacy-denylist` at the root of the repo, one per line. That file is not versioned: it holds what must stay out of a public repo and cannot be named in it (a full name, an employer, a private project, a vault). A finding names the line of the list, never the word. Examples in skills and docs use made-up values and placeholders such as `<home>`, `<skill-folder>` and `<session-id>`.
