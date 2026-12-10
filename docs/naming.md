# Skill names

The name of each skill, from what the skill does. Seven skills were renamed, each approved or chosen by the owner or under a rule the owner set, and one of them took its first name back; three kept their name; one left mstack; one is new.

## Rules

- A skill carries `orca-` only if it is about Orca: it cannot do its job without the `orca` command. A skill whose tie to Orca is absent or loose (optional, a fallback, an incidental mention) has no prefix, and names Orca only in its Harness notes. The owner set this rule; it replaces an earlier one, « `orca-` on every skill, as the mark of the collection ».
- The test: take Orca away. If the skill still delivers what its first line promises, by a route the skill itself describes, the tie is loose.
- The owner decides a case the test leaves open. `orca-mine-conversation` is one: it was built to go through Orca, and keeps one input that does not (a transcript path).
- Short, kebab-case, verb first where that reads well: the name says what the agent does.
- Skills that are chosen between read as a pair: the same stem, and the one word that differs is the reason to pick one.
- The name of the thing the skill acts on is singular when the skill takes one at a time.

## What the other collections do

| Collection | Convention | Examples |
| --- | --- | --- |
| gstack | One short word or verb for an action; two words where a pair needs it. | `review`, `ship`, `retro`, `context-save` and `context-restore` |
| pstack | One evocative word per method; a category prefix for a family. | `recall`, `interrogate`, `swarm`, `principle-fix-root-causes` |
| tstack | Verb then object for an action; the phrase the user says, as it is said, for a trigger. | `babysit-pr`, `file-pr`, `takeover`, `full-stop`, `catch-up` |
| mattpocock/skills | A bare verb for an action; `to-<output>` for a conversion; a gerund for a standing discipline; the product in the name only when the skill is tied to it. | `implement`, `triage`, `to-spec`, `diagnosing-bugs`, `git-guardrails-claude-code` |
| vercel-labs/agent-skills | Verb first for an action, and the product named when the skill needs it; a noun phrase for a set of guidelines. | `deploy-to-vercel`, `vercel-optimize`, `react-best-practices` |

Taken from them: verb then object (tstack, mattpocock); a shared stem for a pair (gstack's `context-save` and `context-restore`); the product in the name only when the skill needs the product (mattpocock, vercel). Not taken: names that are the phrase the user says (`full-send`, `grill-me`): they are short to type and say nothing to an agent that reads a list of skills.

## The names

« Risk » lists what calls the skill by name. Every rename also touches the same places: the folder, the frontmatter, the tables in `README.md` and `AGENTS.md`, `docs/`, the installer's list of old names (so that a leftover link is removed), the link in each harness's skills folder, and what the owner types to invoke it. An agent definition or a project instruction file outside this repo that calls a skill by name must follow the rename too.

| Earlier name | Name | Why | Risk |
| --- | --- | --- | --- |
| `curate-docs`, then `orca-curate-doc` | `curate-doc` (applied) | It writes or tidies one document so that it states the subject as it stands. One document at a time, so the singular. **Tie to Orca: loose.** Only its last step used Orca, to show the result beside the original in a diff tab, and the skill already described the route without it (`diff -u` in the conversation). The curation itself never needed Orca. The prefix is dropped; the diff tab is one line of Harness notes. | Named in the improvement list of `docs/comparison.md`. In Orca its last step calls the review script of `orca-revise-doc-heavy`. Its backup folder is now `/tmp/curate-doc/`. |
| (new) | `clueless` (the owner's name for it) | The user has lost the thread; the agent says its last message again so that it stands on its own. The name is the word the user says at that moment, which the other names avoid on purpose; here the trigger is the whole point, and the owner chose it. **Tie to Orca: none.** | None: nothing calls it. Its description must fire on the phrases people use (« I'm lost », « what do you mean »). |
| `orca-mine-conversation`, then `mine-conversation` | `orca-mine-conversation` (chosen by the owner; applied) | It answers a question about whole agent transcripts with reader agents and a grader. « Mine » is right: a lot is read to bring back a little. **Tie to Orca: hard, by the owner's choice.** The prefix was dropped once, when the skill found transcripts by itself and Orca was one optional kind of id. The owner then asked for the opposite design: the skill asks Orca first, for any id, which L1 harness runs the conversation, in which folder and under which session, and only then explores for the transcript. Its steps are `orca` commands, so it carries the name. One input needs no Orca, a transcript given by its path: it is kept because it costs nothing, and it does not make the tie loose, since the skill's own route to a conversation is Orca. | `orca-replace-agent/prepare.py` imports `../orca-mine-conversation/condense.py`; `orca-replace-agent/SKILL.md` names the skill and its scripts; `clueless` names it; the scratch folder is `/tmp/orca-mine-conversation/`; the `name` in its `workflow.js`; the installer removes a link left under `mine-conversation`. The variables `TRANSCRIPT_GLOBS` and `ORCA_TRANSCRIPT_GLOBS` are gone with the table of layouts they extended: `TRANSCRIPT_ROOTS` adds folders to explore. |
| `orca-replace-agent` | Keep | It replaces a running Orca agent with a new one that takes over its work. Verb first, the right object. **Tie to Orca: hard.** What it replaces is an Orca tab; it launches the replacement with `orca agent launch` and routes the old agent's mail to it. | None: no change. |
| `orca-report` | Keep | A worker sends its parent a status and keeps working. One verb, and the shortest name in the set for the skill used most often. **Tie to Orca: hard.** The status is Orca mail to the parent session; there is no other channel in the skill. | None: no change. |
| `orca-shutdown-request` | `orca-request-close` (chosen by the owner; applied) | A worker checks that nothing is open, sends its parent a last recap, and asks to be closed. The worker asks to be closed and the lead closes it, so the two names read as a pair: `orca-request-close` and `orca-close-worker`. `orca-final-report` was proposed first, as the sibling of `orca-report`; the owner preferred the pair with the lead's skill. **Tie to Orca: hard.** The recap is Orca mail, and what is closed is the worker's Orca terminal. | `orca-report` and `orca-close-worker` name it, and `orca-close-worker` gives its file path to the worker (`../orca-request-close/SKILL.md`). The subject line of its mail is « Close request: … »; a lead still accepts « Shutdown request: … » from a worker on the earlier name. The per-harness invocation lines in two skills. |
| `orca-shutdown-worker` | `orca-close-worker` (chosen by the owner; applied) | A lead closes one of its workers after five checks. The text of the skill and Orca's own command (`orca terminal close`) both say « close »; « shutdown » appeared only in the name, and suggested stopping a process. Verb first, and the pair of `orca-request-close`. **Tie to Orca: hard.** Every check reads Orca (the worker's terminal, its mail, its session) and the close is `orca terminal close`. | `orca-request-close` is its counterpart and is named in its text; `orca-replace-agent` and `orca-watch-workers` point to it; no script calls it. |
| `orca-revise-doc-lite` | `revise-doc-lite` (applied) | One precise edit to an important document, reviewed on the diff by three reviewers. With its sibling it reads as a pair, and « lite » is the reason to pick it. `edit-doc` and `rewrite-doc` were considered: shorter, but « edit a doc » would fire on any small edit, and « rewrite » covers neither an enrichment nor a merge. **Tie to Orca: loose.** The three reviewers are sub-agents first, and Orca workers only as one way to get a separate session; the side-by-side diff tab was the last step, with `diff -u` as the route without it. Both are now one line of Harness notes. | `review_in_orca.py` and `review-in-orca.md` lived in this skill's folder; they moved to `orca-revise-doc-heavy`, since a skill that works without Orca should not carry Orca's script. Its backup folder is now `/tmp/revise-doc-lite/`. |
| `orca-revise-doc-heavy` | Keep | A rewrite, enrichment or merge of an important document, with a writer and a separate judge. « Revise » is the one verb that covers the three kinds. **Tie to Orca: hard.** The method is two supervised sessions that outlive their first report and write to each other: the writer keeps receiving findings, the judge gets a follow-up ledger pass. The skill builds that on Orca workers and Orca mail, and refuses another L2 harness. Sub-agents return once and cannot hold that exchange, so there is no route without Orca to describe. It also holds the side-by-side review script. | None: no change of name. It gained `review_in_orca.py` and `review-in-orca.md`. |
| `orca-tab-order` | `orca-reorder-tabs` (approved by the owner; applied) | It lists, sorts, orders and swaps the tabs of an Orca workspace. The earlier name was a noun phrase; the new one is the verb of the skill's own title (« Reorder Orca tabs »). **Tie to Orca: hard.** Orca's tabs are its object, through Orca's runtime RPC. | None beyond the common places; the script `orca_tabs.py` keeps its name. |
| `watch-workers` | `orca-watch-workers` (applied) | One inspection tick of an orchestrator over its workers. Verb first already. `orca-inspect-workers` was considered, since the skill is one tick and not a loop; « watch » stays because it is the word of the orchestrator's own protocol and of the skill's text. **Tie to Orca: hard.** Its job is to bind every change to an Orca session. Without the inventory it still gives a tick from git and the STATUS files, but marks every binding UNKNOWN: that is a degraded report, not the job done another way. | An orchestrator's agent definition that calls it by its old name, outside this repo. |

## Removed

| Name | Earlier names | Why it left | What replaces it |
| --- | --- | --- | --- |
| `orca-open-in-obsidian` | `orca-obsidian`, `open-in-obsidian` | It opened files in Obsidian with a script of its own, and used nothing of Orca. Obsidian publishes its own skills, which cover this and much more, and keeps them current. | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills), installed beside mstack and not copied into it: its `obsidian-cli` skill opens, reads and searches notes through the `obsidian` command. See « Companion skills » in the README. |

## The groups

| Group | Names |
| --- | --- |
| Documents | `curate-doc`, `revise-doc-lite`, `orca-revise-doc-heavy` |
| A worker and its parent | `orca-report`, `orca-request-close`, `orca-close-worker` |
| Agents | `orca-replace-agent`, `orca-watch-workers` |
| The workspace | `orca-reorder-tabs` |
| Conversations | `orca-mine-conversation`, `clueless` |

## Gotchas

- A rename breaks a live session that has the old name in its skill list until it starts again: the link it loaded from is gone.
- `orca-mine-conversation` and `orca-replace-agent` are installed together: one imports a script from the other by folder name.
- A name can come back. `RENAMED` in `install.sh` then maps the name in between to the current one (`mine-conversation:orca-mine-conversation`), and the entry that mapped the current name away is deleted: left there, it would make the installer remove the skill it has just linked.
- `revise-doc-lite` and `orca-revise-doc-heavy` are chosen between and no longer start the same way. The stem `revise-doc-` and the last word still make the pair; in a sorted list they sit apart.
- A skill without the prefix must not grow an Orca step in its body: the check refuses it. What Orca adds goes in Harness notes, or the skill takes the prefix back.
- `orca-request-close` and `orca-close-worker` are two halves of one exchange between two agents, which may run different versions for a while. A lead on the new name still accepts a subject line « Shutdown request: … », and says so in its text.
- A plugin install namespaces the names (`mstack:orca-report`): a rename changes those too.
