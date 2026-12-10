# mstack

This repo holds agent skills in the open Agent Skills format. Each skill is `skills/<name>/SKILL.md` with the scripts it needs beside it.

## Using a skill without installing it

Read `skills/<name>/SKILL.md` and follow it. Paths in a skill are relative to its own folder. Every skill has the same sections, in the same order: When to use, Steps, Output, Failure handling.

The skills use a few terms without defining them: **L1 harness** (the coding agent that runs the model, such as yours), **L2 harness** (the layer that runs and coordinates L1 agents; in these skills it is Orca), sub-agent, worker, lead, small / mid / top tier. They are defined once, in the glossary of `docs/authoring.md`.

| Skill | Use it to |
| --- | --- |
| `clueless` | say your last message again, simply and with its context, when the user is lost |
| `orca-mine-conversation` | answer a question about whole agent conversations, found through Orca |
| `orca-close-worker` | as a lead, close a worker safely |
| `curate-doc` | write or tidy a document so it states the subject as it stands |
| `orca-reorder-tabs` | list or reorder Orca tabs |
| `orca-replace-agent` | replace a running Orca agent with one that takes over its work |
| `orca-report` | send a status to the parent agent and keep working |
| `orca-request-close` | as a worker, send a recap and ask to be closed |
| `orca-revise-doc-heavy` | rewrite, enrich or merge an important document without losing content |
| `revise-doc-lite` | make one precise, reviewed edit to an important document |
| `orca-watch-workers` | run one inspection tick of an orchestrator |

## Changing this repo

- Follow `docs/authoring.md`: its template for `SKILL.md`, and its glossary. A skill uses the glossary's terms and never defines them again. The body of a skill names no harness, no harness tool and no model; what one harness needs differently goes in a closing `## Harness notes` section.
- A skill takes the `orca-` prefix only when it cannot do its job without Orca; it then says « Orca » and gives the `orca` command. Any other skill has no prefix and names Orca only in `## Harness notes`.
- Run `sh scripts/check.sh` before every commit. Run `sh scripts/test-install.sh` after a change to `install.sh`.
- Never run `install.sh` against a real home folder to test it; the test script uses a temporary one.
- Commit no secret, personal email address or machine-specific absolute path. The check scans for them.
- When you add, rename or remove a skill, update the tables in `README.md` and in this file. For a rename, also add the old name to `RENAMED` in `install.sh`, and for a removal add every name the skill had to `REMOVED`, so that a link left under an old name is removed.
