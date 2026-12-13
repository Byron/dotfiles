---
name: pr-supersede
description: "Independently solve the problem underlying a GitHub PR and open a replacement PR that links the superseded PR, clearly explains the issue, and relates it to Git. Use when asked to supersede, replace, or independently reimplement a PR, from a user-prepared pristine non-base worktree. Follows issue-full-auto through regression testing, commits, review, push, and pr-full-auto CI follow-up. Ordinary PR review or fixes to the original PR belong to other skills. After completion, follow-up prompts stay local unless new GitHub work is explicitly requested."
---

# PR Supersede

Take a source PR as evidence of a problem, derive the intended behavior, and solve that problem independently. Open a replacement whose explanation is understandable without reading the source PR and makes its relationship to Git concrete.

## Shared Workflow

Read [issue-full-auto](../issue-full-auto/SKILL.md) before starting. Reuse its **Starting Worktree**, **Fix Workflow**, **Commit Rules**, **Pull Request**, **Stop Conditions**, **Completion Criteria**, and **Workflow Lifetime** rules, with the adaptations below. This skill replaces its input classification and issue/advisory/plain-text reporting modes with source-PR context; do not classify a PR URL as a plain-text issue report. Where they differ, these adaptations take precedence.

In particular, preserve the prepared pristine non-base branch and starting worktree, Tix handling, regression-first implementation, Codex authorship, one post-commit Codex review per final commit hash, explicit push refspec, Byron-only Tasks header, and CI/review handoff. Do not create or switch branches/worktrees to make the input fit. Read-only inspection of the Git reference checkout does not relocate implementation work.

Invocation authorizes creating and maintaining the replacement PR. The source PR is read-only: do not push to its head, edit its metadata, comment on it, close it, or merge it unless separately requested. Do not merge the replacement. The word “supersedes” in the replacement description does not authorize closing the source PR.

## Resolve the Source and Target

1. Record and verify the starting worktree and prepared work branch using the shared workflow before editing. Run `gh auth status` before relying on `gh`.
2. Resolve the supplied PR URL, or PR number in an unambiguous current repository. Read its title, body, linked issues, relevant discussion, review threads, and metadata. Record its URL, number, author, state, base repository/branch/commit, and head repository/branch/commit. The PR number is not an issue number.
3. The source PR's base repository is the target repository, including when its head comes from a fork. Verify the local clone and selected push remote against that target as in `issue-full-auto`. Use the source PR's base branch unless the user specified another target. Confirm the local starting point is sufficiently current; fetching metadata is allowed, resetting or switching is not.
4. Verify that the prepared branch and its intended remote ref are distinct from the source PR's head. Inspect the commits and diff between the target base and the prepared branch: the replacement must not inherit the source implementation or introduce unrelated changes. If the prepared branch contains that work, stop and request a suitable pristine worktree instead of rewriting it.
5. Check whether the problem still exists on the target base. A closed or merged source PR is context, not proof that a replacement is needed. If the desired behavior is already present, report the evidence and do not create an empty or redundant PR.

## Extract the Problem Before Choosing a Solution

Start with the source PR's description, linked reports, and discussion, then inspect the target code and callers. Consult the source diff or tests when needed to recover missing reproduction details or intended behavior. Reading a proposal is allowed; it does not make that proposal the specification.

Before editing, write a concise working problem statement covering:

- The user operation or input that triggers the problem, and its practical impact.
- Observed behavior and expected behavior, with a concrete before/after example where possible.
- The relevant repository or Git invariant, supported by reproduction or reference evidence.
- Acceptance criteria expressed as observable behavior, and any material scope limits.

Separate established facts from the source author's diagnosis or proposed mechanism. Resolve uncertainty using the current code, tests, linked reports, and Git evidence. If the PR bundles unrelated changes, identify the underlying problem this replacement addresses and say what remains outside its scope. Do not claim to supersede the entire PR when only part is covered. Ask only when ambiguity changes the required behavior and cannot be resolved from evidence.

## Establish the Relationship to Git

Always explain what Git concept, operation, format, or behavior the problem affects. Distinguish a Git compatibility requirement from a repository-specific API, performance, or user-experience choice; being hosted on GitHub is not itself a relationship to Git.

For Git-related behavior, inspect `/Users/byron/dev/github.com/git/git` as required by `issue-full-auto`. Record the relevant Git version or commit, command and output, test, documentation, or source reference. When running a Git binary for comparison, record its version separately from the reference checkout's revision. Prefer a small reproduction against Git when that settles the expected behavior. State intentional deviations or unsupported comparisons explicitly rather than claiming compatibility without evidence.

Carry this evidence into the regression test, commit message, and PR explanation where relevant. Preserve the shared restrictions on copying protected expression from Git's C source into `grit-lib`; use behavior and algorithms as references and implement idiomatically. If the issue has no direct Git semantics, say so briefly and explain its actual effect on the surrounding Git tooling without inventing a comparison.

## Solve Independently

1. Derive the regression test from the problem statement and observed behavior. Run it before the fix and establish that it fails for the intended reason on the prepared baseline, independently of the source PR's code. For new functionality, the test should demonstrate the missing behavior.
2. Implement the smallest coherent solution using the target repository's existing patterns. Do not checkout, merge, cherry-pick, apply, or copy the source PR's implementation or tests as the replacement. Independently written code may naturally use the same necessary interface or algorithm; independence does not require gratuitous differences.
3. Validate the acceptance criteria, relevant edge cases, and any claimed Git compatibility. Run the focused regression and proportionate repository-standard checks. Address the actual root cause, not merely a failing assertion.
4. Commit and review using `issue-full-auto`, including Tix rules where applicable. Explain the underlying issue, reproduction, rationale, validation, and Git baseline in the commit message. Reference the source PR as provenance in the body. Use an issue-number title suffix only for a real linked issue being fixed, never for the source PR number merely because it has a number.

## Publish the Replacement

Follow the shared explicit push and PR creation procedure against the verified target repository and base, from the recorded prepared branch. Check for an existing replacement on that branch before creating one, so resuming does not produce duplicates. Title the PR for the user-visible problem and resulting behavior.

Use `issue-full-auto`'s exact `PR_HEADER`, including the Byron-only Tasks section, horizontal rule, model disclosure, and “Created by Codex on behalf of Byron” text. Below the header, replace its issue/advisory/plain-text reporting sections with:

- **Supersedes:** Link the source PR using its full URL and say this is an independent solution to the underlying problem. If scope is partial, name the part superseded and what remains. Credit the source PR and author for the original report or investigation as supported by the evidence; do not imply their endorsement.
- **Problem:** Lead with the trigger, observed behavior, expected behavior, and user impact. Explain the issue in plain language, define necessary Git terms, and include a compact example when useful. The reader should not need the original PR or this conversation to understand the defect.
- **Relationship to Git:** Explain the affected Git operation, behavior, or format and the supporting baseline/reference. State whether the change restores compatibility, deliberately differs, or addresses a project-specific concern around Git.
- **Solution:** Explain how the independent implementation fixes the cause and any meaningful scope difference from the source PR. Do not manufacture criticism of the original approach or claim superiority without evidence.
- **Validation:** Summarize the regression's failure before the fix and success afterward, relevant checks, Git comparisons, and remaining limits.

Keep the replacement description easy to scan: leave the problem, expected outcome, superseded PR link, Git relationship, short solution/validation summaries, and essential caveats visible. Put lengthy reproduction steps, logs, code references, Git baseline evidence, and implementation details in a GitHub fold below that summary:

```markdown
<details>
<summary>Reproduction, Git evidence, and validation details</summary>

Supporting Markdown and fenced command/output blocks go here.

</details>
```

Omit the `open` attribute so the fold starts collapsed, keep blank lines around its inner Markdown, and avoid empty or nested folds. Keep the required header and Byron-only Tasks section outside folds. Preserve this formatting during CI/review updates. This applies to the replacement description; the source PR remains read-only.

Do not paste the source PR body as a substitute for explaining the problem. Use `Fixes` only for real linked issues fully resolved by the replacement, and `Refs` for partial issue work. Refer to the source PR with `Supersedes <URL>`, not an issue-closing keyword. Keep private or embargoed source information within its authorized audience, following the shared disclosure rules.

After creating the replacement, read and invoke [pr-full-auto](../pr-full-auto/SKILL.md) on the **replacement URL**, never the source URL. Carry forward the source's read-only status, supersession/problem/Git explanation, protected Tasks section, commit-review requirements, and explicit `HEAD:refs/heads/<prepared-branch>` push procedure without setting upstream. These requirements continue to apply during CI and review fixes, including PR-body edits.

## Stop and Completion

Apply the shared stop conditions. Also stop when the source PR cannot be resolved/read, its intended behavior remains materially ambiguous, the branch includes the source implementation, or the prepared push would mutate the source PR. Report the concrete blocker and the smallest next step; do not invent missing context or silently change worktrees.

Completion requires an independently implemented and validated replacement PR that links the superseded PR, clearly states the underlying issue and Git relationship, and completes the shared commit-review and `pr-full-auto` follow-up criteria. Report the replacement URL, source URL, work branch, commits, validation, and remaining risks. State when this PR workflow is finished; later prompts default to local work under the shared lifetime rule.
