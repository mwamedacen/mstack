# The files the watch reads

The orchestrator and its workers coordinate through plain files in one folder. `inspect.py` reads them and never writes them. This page defines them, so that the skill can be used, and a board set up, from this folder alone.

## The orchestration folder

`<git common dir>/orchestration`, where the common dir is what `git rev-parse --git-common-dir` prints. It sits inside the repository's `.git` folder, so every worktree of the repo sees the same one and git never tracks it.

| Path | Written by | Holds |
| --- | --- | --- |
| `BRIEF-<slug>.md` | the orchestrator, before it starts a worker | the job |
| `STATUS-<slug>.md` | the orchestrator (header), then the worker (log) | the worker's record, one line per event |
| `STATUS-orchestrator.md` | the orchestrator | its own header and log, and its `CLAIM` lines |
| `lock-<resource>/` | whoever holds the resource | a folder that exists while the resource is held; a file `owner` inside names the holder's slug |
| `done/` | the orchestrator, at teardown | the `STATUS` and `BRIEF` files of finished jobs |
| `watch/` | `inspect.py` | `snapshot.json` and `digest.md` (below) |

A **slug** is a short kebab-case job name. It is at once the branch, the worktree's folder name, the worker's session name and the stem of its files here.

## BRIEF

```text
# BRIEF <slug>
mode: research | implement | implement+deploy | review
base: <branch the job starts from and merges into>
worktree: yes | no
deploy: <targets, or empty>
merge: auto | ask
peers: reviewer=<slug> | implementer=<slug>[,<slug>]
## Goal
## Scope
## Done means
## Open points
## The user's words
```

`inspect.py` prints the `mode:` and `merge:` lines. `merge: ask` means a `DONE` waits for the user before any merge.

## STATUS

Everything above a line `---` is the header, `key: value` per line. The log is below it.

```text
slug: <slug>
worktree: <absolute path>
branch: <slug>
base: <base>
brief: <absolute path of the BRIEF>
spawned: <time> by orchestrator
address: <how to message this session, or ->
---
2026-09-03T12:00:00 STARTED
2026-09-03T12:10:00 CLAIM docs/notes.md build/report/
2026-09-03T12:30:00 PROGRESS tests written
2026-09-03T12:40:00 WAITING lock-device
2026-09-03T12:45:00 BLOCKED q1 <question the brief does not answer>
2026-09-03T13:20:00 DONE PR #12 @a1b2c3d <url> — <one line>
```

A log line is a local ISO time, a type in capitals, then free text. The header's `worktree:` line is what binds a STATUS to a worktree.

**State lines.** The last one gives the worker's state:

| Line | Meaning | State in the report |
| --- | --- | --- |
| `STARTED` | the brief is read, the worker is in its worktree | WORKING |
| `PROGRESS <one line>` | a milestone; also at least every 30 minutes while working | WORKING |
| `WAITING <what>` | idle on purpose: a lock, a review, a redirect | IDLE |
| `BLOCKED q<n> <question>` | needs a decision it cannot take | BLOCKED |
| `DONE PR #n @<sha> <url>`, `DONE report=<path>`, `DONE reviewed=<slugs>` | finished | DONE |
| `FAILED <why>` | cannot finish; the worktree is left as it is | BLOCKED, with an alert |

A worker never goes idle on a last line other than `WAITING`, `BLOCKED`, `DONE` or `FAILED`. A last line `STARTED` or `PROGRESS` that is older than 30 minutes therefore means a silent worker: `inspect.py` lists it under « Needs you ».

**Log-only lines.** They do not change the state: `ASSUMPTION`, `CLAIM`, `PR`, `BUILT`, `INSTALLED`, `DEPLOYED`, `RECV` in a worker's file; `SPAWNED`, `SENT`, `ESCALATED`, `MERGE`, `MERGED`, `TEARDOWN`, `ALERT`, `LOCK-CLEARED`, `CLAIM` and others in the orchestrator's.

A STATUS with no line below `---` belongs to a worker that was started and has not reported yet.

## CLAIM

`<time> CLAIM <paths>`, in a STATUS log. A session writes it **before** it first writes outside its own worktree: in the main checkout, in a gitignored folder, in shared configuration. The orchestrator claims in `STATUS-orchestrator.md` the files the user asked it to edit.

A claim is what makes a dirty path outside a worktree a bound change. It is also the only record of files that git ignores, where `git status` shows nothing. A path with no claim covering it, in the main checkout, is an alert.

`inspect.py` prints every claim under its STATUS. Matching a dirty path with a claim is a reading the agent does: a claim may name a folder, or several paths on one line.

## Locks

`lock-<resource>/` is taken with `mkdir`, which fails when the folder exists, so two sessions cannot both hold it. The holder writes its slug in `lock-<resource>/owner` and removes the folder when it is done. A worker that waits for a lock logs `WAITING lock-<resource>`, then `BLOCKED q<n> lock-<resource> held by <owner>`.

A lock is stale when its owner has no live session, or sits on `INSTALLED`, `DEPLOYED`, `DONE` or `FAILED` (it is past the locked step), or has been silent for more than 30 minutes. Only the orchestrator clears a stale lock, and only when the mission's action table allows it. `inspect.py` prints each lock with its owner and age, and lists under « Needs you » a lock whose owner has no STATUS file or that is older than the threshold.

## done/

At teardown the orchestrator moves a job's `STATUS` and `BRIEF` files into `done/`. A slug whose STATUS is in `done/` is finished and torn down; its worktree should be gone.

## What `inspect.py` writes: `watch/`

| File | Holds |
| --- | --- |
| `snapshot.json` | the facts of the last tick: agents and their states, each worker's last state line and line count, locks, worktrees with head commit and dirty paths, open pull requests with their checks, the names in `done/`; and for every row, `since`: when its current state was first seen |
| `digest.md` | rewritten at each tick, four lists: **Needs you**, **New since last tick**, **In progress**, **Unmanaged**, with an age on every row |

At each tick the script compares the new facts with `snapshot.json` and prints the difference under `=== SINCE LAST TICK ===`: new status lines per worker, states that changed, locks taken and released, commits and dirty paths per worktree, pull requests opened, updated or no longer open, files added to `done/`. That section is what « since last tick » means; nothing is taken from the agent's memory.

`--state-dir <dir>` or `ORCA_WATCH_STATE_DIR` puts the two files elsewhere, for a repo whose `.git` folder must not be written. `--no-save` compares and writes nothing: use it for a look between two ticks, so that the next tick still compares with the last real one.

## A repo with no orchestration folder

The skill still works: agents, worktrees and pull requests are inspected, every worktree and session is unmanaged, and `watch/` is created for the snapshot. There are then no claims, so every dirty path in the main checkout is an alert candidate for the user to explain.
