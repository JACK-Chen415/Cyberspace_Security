# GuardFlow Reviewer Environment Bootstrap

Date: 2026-06-02

This is a direct-dependency bootstrap seed for reviewer runs. It is not a transitive lockfile, and it was not built or verified by a clean-machine container run in this slice.

## Verified Scope

- Python 3.11.15 was available in this workspace.
- The reviewer quickstart runner is stdlib-only.
- The backend and paper-review commands rely on the direct pins already declared in `backend/requirements.txt`.

## Bootstrap Commands

```bash
cd <repo-root>
python3.11 -m venv .venv-reviewer
source .venv-reviewer/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements/reviewer-bootstrap.txt
```

## Optional Reviewer Checks

- If `detect-secrets` is already installed in your local environment, you may run it separately as an extra secret-scan check.
- The existing `backend/Dockerfile` is a reviewable container recipe, but this slice did not build or validate it.

## What This Is Not

- Not a resolved lockfile.
- Not a transitive dependency freeze.
- Not a container image or build artifact.
- Not proof of fresh-machine reproducibility.
