# Inspiration: five skill collections

mstack borrows its shape from two public skill collections, gstack and pstack, and was checked against three more: tstack, mattpocock/skills and vercel-labs/agent-skills. All were read in December 2026.

- [gstack](https://github.com/garrytan/gstack): about seventy skills for planning, review, QA and shipping, with a large toolchain around them.
- [pstack](https://github.com/cursor/plugins/tree/main/pstack): about sixty skills and principles for rigorous engineering work, shipped as a plugin.

## gstack and pstack: how each one works

| | gstack | pstack |
| --- | --- | --- |
| Layout | One folder per skill at the repo root. `SKILL.md` is generated from `SKILL.md.tmpl`; shared preambles and sections are loaded at run time by helper programs. | `skills/<name>/SKILL.md`, written by hand, with `agents/`, `docs/` and `automations/` beside it. |
| Portability | A `hosts/` folder holds one definition per harness. A build step generates a tree per harness, and `model-overlays/` adds text per model. Skill bodies call harness tools and absolute paths under one harness's folder. | Skills are written in one harness's vocabulary (its tool names and model slugs). A single adapter document, `docs/harness/claude-code.md`, maps every name to a second harness; a script generates that harness's copy. Models are set per role by a setup skill that writes a rules file. |
| Install | `./setup`, a Bash script of several thousand lines: `--host <name>` or `--host auto`, links or generated copies per harness, name-prefix options, packs of skills, a registry of installs, and `setup.ps1` that only starts the same script in Git Bash. | Plugin manifests: `plugin.json` (open plugin schema), `.cursor-plugin/plugin.json`, and an entry in a marketplace file. Installed with one plugin command. |
| Documentation | `README`, `AGENTS.md` with a skill index, `docs/skills.md`, architecture and contribution guides. | `README` with a skill list, a ten-chapter guide, and a help skill. |
| Checks | A large test suite: generated-file drift, context budgets per skill, parity across harnesses, paid evals. | A generator that must be re-run after a change. |

## Taken from gstack

| What | Why |
| --- | --- |
| One install script that detects harnesses, takes a harness name, and never changes another harness's install | The owner uses several harnesses on one machine. |
| The table of per-harness skills folders | It is the practical knowledge an installer needs. mstack's table lists the same kind of folders. |
| Refusing to overwrite a folder the installer does not own, since skills folders are shared | gstack learnt this from collisions in shared folders; mstack moves a foreign folder to a backup only with `--force`. |
| `AGENTS.md` at the root with a skill index | A harness with no skills support can still find and read a skill. |
| A check that runs before every commit | gstack's drift and budget tests keep its skills honest; mstack's check keeps its skills portable. |
| A Claude Code marketplace manifest in `.claude-plugin/` | It makes the repo installable as a plugin at no cost. |

## Taken from pstack

| What | Why |
| --- | --- |
| `skills/<name>/SKILL.md`, written by hand, no build step | Eleven skills do not need a generator. What is in the repo is what the agent reads. |
| `plugin.json` at the root and `.cursor-plugin/plugin.json` with `"skills": "./skills/"` | Two small files make the repo a plugin for the harnesses that read them. |
| Model choice by role, resolved at run time, never fixed in the skill | mstack goes one step further: skills name a tier (small, mid, top) and the agent resolves it. |
| The idea of an adapter per harness | In mstack the adapter is the short Harness notes section at the end of each skill, so it travels with the skill. |
| A README whose core is one table of skills, one line each | The reader finds the skill, then opens it. |

## Not taken

| What | From | Why not |
| --- | --- | --- |
| Templates and generated `SKILL.md` files | gstack | A build step means the file in the repo is not the file the agent reads, and every edit needs the toolchain. A neutral body plus Harness notes gives one file for every harness. |
| Shared preambles loaded by helper programs at run time | gstack | They tie every skill to an install path and a binary. An mstack skill must be readable on its own. |
| A different generated tree per harness | gstack, pstack | The same folder is linked everywhere. Nothing can drift between harnesses. |
| Writing skills in one harness's vocabulary and translating | pstack | The translation table must be read each session and can miss a name. Neutral wording needs no table. |
| Model overlays and fixed model slugs | gstack, pstack | Model names age within months. Tiers do not. |
| Name prefixes, packs, loadouts, team mode, an install registry, an upgrade skill | gstack | They solve problems of a seventy-skill product with many users. `git pull` updates mstack, since installs are links. |
| `install.ps1` | gstack (`setup.ps1`) | gstack's file only starts the Bash script in Git Bash. Most mstack skills drive Orca from a POSIX shell, and Windows links need extra rights. `install.sh` runs as it is in Git Bash or WSL. |
| Telemetry, analytics, a browser binary, hooks installed at setup | gstack | Out of scope: mstack installs files and nothing else. |
| Sub-agent definitions and automations shipped with the plugin | pstack | mstack ships skills only. `orca-watch-workers` describes, in its own `files.md`, the files that orchestrator and worker definitions keep. |
| Paid evals and context-budget ratchets | gstack | Worth having later; see the improvements in [comparison.md](comparison.md). |

## Three more collections

- [tstack](https://github.com/t3dotgg/tstack): ten skills that take a change to a merged pull request, written for two harnesses and for T3 Code above them.
- [mattpocock/skills](https://github.com/mattpocock/skills): about forty small skills for engineering and productivity, in buckets.
- [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills): ten skills for React and for one hosting platform, some with large rule sets and scripts.

| | tstack | mattpocock/skills | vercel-labs/agent-skills |
| --- | --- | --- | --- |
| Layout | `skills/<name>/SKILL.md`, written by hand. A few skills carry `agents/` or `scripts/`. | `skills/<bucket>/<name>/SKILL.md`, with five buckets: `engineering`, `productivity`, `misc`, `in-progress`, `deprecated`. Each bucket has a README, and `docs/<bucket>/<name>.md` explains each promoted skill to a person. | `skills/<name>/SKILL.md` with `scripts/`, `references/`, `rules/` and `lib/` beside it. A rule set is compiled into one `AGENTS.md` per skill by a build package. Each skill is also shipped as a zip file. |
| Portability | Bodies are plain prose. Where an L2 harness helps, the body names both ways in one sentence: the T3 Code tool, then « elsewhere, use the harness's subagent tools ». One skill names a model in its own name. A missing provider is reported, never replaced. | Bodies are plain prose and « work with any model ». A few name one harness's skill tool, and the harness-specific skills carry the harness in their name. User-invoked skills set a frontmatter flag that stops the model from firing them. | Written for one product. Some bodies name a harness tool or a fixed sandbox path. Frontmatter carries `metadata` with an author and a version. |
| Install | Copy the folders: `cp -R tstack/skills/* <skills folder>`, one line per harness. The README lists which skill needs which other. | A plugin per harness (four marketplaces), or the `skills` command-line tool, which copies editable files. A setup skill is run once per repo. A link script exists for the maintainer only and says so. | The `skills` command-line tool (`npx skills add <owner>/<repo>`), with a `skills.sh.json` file that groups the skills for its listing. |
| Documentation | One README: a table with the skill, the phrase that triggers it and what it does; then dependencies between skills, requirements, and « make them yours ». | A long README built around the failure each skill fixes; a README per bucket; a page per skill. | A README with « Use when » and « Categories covered » per skill; an `AGENTS.md` with a skill template and naming rules. |
| Checks | None. | A frontmatter check and a script that lists the skills. | Tests for one skill's scripts, and the rule-set build. |

### Taken from them

| What | From | Why |
| --- | --- | --- |
| A list in the README of which skill needs which other | tstack | Three mstack skills use a script that lives in another skill's folder. Someone who installs with `--skill` needs to know. |
| A skill template with fixed sections, written in the authoring rules and enforced by a check | vercel-labs (`AGENTS.md` template), mattpocock (frontmatter check) | Eleven skills had eleven shapes. One template lets an agent find the steps, the output and the failure cases in the same place every time. |
| Steps and reference as two kinds of content, with the reference below the steps or in a file beside the skill | mattpocock `writing-for-agents` (information hierarchy) | It is the reason the template has a `## Reference` section and allows no other. |
| Report a missing provider or model; never substitute one silently | tstack `council` | Already mstack's rule for tiers and for independent reviewers; tstack states it the same way. |
| The product in a skill's name only when the skill needs the product | mattpocock, vercel-labs | A skill has `orca-` only when it cannot do its job without Orca; the others have no prefix and name Orca in Harness notes at most. A name that says Orca on a skill that works without it would mislead. See [naming.md](naming.md). |

### Not taken

| What | From | Why not |
| --- | --- | --- |
| Install by copying folders | tstack | A copy goes stale. mstack links, and `--copy` is the exception for a harness that needs it. |
| Naming the L2 harness's tool beside the fallback, in the body | tstack | An `orca-` skill names Orca and the `orca` command in its body, because it cannot work without them; it names nothing of an L1 harness. A skill without the prefix names neither: what Orca adds, like an L1 difference, goes in Harness notes. |
| A model in a skill's name, or default model names in the body | tstack | Model names age; mstack names tiers. |
| Buckets under `skills/` | mattpocock | Harnesses read `skills/<name>/`; a bucket level needs an installer that flattens it. Eleven skills do not need buckets: the groups are in [naming.md](naming.md). |
| A plugin per harness as the main install | mattpocock | Plugin installs namespace skill names, and the Orca skills call each other by plain name. The manifests are there; `install.sh` is the main way. |
| A setup skill that asks questions once per repo | mattpocock | mstack's skills have no setting to ask for: what differs per machine is found, or given as an argument or an environment variable. |
| A frontmatter flag that stops the model from firing a skill | mattpocock | It is read by some harnesses only. The description decides when an mstack skill fires. |
| Compiled rule sets, a zip per skill, version metadata in frontmatter | vercel-labs | Build steps again: the file in the repo would not be the file the agent reads. Git holds the version. |
| Fetching the rules from a URL each time the skill runs | vercel-labs `writing-guidelines`, `web-design-guidelines` | The skill then depends on the network and on a harness's fetch tool, and what it does can change without a commit here. |
| Trigger-phrase descriptions (« Trigger this if the user says … ») | tstack | They work for a skill the user calls by a phrase. mstack's skills are also picked by agents from what the task needs. |
