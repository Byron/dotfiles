---
name: gitbutler-gpui-video
description: Create captioned before-and-after videos, voice-over kits and measured UI latency comparisons for GitButler’s GPUI client from actual builds of a commit stack.
---

# GitButler GPUI video

Start with the repository's `gpui-screenshots` skill. Use its offscreen `crates/but-gpui/scripts/drive.sh` and disposable app data. This skill adds a capture and editing workflow.

## Pick the story

- Identify the requested base and tip, any working tree changes and local dependencies. Use isolated source snapshots, preserving relative paths to sibling repositories. Keep each release target separate from normal builds. Save exact revisions with the edit.
- Map visible changes to user actions. Show the simplest interaction that distinguishes each version, with matching starting state, identical logical size, scale, theme and input. One clip can cover several actions. Leave invisible refactors out of a user-facing reel.
- Use a disposable offline fixture with no remote. For a large local repo, make an independent checkout at the requested commit with its own index, refs and app state. Avoid modifying the source checkout. Put a failing but-mesh shim first on PATH. Keep personal details, remote URLs, unrelated edits and notifications out of the frame.
- For a behavior change, use scripted `shot` captures and edited holds. For speed claims or actual video, read [timed capture](references/timing.md) first. Preserve the real time between dispatch and update. Label any reconstruction or slow motion in the video and state its evidence.

## Write the chapters

Read the subject, the author's message before `<!-- agent -->` and the diff for each change. Use the author's reasoning to identify the behavior and why it matters. Check it against the captured result. When the message gives no rationale, use a benefit supported by the footage.

1. Lead with the user-visible outcome in a two-line headline. Put the concrete action in smaller text below it. Check whether the headline still holds if you swap the example file, setting or pane for another supported one. For example, **Your split layout stays in place** describes what happens when the worktree becomes clean. Graph is just one pane the user can pin. Show both panes in the illustration and the comparison. Use the same outcome in the comparison footer.
2. Cue the input with a blue ACTION banner, progress underline and matching outlines. Zoom together when a close-up helps. Keep enough context to see what changed.
3. Show the observed result in mint for 2.5 seconds. At the end of the underline, replace it in place with a quieter violet `[VALUE]: MOTIVATION` line for 3.5 seconds. Use a smaller font. Pick a specific category such as UX, Workflow, Reliability or Performance and explain the practical benefit. Give each attention-grabbing transition new information.

Use GPUI's seven-character Change-Id prefixes on the cards and Before/After panels. Read the raw `change-id` header with `git cat-file commit REV`. Use “Stack base” for a starting revision without one. For other missing IDs use a descriptive label and record the mapping. Preserve full Change-Ids, capture SHAs and any equivalent revisions in the kit. Verify tree equality before reusing captures across rewrites.

## Produce the edit

Follow [the render plan](references/render.md). The bundled renderer defaults to 3840 × 2160 side-by-side H.264 videos using GitButler's own fonts and icon. Keep the warm Before and mint After labels and generous subtitle area. Use chapter cards for edited behavior comparisons. Preserve the measured playback and summary format for timed comparisons.

Export a captioned MP4 plus a silent copy without subtitles and a matching UTF-8 SRT for voice-over. Keep illustrated cards, action cues and highlights in both exports. The SRT carries the result and motivation at their exact transitions. Keep an edit kit with original captures, scripts, plan, revisions, timing data if relevant and concise replay notes. Use a dedicated output directory, for example `target/gpui-videos/<story>/edit/`. Tell the user that Cargo clean can remove outputs there. Avoid tracked product edits for video work.

Capture at native 2× or higher and render at 4K. Keep the normal view at native resolution where possible. Zoom in when it clarifies an action. Sample each close-up from the original full-resolution capture and draw the overlays at output resolution.

Decode both videos. Verify the encoded 3840 × 2160 dimensions and inspect text at native size. Check duration, frame count, timing, text, emphasis and readability at playback size. Inspect the frame before and after each banner switch. Check single-line fit and confirm the clean copy omits both subtitle phases. Inspect intermediate states as well as outcomes. Compare them with driver logs and the repository result. Provide links to the finished files, the basis for any numbers, and any limits on the comparison.
