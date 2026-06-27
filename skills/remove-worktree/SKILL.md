---
name: remove-worktree
description: Removes the current git worktree and optionally deletes the associated branch. Use when the user says "remove this worktree", "clean up this worktree", "delete this worktree", "remove the worktree", or "/remove-worktree". Also triggers when the user is done with a feature branch and wants to clean up the worktree they're currently in.
---

# Remove Worktree

Safely removes the current git worktree from any git repository.

## Steps

### 1. Gather info

**CRITICAL**: The current shell cwd may be inside the worktree being deleted, which becomes invalid after removal. **Always prefix every git command with `cd <main-worktree-path> &&`** to avoid "No such file or directory" errors that cause infinite retry loops.

```bash
# Get info BEFORE anything else — these may fail if cwd is already gone
git rev-parse --show-toplevel   # current worktree root
git branch --show-current       # branch name
```

Then identify the main worktree (always the first line of `git worktree list`):

```bash
cd <main-worktree-path> && git worktree list
```

### 2. Safety checks — abort if any fail

- **Not the main worktree**: the path from `git worktree list` marked as the bare/main entry (first one) must differ from the current path. Never remove the main worktree.
- **Identify main worktree path**: it is usually the first non-prunable entry in `git worktree list`, for example `/path/to/repo  <hash>  [main]`.

### 3. Check for uncommitted changes

```bash
cd <main-worktree-path> && git -C <worktree-path> status --short
```

If there are uncommitted changes, tell the user and ask whether to proceed with `--force` or stop. Don't force-remove silently.

If the worktree directory no longer exists on disk, skip this check — there's nothing to lose.

### 4. Confirm with the user

Show a summary before doing anything destructive:

```
About to remove:
  Worktree: <path>
  Branch:   <branch-name>

Delete the branch too? (yes / no)
```

Wait for confirmation before proceeding.

### 5. Remove the worktree

**Always run from the main worktree directory:**

```bash
cd <main-worktree-path> && git worktree remove <worktree-path>
# or, if the user confirmed force:
cd <main-worktree-path> && git worktree remove --force <worktree-path>
```

**If the worktree directory is already gone** (e.g., manually deleted or partially cleaned up), `git worktree remove` will fail. In that case, use prune instead:

```bash
cd <main-worktree-path> && git worktree prune
```

This cleans up the stale worktree reference from git's tracking. Do NOT retry `git worktree remove` in a loop — if the directory doesn't exist, prune is the correct fix.

### 6. Optionally delete the branch

If the user said yes to deleting the branch:

```bash
cd <main-worktree-path> && git branch -d <branch-name>
# or -D if they explicitly want to force-delete an unmerged branch
```

If `-d` fails because the branch is unmerged, report this and ask whether to force-delete with `-D`.

If the branch doesn't exist (already deleted), just report that and move on.

### 7. Confirm success

Report what was removed. If the branch was also deleted, say so. If it wasn't (because the user skipped or it failed), say so too.

**Do not retry failed commands in a loop.** If a step fails, diagnose why (directory gone? branch gone? cwd invalid?) and use the appropriate fallback described above.
