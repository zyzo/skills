---
name: remove-redundant-comments
description: Audit changed code (or a target path) for comments that restate what the code already says and remove them. Use when the user says "remove comments", "clean up comments", "scan for unnecessary comments", "comments that restate a const name", "/remove-redundant-comments", or before opening a review request. Keeps comments that explain a non-obvious WHY.
---

# Remove Redundant Comments

Recurring ask: the user repeatedly tells the agent to delete comments that
paraphrase the code. This skill makes that a one-shot pass with a consistent
rule set, so it stops being a manual line-by-line review before every PR/MR.

## Scope

Default scope is **the current diff** (changed lines only) — that is what the
user almost always means right before shipping. Widen to a path/package only if
the user explicitly asks ("scan the codebase", "widen the search").

```bash
# changed files vs the review base (override base with BASE_REF)
BASE_REF="${BASE_REF:-$(git remote show origin 2>/dev/null | sed -n '/HEAD branch/s/.*: //p')}"
BASE_REF="${BASE_REF:-main}"
git diff --name-only "$BASE_REF"...HEAD
```

## The rule

**REMOVE** a comment when any of these is true:

- It restates what the next line of code already says
  (`// convert camel case to start case` above `toStartCase(...)`).
- It re-describes a well-named const/function/variable.
- It is a JSDoc **prose** blurb that paraphrases the function name or walks
  through the body. (Keep JSDoc *type* annotations: `@param`, `@returns`.)
- It is a `// Step 1:` / `// Step 2:` section label — replace with a blank line.
- It defends *why* the code is written that way (justification smell) — instead
  rename/restructure so the choice is self-evident, then delete the comment.

**KEEP** a comment when it encodes a non-obvious WHY that cannot be read off the
code: third-party quirk, browser bug, spec edge case, security/ordering
constraint. Example to keep:

```ts
// The API rejects duplicate idempotency keys, so retry with the original request id.
```

When in doubt about a specific comment, **list it and ask** rather than deleting
silently — the user has occasionally said "keep this" (e.g. a deliberately-kept
camel-case note).

## Procedure

1. Resolve scope (diff by default). Read each changed file.
2. For every comment in scope, classify REMOVE / KEEP / ASK using the rule above.
3. Apply REMOVE edits. For a removed `// Step N:` label, leave a blank line so
   the structure still reads.
4. If a comment only exists because a name is bad, prefer renaming the
   const/function over keeping the comment — flag these to the user.
5. Present a short list: `path:line — removed "<comment>"`, plus any ASK items
   grouped separately. Do **not** touch comments outside scope.
6. Run the repository's formatter on changed files when one is configured. Infer
   it from scripts/config (`npm run format`, `yarn format`, `pnpm format`,
   `ruff format`, `cargo fmt`, `gofmt`, etc.) rather than forcing a specific tool.

## Anti-goals

- Do not strip license headers, `eslint-disable`, `@ts-expect-error`, codegen
  banners (`// This file is auto-generated`), or TODO/FIXME with real content.
- Do not reword comments into "better" comments — the goal is fewer, not nicer.
