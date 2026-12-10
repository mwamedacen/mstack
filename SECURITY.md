# Security

## Reporting a problem

Report a security problem privately, not in a public issue or pull request: use GitHub's private vulnerability reporting, at <https://github.com/mwamedacen/mstack/security/advisories/new>.

Say which skill or script is affected, how to reproduce the problem and what it allows. Never include a real token, a transcript or another person's data in a report.

If that page is not available, open an issue titled « Request for a private security contact », with no detail in it.

## Scope

mstack is a set of skills and scripts that run on your own machine, with your own access. In scope: the scripts under `skills/` and `scripts/`, and `install.sh`. Some of them read sensitive local data: the auth token in Orca's runtime file (`orca-reorder-tabs`), Orca's session stores and whole conversation transcripts (`orca-mine-conversation`, `orca-replace-agent`). A way to make one of them leak that data, write outside the folders it documents, or follow instructions found inside a transcript is a security problem.

A problem in Orca, in an agent harness or in a model belongs to that project.

Fixes land on `main`; there are no separate versions to patch.
