# Measure a real GPUI update

Use the same release settings for both revisions. Choose one observable target per action before capturing, for example changed text in the open diff or a replaced name in the file list. The list can update before its diff finishes. For external writes, `perf` can report settled before the watcher even fires. The scripted `film` clock is for deterministic motion. Neither supplies elapsed time from a disk edit to its visible result.

## Capture

Use an offline fixture approved for this purpose. A fast way to use a large local repository is to initialize an empty Git repository in a fresh temporary directory, set its objects/info/alternates to the absolute source object store, and switch to a new local branch at the desired SHA. This borrows objects without registering a worktree in the source. Keep the source reachable throughout, disable user/system Git configuration in the fixture and verify the clean status, tracked count and SHA. Avoid network access and real remote registration.

From a scratch source snapshot of each build run `python3 "$SKILL/scripts/instrument.py" "$SNAPSHOT"` once. It inserts the accompanying Rust match arm in the dev-script module. Inspect changed upstream APIs if the insertion point no longer matches. Use a private CARGO_TARGET_DIR for each revision to avoid replacing the user's release binary. Build and run via the repository's drive.sh. Keep working data, settings and warmup comparable. Run the builds in turns without other builds or encoders competing. Select a paired playback round in advance and report all samples.

The new driver command is `record OUT MS FPS INPUT`. Use a fresh output directory with an existing parent and no spaces. For example, after adding a disposable project and opening Uncommitted changes, issue:

```text
record /tmp/example/before1/add 3000 60 sh echo hello > /tmp/example/fixture/Notes.md
```

The recorder saves the prior frame as 0.png. It dispatches one regular driver input using a monotonic clock, runs real UI frames and reads back the offscreen window. After capture it writes each newly changed frame and a CSV mapping every sample to a PNG. Timestamps are microseconds since dispatch, measured after drawing and again after readback. The first includes input time (including shell startup for sh). It excludes physical display latency. Capture can affect performance. Check sample gaps and the frame immediately preceding the match. Keep takes short since up to 160 distinct full-resolution frames are buffered per take. Use a fresh run after any failed command. The driver can exit successfully with script errors.

## Edit

Keep the original captures in edit/before1/add, edit/after1/add, and so on. Inspect the actual target image and its preceding states on both sides. Select a tight, stable, unambiguous rectangle in native PNG coordinates, excluding badges or other delayed changes. Pick a verified final image as target. The renderer checks that its RGB pixels differ at the start, match by the end of every take, and stay matched after the first hit. If visibility or target coordinates differ between revisions, adapt detection explicitly, verify by eye and document the endpoint. Verify the resulting file state on disk too.

This example assumes a 940 × 580 window on a 2× display. Use this plan with [the renderer](render.md), replacing the example revision labels with the measured builds’ Change-Ids and adjusting every coordinate to the footage. Use up to four actions per summary. The lead is an introductory hold in seconds. Playback then follows the captured timestamps at 1×. Extra time holds the result. Preserve enough time for the slower side. The summary uses all rounds. The timers in the clip show only the selected pair.

```json
{
  "name":"webkit","fps":60,"rounds":3,"play":2,
  "revisions":["Stack base","xwkrtqo"],
  "context":"WebKit   /   417,002 tracked files   /   Release builds",
  "panel":[940,580],
  "scenes":[{
    "id":"add","short":"Create a file","title":"Create Notes.md",
    "duration":5,"lead":1.25,"preview":2.1,
    "caption":"The timer stops when Notes.md appears in the file list.",
    "roi":[676,421,904,463],"target":"before1/add/3.png",
    "highlight":[310,206,530,236]
  }],
  "summary":{"duration":5,"caption":"Measured from command start to the first frame showing the change."}
}
```

For reconstructed timing use the editorial mode with the mode label “Reconstruction from measured times”, supply the measurements and explain exactly how the delays were chosen. Never present estimated or retimed sequences as real-time capture.
