---
name: orca-revise-doc-heavy
description: Use when a long or important document must be rewritten, restructured, enriched from another source or merged without losing or changing what it says; when the user asks for a new version beside the old one, for a separate agent to critique or compare two versions, or says that no information may be lost. Uses diff-driven hunk review (borrowed from revise-doc-lite) together with full-document coherence checks and strict removal of interim chatter outside decisions, and shows old and new side by side in Orca before the original is replaced. Formerly revise-doc-with-judge. For one precise change (a fact, a figure, a sentence), use revise-doc-lite instead.
---

# Revise a document, heavy (writer and judge)

Rewrite, enrich or merge an important document without losing or changing what it says: a writer produces a candidate beside the frozen original, a judge that did not write it attacks every difference, and the user decides whether the candidate replaces the original.

Usage: `orca-revise-doc-heavy <file> <what to do> [parameters]`

## When to use

- A rewrite for clarity or structure of a document that other people or agents build from.
- An enrichment: details from an older or parallel document enter a trusted one.
- A merge of two documents into one.
- Not for a document one careful read can check, and not while its content is still being decided. The method checks fidelity, not design: settle the decisions with the user first.
- Not for one precise change (a fact, a figure, a sentence): use `revise-doc-lite`.
- Not to write a document from notes or a conversation: use `curate-doc`.

## Inputs

- The document, what to do with it, and any source to enrich or merge from.
- The `orca` command: the writer and the judge run as workers in Orca, and the last step shows old and new side by side in an Orca diff tab. Load Orca's own orchestration guide at the time of use: it gives the current commands. Do not introduce tmux or cmux.
- `check_revision.py`, [brief-writer.md](brief-writer.md) and [brief-judge.md](brief-judge.md), in this skill's folder (the folder that holds this `SKILL.md`): give the script's full path when you run it. It needs Python 3 (`python3`; where that command does not exist, `python`, when it is Python 3).
- `review_in_orca.py` and [review-in-orca.md](review-in-orca.md), in this skill's folder, for the side-by-side review of the last step.
- Model tiers: a tier is a selection hint, not a model ID or a claim that providers are identical. Honor an explicit user choice; otherwise resolve each role to an available model in the chosen L1 harness when the skill runs, and turn it into the provider's full model identifier at launch. Pass only supported model IDs and effort settings. Do not silently substitute a different tier or claim independent review when no separate reviewer ran.

Parameters are given as arguments when the skill is invoked, or stated by the user in the request. Anything not given takes its default: go with the defaults and do not ask about them.

| Parameter | What it sets | Default |
| --- | --- | --- |
| `kind` | Same content in a better form, enrichment from a source (insert only), or integration of a source (melted in, coherent) | Read from the request; ask only if it cannot be told |
| `writer` | Model and effort of the writer | A top-tier model in the chosen L1 harness, medium effort |
| `judge` | Model and effort of the judge | A top-tier model, high effort, from another model family than the writer when an installed L1 harness offers one; otherwise the writer's family, in a separate session |
| `probes` | Model and effort of the judge's sub-agents | A mid-tier model in the judge's L1 harness, medium effort; several families across the probes of one angle when they exist |
| `probe-order` | How the probes run | In parallel; the judge confirms and sends each probe's findings to the writer as they arrive |
| `max-probes` | How many probes run at the same time | 10 |
| `angles` | The attacks the judge runs | All the usual angles for the kind of revision (see the judge's brief) |
| `final-read` | The judge's full read of the candidate, last | On |
| `place` | Where the new version ends | At the original's path and name; once the revision is over, the original, its frozen copy and any intermediate versions move to `/tmp/orca-revise-doc-heavy/` (where there is no `/tmp`, or it cannot be written, the same folder under the OS temp folder) |

## Steps

The original's content is never edited. The file itself may be renamed or moved: frozen under a version name while the work runs, archived once it is replaced. A writer produces a candidate beside it with anchored edits so untouched lines stay byte for byte. A unified diff (`diff -u <frozen-original> <candidate>`, saved to `candidate.diff`) isolates every changed, cut or added line. A judge that did not write the candidate inspects the diff hunks and attacks the candidate across sections, grades every difference and sends its findings to the writer while it works. The writer applies or denies each finding in a ledger. The user decides whether the candidate replaces the original.

Three rules govern every heavy revision:

1. **Diff-driven fidelity (borrowed from `revise-doc-lite`).** Keep untouched lines byte for byte: no reflow, no gratuitous rewording, preserve encoding and final newline. Save `diff -u <frozen-original> <candidate>` to `candidate.diff` and refresh it after each pass. Unchanged passages are proven identical by `diff -u` and are never re-compared by inference; line-level loss, addition and source-fidelity checks read `candidate.diff` hunk by hunk and verify that every `-` and `+` line serves the intent or source and is accounted for in `change-map.md`.
2. **Full coherence of the whole document.** Unlike `revise-doc-lite`, checking the diff alone is never enough. Whenever a change alters a rule, role, step, boundary, number or term, every other section, table, summary or cross-reference in the document that stated or implied the old state must be brought in line so no two places disagree, state a fact twice or leave a stale assumption behind. Both the writer (by searching the whole document per touched concept) and the judge (through cross-section consistency probes and the mandatory full final read) enforce end-to-end coherence across touched and untouched passages alike.
3. **Cut all interim chatter, except for decisions.** Across every kind of revision, strip all interim chatter, revision narration, working-thread back-and-forth and transitional wording, both from incoming sources and from the document itself (« now », « no longer », « instead of », « replaces », « previously », « updated », « changed from », « for now », conversational notes or deliberation prose). The finished document must read from start to finish as if written in its current state the first time. **Exception - decisions only:** the decisions table or section (if the document has one) is the sole place where decisions and their concise standing rationale, status, author and date are recorded (still stated as the current decision in force, without « replaces » or « previously » history); body prose states only the resulting contract.

**The judge is as far from the writer as the machine allows.** Two sessions of one model share blind spots: what the writer did not see, its twin tends not to see either. When the installed L1 harnesses offer more than one model family at the judge's tier, take the judge from another family than the writer. When they offer one family only, the judge is still a separate session, and the report to the user says that writer and judge share a family. An explicit choice of the user comes first. The judge receives the files its brief names and nothing of the writer's conversation or reasoning; it is not told which model wrote the candidate. Each probe is a fresh session for one angle and one part; when several families exist at the probes' tier, spread the probes of one angle across them.

Core principle: the one who writes does not judge, and no difference between the two versions stays undeclared. The writer declares it in its change map, or the judge finds it. « Low value » is never a reason to drop a valid fact without listing it (except interim chatter, which must be cut and noted as chatter in the change map when coming from a source).

1. Agree with the user on the kind of revision (see Reference) and on what is a contract: decisions, numbers, names, statuses, table rows, sources.
2. Freeze the original: a read-only copy under a version name, or the file itself renamed and moved if the user prefers. Either way its content stays byte for byte. List the angles the judge will attack from: diff-hunk probes over `candidate.diff` for line-level fidelity, plus document-wide probes covering full coherence and interim chatter across the whole candidate.
3. Write the writer's brief from [brief-writer.md](brief-writer.md). Start the writer as a worker in Orca and name its tab `{doc_name}_writer` (keeping any group prefix the workspace uses). Wait for its report and `candidate.diff`.
4. Ensure `candidate.diff` (`diff -u <frozen-original> <candidate>`) is up to date, write the judge's brief from [brief-judge.md](brief-judge.md), and start the judge as a worker in Orca once the candidate exists, naming its tab `{doc_name}_judge`.
5. Answer the judge's doubts with a ruling it can reuse on the next parts. The recap records each ruling.
6. When the recap arrives, refresh `candidate.diff` and send the judge a ledger pass: every finding has a row; every applied row is really applied where it says; every denial's reason holds; every hunk of `candidate.diff` maps to `change-map.md` or an applied finding; full-document coherence holds across touched and untouched sections alike; no interim chatter remains outside the decisions table/section; the whole-document scripts pass again.
7. Check independently by script what a script can check. Run `check_revision.py` yourself, on the frozen original and the candidate as they stand after the ledger pass; do not take the writer's or the judge's word for its result:

   ```sh
   python3 check_revision.py <frozen-original> <candidate> --change-map change-map.md [--source <source> ...] [--decisions <heading of the decisions section>] > script-check.txt
   ```

   The script changes neither document. It checks that every hunk of the diff is accounted for in the change map, that no banned transitional or chatter marker sits on a line the candidate adds or changes outside the decisions section, that the sets of links, numbers and identifiers of both versions match (each lost or added item is a finding unless the change map names it or a source holds it), that local links resolve from where the candidate ends up, that table rows are as wide as their header, and that encoding and final newline are kept. It exits 1 when it has findings. A finding is a place to read, not a verdict: settle each one (the change map declares it, the intent covers it, or it goes back to the writer as a finding) and note how. Add a check of your own for what only this document has: decision numbers, status texts. Spot-check a few quotes.
8. Report to the user (see Output).
9. Show it side by side in Orca, then replace the original on the user's word, given in advance or after the verdict. Follow [review-in-orca.md](review-in-orca.md) with `<doc>` the original at its own path, `<new>` the candidate, and `/tmp/orca-revise-doc-heavy/` as the backup folder. The original moves to `/tmp/orca-revise-doc-heavy/<name>.<YYYYMMDD-HHMMSS>.<ext>`, its content untouched (old versions live in a temporary folder on purpose; the published page's history keeps the rest), and the new version is at the original's path under the original's name, so every link to the document keeps working. One copy of the new version exists. Check that its relative links and images resolve from there. Once the revision is over, the frozen copy and any intermediate versions move to `/tmp/orca-revise-doc-heavy/` too.

## Output

- The new version at the original's path and name, once the user has said to replace it; the original in `/tmp/orca-revise-doc-heavy/`.
- The working folder (see Reference): the frozen original, the candidate, `candidate.diff`, `change-map.md`, `script-check.txt`, the findings files, `findings-ledger.md`, `judge-recap.md`.
- A report to the user: the verdict, the diff line counts, the findings counts, the script's findings and how each was settled, which model wrote and which judged (and that they share a family, when they do), what is uneven in both versions, any edit you made after the verdict, and what the user decided in the side-by-side review.

## Failure handling

| What happens | Do |
| --- | --- |
| Orca cannot run | Report that dependency rather than switching to another L2 harness. Orca is the one this skill uses. |
| A worker fails right after its start | Check its status: a wrong model identifier starts a session that fails at once with nothing done. Start it again with the provider's full model identifier. |
| A worker falls silent | It is not proven dead: a network stall resumes by itself. Read its recent output before any recovery. |
| The judge cannot send its findings to the writer | The findings files on disk are the channel; the coordinator relays one line per part. |
| Only one model family is available for the judge | The judge is still a separate session; say in the report that writer and judge share a family, and lean harder on the script and on the cold-reader probe. |
| `check_revision.py` exits 1 | Settle each finding (the change map declares it, the intent covers it, or it goes back to the writer) and note how. |
| The original has a point the writer cannot settle | The writer reproduces it and lists it; the user settles it. |
| The diff tab does not open, or the user wants the old version back | Follow the failure table of [review-in-orca.md](review-in-orca.md). |

## Reference

### Roles

| Role | Does | Never does |
| --- | --- | --- |
| Coordinator (this session) | Freezes the original, writes the two briefs, starts the workers, rules on the judge's doubts, checks the ledger, reports to the user | Writes the candidate, or replaces the original without the user's word |
| Writer | Writes the candidate and the change map; applies or denies each finding and records it in the ledger | Changes the original's content |
| Judge | Sends sub-agents at the candidate from several angles, confirms each finding with a targeted read, grades it, sends it to the writer; reads the candidate in full only as its last step; writes the recap | Edits either document; reads the documents in full before the last step; argues a denial during the pass |
| Probes (the judge's own sub-agents) | Attack one part from one angle each (loss, additions, contradiction, coverage of a source, a cold read), in parallel, and return findings with quotes | Edit a document, or grade |

### Files

One working folder, beside the document or in a scratch area the user names:

- the frozen copy of the original, dated: the judge's only reference;
- the candidate;
- `candidate.diff`: `diff -u <frozen-original> <candidate>`, saved by the writer and refreshed after every edit pass;
- `change-map.md`: per section, what moved, merged, was cut (including cut interim chatter), was added (with its source), was rewritten (before and after), was not carried (with its reason), and what was kept unclear on purpose;
- `script-check.txt`: the output of `check_revision.py` (in this skill's folder), refreshed by whoever runs it last;
- `findings/<nn>-<part>.md`, one per part;
- `findings-ledger.md`: one row per finding: id, grade, the finding, applied or denied, where, reason;
- `judge-recap.md`.

### Three kinds of revision

In every kind: untouched lines stay byte for byte so `candidate.diff` (`diff -u`) isolates only real changes; the whole document must stay coherent end to end across all sections, tables and references; and all interim chatter is cut everywhere except in the decisions table/section (which keeps only the decision in force, its concise standing rationale if the table carries one, status and date).

**Same content, better form.** Nothing substantive is added. The writer may split, reorder, merge repeats, cut interim chatter outside decisions, and cut a repeat only where the fact stays fully stated elsewhere, bringing any cross-section references in line. Anything substantive the candidate says that the original does not is a finding.

**Enrichment from a source.** The original's lines stay as they are (except where bringing an existing line into coherence is explicitly authorized) and the writer inserts substantive content from the source while stripping the source's interim chatter. `candidate.diff` shows every insertion directly, and the judge's fidelity probes inspect those `+` hunks while its coherence probes check the whole candidate for contradictions or duplicates. State the precedence in both briefs: where the source and the original disagree, the original stands and nothing is carried on that point. Each addition keeps the status its source gives it, never a stronger one. The writer accounts for every substantive item of the source: carried (where), already there (where), or not carried (reason).

**Integration of a source.** The learnings of a source are melted into the original, which must stay coherent from first line to last. The new version reads as if written that way the first time: no trace of the earlier design, no account of what changed or why, no « no longer », « now », « instead of », « replaces », « previously »; what the source drops disappears from every place in the document that named or implied it. A decisions table, if the document has one, is the only place a decision (and its concise standing rationale) is stated, as the decision in force with its status and date, never as « replaces » or « changed from ». The writer puts a new statement where its subject lives, merges one that completes an existing statement, and replaces one that changes it, bringing every other section, table and summary in line. Lines no learning touches stay byte for byte in `candidate.diff`. State the precedence in both briefs: say which of the two stands when they disagree. The writer lists every rewritten or cut line in `change-map.md`, before and after, with the learning that caused it. The judge checks both `candidate.diff` hunks (every rewritten/cut line is justified by a learning) and the whole candidate (no distant section still states the old rule or repeats a fact twice).

### Working with Orca

The writer and the judge can run in any L1 harness; what matters is their model tier and that they can exchange messages or files. This part names what the method needs from Orca, not how to type it.

- The coordinator starts the writer and the judge as two supervised workers in the current Orca workspace, each from a self-contained brief passed as a file.
- **Tab names always carry `{doc_name}_{writer|judge}`** (`<doc_stem>_writer` and `<doc_stem>_judge`, keeping any group prefix the workspace uses; if probes run as Orca tabs rather than in-session sub-agents, `<doc_stem>_probe_<angle>`). Orca's `worker-start` defaults a tab title to `worker-task_<id>`: never leave that default. Pass `--task-title "{doc_name}_{writer|judge}"` at start and immediately rename the launched tab (`orca terminal rename --terminal <handle> --title "{doc_name}_{writer|judge}" --json` for a terminal worker, or `orca chat rename --session <sessionId> --name "{doc_name}_{writer|judge}" --json` for a chat worker).
- Both stay open after they report: the ledger pass is a follow-up assignment to the settled judge, and the writer keeps receiving findings.
- A model is named by the provider's full model identifier. Right after a start, check the worker's status: a wrong identifier starts a session that fails at once with nothing done.
- A worker reports its result, and asks the coordinator when in doubt and waits for the answer. Orca wakes the coordinator; the coordinator does not poll.
- A worker cannot address the assignment of a sibling worker. Start the writer first, put the address of its terminal in the judge's brief, and have the judge send its findings there as ordinary mail. If that fails, the findings files on disk are the channel and the coordinator relays one line per part.
- A worker that falls silent is not proven dead: a network stall resumes by itself. Read its recent output before any recovery.
- When the user says the work is over, release the workers. Their transcripts are kept.

Probes may use the sub-agents of the judge's L1 harness; the writer and judge remain sessions managed by Orca. Findings files and the ledger preserve the exchange when messaging is unavailable.

### Gotchas

- **The judge's context is the scarce resource.** Sub-agents read first, in parallel, each from one angle; the judge reads the whole candidate once, last, with a clean context, to catch what no part can show.
- **Additions hide better than losses.** A writer adds an order to an unordered list, a count, a qualifier, a summary. The judge lists what the candidate says that the original does not, for every part.
- **« Missing » cannot be quoted.** A claim that something is absent needs a search and a read of the place where it would be. Otherwise it is often there under other words.
- **The candidate moves.** The writer applies findings while the probes still run. Refer to the original by line and to the candidate by section and heading, and have the judge read the candidate's current text before it sends a finding.
- **Counts depend on how points were split.** Trust script comparisons for what can be counted, and readings for meaning.
- **Late edits escape the comparison.** Whatever the writer changes after a part was judged is covered only by the ledger pass. The same holds for the coordinator's own edits after the verdict: keep them few, check them by script, and tell the user.
- **A judge of the writer's own family agrees too easily.** Their findings overlap and so do their misses. When no other family is available, lean harder on the script and on the cold-reader probe, which share nothing with the writer's reasoning.
- **Unclear in the original stays unclear.** The writer reproduces a point it cannot settle and lists it; the user settles it.

## Harness notes

- **Claude Code:** small / mid / top tier are, as a hint, the haiku / sonnet / opus families.
- **Codex:** small / mid / top tier are, as a hint, luna / terra / sol.
- **Other harnesses:** resolve each tier to the closest model the harness offers; when in-session sub-agents cannot select the tier, run that role as an Orca worker instead.
