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

## Produce the edit

Follow [the render plan](references/render.md). The bundled renderer makes 1080p side-by-side H.264 videos using GitButler's own fonts and icon. Keep the warm Before and mint After labels, paired commit IDs and generous subtitle area. Prefer close crops, short action titles and visual emphasis on the relevant change. Keep the same scale on both sides. Add pointers, camera moves or other accents in an edit-local copy when they help explain an interaction.

Export a captioned MP4 plus a silent copy without subtitles and a matching UTF-8 SRT for voice-over. Keep an edit kit with original captures, scripts, plan, revisions, timing data if relevant and concise replay notes. Use a dedicated output directory, for example `target/gpui-videos/<story>/edit/`. Tell the user that Cargo clean can remove outputs there. Avoid tracked product edits for video work.

Decode both videos. Check duration, frame count, timing, text, emphasis and readability at playback size. Inspect intermediate states as well as outcomes. Compare them with driver logs and the repository result. Provide links to the finished files, the basis for any numbers, and any limits on the comparison.
