# The writer's brief

The brief is self-contained: the writer knows nothing else. It carries these parts, in this order. Text in « » is the wording to keep.

## 1. The task in two sentences

What is revised, and the kind of revision. « You produce a candidate beside the original; you never edit the original. »

## 2. Files

Absolute paths: the original (read-only) and its size, so the writer reads it in chunks and in full before writing; the writing rules that apply; for an enrichment, each source and what it is trusted for; the outputs (candidate, change map, later the ledger); the absolute path of `check_revision.py`, the checking script shipped in the skill's folder.

## 3. What the document is and who reads it

Two or three sentences. Say what a lost or changed fact costs the reader.

## 4. The goal

Ensure **full coherence of the whole document** while keeping every untouched line byte for byte (anchored edits, no reflow, preserve encoding and final newline) so `diff -u` isolates only intentional changes. Whenever a change touches a rule, role, step, interface or term, search the entire document and bring every other section, table, list and reference in line so nothing contradicts or lags behind.

For a same-content revision: the same content in a clearer, fully coherent form, each fact stated once where a reader looks for it. Size is an outcome, not a target.

For an enrichment or integration: what enters, from where, and the precedence. For an enrichment where the original wins: « where the source and the original disagree on a decision, a rule, a step, a role, an order, a number or a name, the original stands and nothing is carried on that point. » For an integration where the source updates the original: state explicitly that the source overrides on its points and every other place in the document stating the superseded rule must be updated to match.

## 5. What must not change

A numbered list of contracts, written for this document: every decision with its number and status text; every number, cap, name, command, path, state and date; every status and every « to verify »; every row and column of the tables that matter; the section subjects and the sub-section numbers other parts refer to; the sources and their links; the image references. « Keep untouched lines byte for byte: no reflow, no reformatting. If you are not sure whether a change keeps the meaning, keep the original wording. »

For an enrichment, add: « the original's lines stay as they are; you insert, you do not reword », and the short list of original lines the coordinator allows to change, if any.

## 6. What must not appear

« Anything that is not in the original (or, for an enrichment or integration, in the named sources): no new fact, rule, example, number, order, count, qualifier, recommendation or summary judgement. »

**Always cut interim chatter, except for decisions:** strip all interim chatter, working-thread commentary, deliberation noise and transitional phrasing, whether from the incoming source or in touched passages (« no longer », « now », « instead of », « replaces », « previously », « updated », « changed from », « for now »). The document must read from first line to last as if written in its coherent target state the first time. **Sole exception - decisions:** the decisions table or section (if the document has one) is the only place where decisions and their concise standing rationale, status, author and date appear, stated as the decision in force (never as « replaces » or « previously »); prose everywhere else states only the resulting rule or contract, with interim rationale chatter cut off. Then add the document's own writing rules.

For an enrichment, add: an addition keeps the status its source gives it and never a stronger one; the dead or chatty part of a carried item is cut, and the item is dropped when nothing substantive remains; the items the coordinator leaves out on purpose, each with its reason.

## 7. What the writer may do

For a same-content revision: split sentences; turn dense text into bullets or small tables; move detail out of a table cell to notes under the table; state a fact once and point to it elsewhere; define a term once; cut interim chatter outside the decisions section; fix a sentence that contradicts itself when the document settles the right reading elsewhere, and say so in the change map.

For an enrichment or integration: place each addition or update where a reader looks for it, inside the existing structure; add a sub-heading when several additions belong together; search the whole original before editing so partial coverage is completed cleanly without duplication and every distant section referencing the old state stays coherent.

## 8. How to work

1. Read everything in full first.
2. Work section by section with anchored edits so untouched lines remain byte-identical. For each touched concept, grep/search the whole document to bring every related section, table and summary into full coherence.
3. Cut interim chatter everywhere outside the decisions table/section; when cutting chatter from a source item, record that only the substantive rule/decision was carried.
4. Keep the change map as you go, one block per section. Its lists: moved, merged, cut (and where the fact is fully stated, or that it was interim chatter), added (and its source line), rewritten (before and after, when lines change), not carried (and why), kept unclear on purpose. « If a list is empty, say none. »
5. For an enrichment or integration, the change map also holds the coverage table: every item of the source, with carried (where), already there (where) or not carried (reason).
6. Save `diff -u <frozen-original> <candidate>` to `candidate.diff` in the working folder (refresh it whenever you edit the candidate).
7. Final self-check by script and by reading: run `python3 <path of check_revision.py, given in this brief> <frozen-original> <candidate> --change-map change-map.md [--source <source> ...]` and settle every finding it prints, by fixing the candidate or by declaring the item in the change map; then inspect `candidate.diff` hunk by hunk to confirm every changed line serves the intent/source and appears in `change-map.md`, with zero unintended reflow or drift; verify full-document coherence across sections; check every decision number once with the right status text, every identifier still present, every table row as wide as its header, every internal reference resolving, and zero interim chatter or banned transitional wording outside the decisions section.

« Use your own sub-agents only for checks, never to write the candidate. »

## 9. Constraints

Where it may write; what it must not touch; no publication; no secret printed or stored.

## 10. Done when

The self-check passes and the files exist. The report gives the paths, the sizes of both versions, the counts of each list of the change map, and what was kept unclear on purpose.

## 11. After the first version

« Stay available. A judge compares your candidate with the original part by part and sends you its findings, one message per part, each with an id and a grade. Apply or deny every finding. Apply means editing the candidate. Deny needs a reason that points to where the candidate already states the fact, or to the rule of this brief that forbids the change. Record each one in the ledger: id, grade, the finding in one line, applied or denied, where, reason. Answer each message with the counts. A must-fix finding is denied only when the fact is demonstrably in the candidate. If a finding conflicts with this brief and you cannot settle it, ask your coordinator and wait. »
