---
name: revise-doc-lite
description: Make a small, careful edit to a large or important document without risking the rest of it - write the new version beside the old one, have three independent small-tier reviewers check the diff against the intended change, each from its own angle, show old and new to the user, and replace the old file only if all three find the diff coherent (the old one moves to a temporary folder). The light sibling of orca-revise-doc-heavy. Use when asked to edit a heavy or published doc carefully, for a precise change (a fact, a figure, a sentence), or when the user names this skill.
---

# Revise a document, lite

Make one precise edit to an important document: a new version beside the old one, three independent reviewers on the diff, then old and new shown to the user before the old file is replaced.

Usage: `revise-doc-lite <file> <intended change>`

## When to use

- Use for a precise change (a fact, a figure, a sentence) to a large, important or published document that must not be damaged elsewhere.
- Use when asked to edit such a document carefully, or when the user names this skill.
- Not for a rewrite, a merge or anything that could lose content: use `orca-revise-doc-heavy`.
- Not to write a document from notes or a conversation: use `curate-doc`.

## Inputs

- The file and the intended change.
- Model tier: the three reviewers run on the small tier. A tier is a selection hint, not a model ID or a claim that providers are identical. Honor an explicit user choice; otherwise resolve the tier to a model your L1 harness offers when the skill runs. Pass only supported model IDs and effort settings. Do not silently substitute a different tier or claim independent review when no separate reviewer ran.
- Who reviews: sub-agents of your L1 harness when it has them and they can run on the small tier; otherwise separate agent sessions that you can start and read back from (see Harness notes). Do not introduce tmux or cmux.
- For the last step: a way to show the user a diff. `diff -u` in the conversation is enough; a side-by-side view is better when there is one (see Harness notes).

## Steps

1. **Intent.** Write the intended change in one or two sentences. Everything below is judged against it.
2. **Source.** If the document is generated (a publish copy, a build output), edit its source instead, then regenerate.
3. **New version.** Copy the file to `<name>.new.<ext>` beside it and make the change only in the copy, with anchored edits. No reflow, no reformatting; keep the encoding and the final newline as they were. Write the change as if the document had always said it: no « now », « no longer », « updated », « previously » or any trace of the earlier wording.
4. **Diff.** `mkdir -p /tmp/revise-doc-lite` and save `diff -u <old> <new>` to `/tmp/revise-doc-lite/<name>-<YYYYMMDD-HHMM>.diff` (where there is no `/tmp`, or it cannot be written, the same folder under the OS temp folder, here and in step 7).
5. **Review.** Start three reviewers in parallel, each on its own and each with a different angle, on small-tier models, as sub-agents of your L1 harness or as separate agent sessions. A reviewer that runs in a session of its own is named `{doc_name}_reviewer_1`, `{doc_name}_reviewer_2` or `{doc_name}_reviewer_3` wherever the session has a title (see Harness notes). Give each reviewer only the intent, the diff file path (or the two paths with the instruction to run `diff -u` itself) and its own angle. A reviewer reads the diff output and nothing else: never the full documents, which would waste tokens and invite it to compare by inference.

   | Reviewer | Angle | It asks |
   | --- | --- | --- |
   | 1 | Intent | Does every changed line serve the intent? Is the whole intent there, or is part of it missing from the diff? |
   | 2 | Collateral | Leaving the intent aside: is anything else changed, lost or reworded (another fact, a number, a name, a link, a table cell, formatting, whitespace, the final newline)? |
   | 3 | Trace | Do the new lines read as if the document had always said this? Any trace of the earlier wording, any narration (« now », « no longer », « updated », « previously »), any neighbouring line shown in the diff that still states the old value? |

   Each answers with a verdict, coherent or not, and the line of any problem.

   The three must be independent, or their agreement proves nothing: three copies of one model on one prompt tend to agree with each other. Each reviewer is a fresh session that knows its own angle only: not the other angles, not another reviewer's verdict, not what you think of the edit. When small-tier models of several families can be reached (in your L1 harness, or in another installed one that you can start a session in), give the reviewers different families; when one family is all there is, the three angles still apply, and the report says the reviewers share a model. An explicit choice of the user comes first.
6. **Decide.**
   - All three coherent: go on to step 7.
   - Otherwise: leave the old file in place, delete nothing, fix the new version and go back to step 4; if the objection is about the intent itself, ask the user.
7. **Show old and new, then replace.** Show the user the change: side by side when your setup has a way to (see Harness notes), otherwise the output of `diff -u <old> <new>` in the conversation. Ask one question: keep the new version, or leave the old one. On keep, move the old version to `/tmp/revise-doc-lite/<name>.<YYYYMMDD-HHMMSS>.<ext>`, then move `<name>.new.<ext>` to the original name: the new version is at the original name and `<name>.new.<ext>` is gone. Otherwise the old file stays in place and the new version stays beside it, to be fixed. When the user's word was given before, replace without asking again, and say in the report where the old version is. If the document is generated, regenerate it from the edited source.

Change nothing else, publish nothing, commit nothing: publishing and committing stay the user's steps.

## Output

A report in a few lines: the intent, the lines changed, the three verdicts by angle with the model each reviewer ran on, what the user decided in the side-by-side review, and where the old version went (a temporary folder, cleared at restart).

## Failure handling

| What happens | Do |
| --- | --- |
| A reviewer finds the diff not coherent | Leave the old file in place, delete nothing, fix the new version and go back to step 4. |
| The objection is about the intent itself | Ask the user. |
| A reviewer does not answer, or cannot be started | Start another one for that angle. Never count a missing verdict as coherent, and never claim a review that did not run. |
| Sub-agents cannot run on the small tier | Run the reviewers as separate agent sessions that can. Do not replace the tier silently. |
| Only one model family can be reached | Keep the three angles, and say in the report that the reviewers share a model. |
| No side-by-side view is available, or it does not open | Show the output of `diff -u <old> <new>` in the conversation and ask the same question. |
| The user wants the old version back after the replacement | Copy it back from the backup folder; save the new version beside the document first, to be fixed. |
| The backup folder cannot be written | Do not replace the file. Tell the user, and ask where the old version should go. |

## Harness notes

- **Claude Code:** small / mid / top tier are, as a hint, the haiku / sonnet / opus families.
- **Codex:** small / mid / top tier are, as a hint, luna / terra / sol.
- **Other harnesses:** resolve each tier to the closest model the harness offers; when in-session sub-agents cannot select the tier, run that role as a separate session instead.
- **Orca (the L2 harness), when the session runs in it:** the skill works without it. A separate agent session is then a worker, started with the `orca` command (see Orca's own `orchestration` skill). Never leave a reviewer's tab under its default `worker-task_<id>` title: pass `--task-title "{doc_name}_reviewer_<n>"` and rename the tab at once (`orca terminal rename --terminal <handle> --title "{doc_name}_reviewer_<n>" --json`, or `orca chat rename --session <sessionId> --name "{doc_name}_reviewer_<n>" --json` for a chat tab), keeping any group prefix the workspace uses. With the `orca-revise-doc-heavy` skill installed beside this one, do step 7 as a side-by-side review in an Orca diff tab: follow `review-in-orca.md`, in the folder of the `orca-revise-doc-heavy` skill, with `<doc>` the file, `<new>` the `<name>.new.<ext>` and `/tmp/revise-doc-lite/` as the backup folder. Its `review_in_orca.py` moves the old version, opens the tab, and keeps the new version or puts the old one back on the user's word. If the tab does not open, follow the failure table of that page.
