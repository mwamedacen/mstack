---
name: orca-watch-workers
description: Use on every scheduled or requested inspection tick of an orchestrator session, or whenever the user asks whether the worker sessions have finished anything, whether the tree is clean, or what is running in Orca. Also use before merging or tearing down a worker.
---

# Watch workers

Run one tick of a lead's watch over its workers in Orca: bind every change in the repo to a session, and report what needs acting on.

## When to use

- Use on every scheduled or requested inspection tick of an orchestrator session.
- Use whenever the user asks whether the worker sessions have finished anything, whether the tree is clean, or what is running in Orca.
- Use before merging or tearing down a worker.
- Not to merge, message or tear down by itself: inspection alone authorizes none of these.
- Not to close one worker: use `orca-close-worker`.

## Inputs

- Python 3 (`python3`; where that command does not exist, `python`, when it is Python 3), `git` and the `orca` command. Without a working `orca` command the tick still runs, on git and the STATUS files alone (see Failure handling). Open pull requests are listed when the `gh` command is signed in, and reported as unavailable otherwise (`--no-prs` leaves them out).
- `inspect.sh` is in this skill's folder: give its full path when you run it, because the working directory must stay inside the repo being watched.
- [files.md](files.md) defines the plain files the lead and its workers keep their state in: a BRIEF and a STATUS file per worker, `CLAIM` lines, lock folders; where they live and what each line means. Read it once before your first tick, and whenever a line of the script's output is unclear.

## Steps

The job is to **bind every change to a session** and to surface what needs acting on. Judgement lives here; the facts come from the script, and so does what changed since the last tick.

1. **Run the inspection**, from anywhere inside the repo or one of its worktrees:

   ```sh
   sh <this skill's folder>/inspect.sh
   ```

   It prints, in order: the Orca agent inventory of this repo (session IDs, workspace paths, L1 harnesses, reported states and their age), the orchestration files (each STATUS with its state, age, last lines and `CLAIM` lines; briefs; locks with owner and age), every worktree with its head commit, dirty / untracked / ahead-behind counts and the dirty paths, open PRs with head commit and check state, stashes, and a `BIND` line per worktree that pre-computes agent session ↔ worktree ↔ status matches.

   Then two sections that are computed, not remembered:

   - `=== SINCE LAST TICK ===`: the time of the last tick, and every difference with it: new status lines per worker, states that changed, locks taken or released, new commits and dirty paths per worktree, pull requests opened, updated or no longer open, jobs moved to `done/`. On the first tick it says so.
   - `=== DIGEST ===`: four lists with an age on every row. **Needs you** (candidates: BLOCKED, FAILED and DONE workers, silent workers, unbound dirty worktrees, a dirty main checkout, stale or ownerless locks, failing checks), **New since last tick**, **In progress**, **Unmanaged**.

   The script changes nothing in the repo, its worktrees or Orca. It writes two files of its own in `<orchestration folder>/watch/`: `snapshot.json`, read back at the next tick, and `digest.md`, the digest above, rewritten at each tick: the user can open it at any time. For a look between two ticks, add `--no-save`, so that the next tick still compares with the last real one. `--state-dir <dir>` puts the two files elsewhere; `--stale-min <n>` moves the 30-minute threshold for a silent worker or an old lock.

   When Orca's agent inventory cannot be had, the script does not stop. It says `UNAVAILABLE` under `=== AGENTS (Orca) ===` and gives a degraded tick from git and the STATUS files: every `BIND` line reads `agents=UNKNOWN`, no worktree is listed as unbound, no agent is reported as gone, and the first row of « Needs you » says that session binding is UNKNOWN.

2. **Check a reported state only when it needs checking**, with `orca agent show <id> --json` and `orca agent read <id> --json`. Inventory state alone does not prove a session is alive or dead; unavailable or truncated inventory means UNKNOWN.

3. **Bind every change**, with the binding rules under Reference. « Needs you » holds candidates: the script cannot read a `CLAIM` against a dirty path, nor tell a dead session from a quiet one. The binding rules decide what is an alert.

4. **Report**, in the shape given under Output.

5. **Act only as authorized.** Apply only the action table already authorized for this mission (merge flow on DONE, relay BLOCKED, clear stale locks, tear down). Inspection alone does not authorize messaging, merges or teardown.

Never revert, stash, checkout or delete anything the script shows. An unbound change is an alert for the user, not a mess to clean.

## Output

The report, in this order, nothing else:

1. `⚠ ALERTS` — one line each, or `none`.
2. Workers — one line each: `slug · state · last STATUS line · PR #n (checks)`. States: WORKING, IDLE, BLOCKED, DONE, DEAD, UNKNOWN. Orca `done` describes a completed turn; report workflow DONE only with the task result or STATUS evidence.
3. Finished since last tick — DONE lines and merged PRs, taken from `=== SINCE LAST TICK ===`, never from memory. On a first tick, say that there is no earlier tick to compare with.
4. Unmanaged — leftover worktrees and non-worker sessions, one line each.
5. Actions taken this tick — lock cleared, worker nudged, merge flow started, teardown done.

If `=== SINCE LAST TICK ===` says nothing changed and « Needs you » is empty, say so in one line. Give ages as the script prints them: a row that has needed the user for three hours is not the same row as one that appeared a minute ago.

The script also leaves `digest.md` and `snapshot.json` in `<orchestration folder>/watch/`.

## Failure handling

| What happens | Do |
| --- | --- |
| The script says the Orca inventory is unavailable or unreadable | The tick is degraded, not lost: report the worktrees, the dirty paths, the STATUS files, the locks and the pull requests as usual, and put first, under `⚠ ALERTS`, that Orca's inventory could not be had and why. Every session's state is UNKNOWN: call no session dead, no worktree unbound and no worker gone. A dirty path is bound only by a STATUS `CLAIM`; one with no claim is « binding UNKNOWN », not an alert of its own. Take no action that depends on a session's state. |
| The inventory is truncated | A session that is not listed is UNKNOWN, not gone. |
| The pull requests are unavailable (`gh` missing or not signed in) | Report them as unavailable; the rest of the tick stands. |
| The script cannot write its snapshot | It says so. Report that the next tick will have nothing to compare with; pass `--state-dir` next time. |
| A change is bound to nothing | An alert for the user. Verify the session's state before calling it dead; never clean the change yourself. |
| An action is not in the mission's action table | Do not take it. Report what you would have done. |

## Reference

### Binding rules

| Change | Bound if | Otherwise |
|---|---|---|
| dirty path inside a worktree | that worktree has an active agent and a matching CLAIM, or a current STATUS has a CLAIM covering it | unbound change → **ALERT** (verify session state before calling it dead) |
| dirty path in the main checkout | a live STATUS (worker or orchestrator) has a `CLAIM` covering it | **ALERT** |
| new files in a gitignored folder | invisible to git — trust `CLAIM` lines; a research job's output is expected there | not an alert |
| a worktree with no agent and no STATUS | pre-orchestrator leftover: **unmanaged**, report, alert only if dirty | |
| an agent session that is not a worker (no STATUS) | **unmanaged** session, report by title | |

### Common mistakes

- Running `lsof`/`ps` per process to find cwds — Orca's reported worktree path is the binding key.
- Treating an idle session that predates the orchestrator as a worker — no STATUS file means unmanaged.
- Trusting `git status` for research output — it is gitignored; the `CLAIM` line is the record.
- Alerting on the three-line delta of your own claimed files — check `STATUS-orchestrator.md` first.
- Saying what finished « since last tick » from what you remember of the previous report — the script's section is the record; your memory may be a summary of a summary.
- Running the script with `--no-save` on a real tick, or without it for a casual look — the first loses the comparison point, the second moves it.
