---
name: clean-old-worktrees
description: Audits git worktrees and removes stale ones whose review request is merged, or that are inactive with no review request and no real local work. Safe to run as a scheduled task.
---

# Clean Old Worktrees

Removes stale git worktrees from any repository.

## Key lesson: prefer remote review state when available

Local git often cannot reliably prove that branch work is merged, especially
when a repository uses squash or rebase merges. In those cases:

- `git branch --merged <base>` may report a branch as unmerged even though its
  review request was merged by squash.
- `git log <base>..<branch>` shows local commits that no longer exist on the
  base branch after squash merge.
- Patch-id checks can be noisy when the base branch drifts or generated files
  change.

When the repo has GitHub or GitLab configured, query the review request state
directly and use that as the primary signal:

```bash
# GitHub
gh pr list --head <branch> --state all --json state,number,mergedAt

# GitLab
glab api "projects/:id/merge_requests?source_branch=<branch>&state=all" \
  | jq -r 'if length==0 then "NO-MR" else (sort_by(.iid)|last|"\(.state)|!\(.iid)") end'
```

- `merged` → work was accepted; worktree is removable if there is no real local dirt.
- `closed` → abandoned/superseded; keep or ask unless the user explicitly wants cleanup.
- No review request → treat as local work unless it is an empty scratch branch.

If no host CLI is available, fall back to conservative local checks and ask
before deleting anything with commits ahead of the base branch.

## Gotchas learned the hard way

- **zsh does not word-split unquoted vars.** `for x in $list` iterates ONCE over the
  whole string. Use a `printf '%s\n' a b c | while read -r x` loop instead.
- **Host CLIs can flake on rapid sequential calls** — re-run blank or failed review-state queries.
- **"dirty" is usually NOT real work.** Three noise classes to filter out before treating
  a worktree as having uncommitted work:
  - Worktree filesystem artifacts: missing root tooling files or stale prunable entries.
  - Generated/untracked dirs: `node_modules`, build output, coverage, codegen output.
  - Editor/local config: `.vscode/`, `.idea/`, `.cursor/`, `.zed/`, local env files.
  - Use the repository's `.gitignore` and common generated-file patterns before deciding
    dirt is real. What's left in source, tests, docs, assets, or config is real local work.

## Steps

### 1. Fetch + list worktrees

```bash
cd <main-worktree-root>
BASE_REF="${BASE_REF:-$(git remote show origin 2>/dev/null | sed -n '/HEAD branch/s/.*: //p')}"
BASE_REF="${BASE_REF:-main}"
git fetch origin "$BASE_REF" --quiet
git worktree list --porcelain | awk '/^worktree /{wt=$2} /^branch /{print wt"\t"$2}' \
  | sed 's#refs/heads/##'
```

Skip the main worktree. If the user gave a path prefix or pattern, operate only
inside that scope; otherwise audit all non-main worktrees.

### 2. Get review state for each branch when possible

Use `gh` or `glab` based on the remote host. Run one query per branch with a
newline `while read` loop. Re-run blanks or transient failures.

### 3. Classify real uncommitted work

For each worktree, run `git -C <path> status --short` and filter generated or
local-only noise using repo-specific ignore patterns. If anything meaningful
remains, it has **real** uncommitted work.

### 4. Removal decision

Remove if:
- Review state is **`merged`** and there is no real uncommitted work, OR
- **empty scratch**: no review request, 0 commits ahead of `origin/<base>`, and only noise dirt.

Keep if:
- Review request is `closed` without merge, OR
- No review request exists and the branch has commits ahead of the base, OR
- Review state is merged but real uncommitted work exists — ask before discarding
  because removing with `--force` throws those edits away.

### 5. Remove worktree + branch

Run from the main worktree root. Use `--force` only for cases already classified
as safe or explicitly approved by the user. Use `branch -D` only when review
state or user confirmation proves deletion is intended:

```bash
git worktree remove "<worktree-path>" --force
git branch -D <branch>
```

If `git worktree remove` fails with `'.git' does not exist` (a `prunable` entry whose dir
is already gone): `git worktree prune`, `rm -rf` the leftover dir, then `git branch -D`.

### 6. Report

Table of removed (with review request number + why) and kept (with reason).
When run as a scheduled task with no user present, default to removing only the
safe set (`merged` with no real dirt, plus empty scratch branches). List
merged-with-real-dirt, closed/unmerged, and no-review branches as "kept — needs
review" rather than force-removing them.
