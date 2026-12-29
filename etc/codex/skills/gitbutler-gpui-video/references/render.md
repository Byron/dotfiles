# Render plan

Run from the GitButler root so the renderer can load Inter, Geist Mono and the GitButler release icon. Use the absolute skill directory as SKILL. Run from another directory with `--repo /path/to/gitbutler`. Output goes one level above the plan file. Use a fresh output directory or expect same-named exports to be replaced.

```sh
uv run "$SKILL/scripts/render.py" "$OUT/edit/plan.json" --preview
uv run "$SKILL/scripts/render.py" "$OUT/edit/plan.json"
```

Preview exports a still per scene, the SRT and any measurements. Chapter previews also show the card, each action, result and benefit. The full command also writes the captioned MP4 and a matching -clean.mp4. Keep title and subtitle within the width checks. Paths in the plan are relative to its directory. A global optional crop is [left, top, right, bottom] in actual PNG pixels. The default 2× render encodes 3840 × 2160 pixels. The default panel is 902 × 600 logical points. Set `"panel":[940,580]` to show 1880 × 1160 window images pixel for pixel. The maximum panel is 940 × 600 points. The renderer pads mismatched aspect ratios and guards against accidental enlargement. Highlights use logical points relative to the panel including padding. Measurement rectangles use absolute source pixels.

For stills use `shot PATH 0 0 WIDTH HEIGHT` with the whole logical window on a 2× display. Plain `shot PATH` produces one pixel per point. Check the PNG dimensions before selecting crops. For a deliberate close-up set `"zoom":true` alongside `"crop"` in the plan. This permits enlargement from a full-resolution source. Use `zoomTo` for an animated close-up of the same area on both sides. The renderer samples the original PNG each frame.

## Default editorial plan

Use a three-second illustrated card and a ten-second comparison per chapter. Write the two headline lines as one sentence about the behavior, then describe the demonstration in `deck`. Supply paired display labels per scene or once in the plan. Replace the sample IDs and coordinates with those of your captures.

```json
{
  "name":"split", "fps":24, "intro":3, "resultHighlight":2.5,
  "scenes":[{
    "title":"01   Your split layout stays in place",
    "headline":["Your split layout","stays in place"],
    "deck":"Restore the last uncommitted change.",
    "illustration":"split",
    "revisions":["mrvmrsk","nuwsokk"],
    "setup":"Uncommitted changes   /   Split view",
    "duration":10, "preview":7.5,
    "before":[[0,"split-before/start.png"],[4,"split-before/clean.png"]],
    "after":[[0,"split-after/start.png"],[4,"split-after/clean.png"]],
    "actions":[[1.5,4,"Run  git restore page.toml",[315,204,541,244]]],
    "result":4,
    "caption":"Both panes stay open when the worktree is clean.",
    "highlights":{"after":[[4.25,5.25,13,89,284,132],[5.25,10,294,45,898,570]]},
    "category":"Workflow",
    "motivation":"You can start the next edit without rebuilding your layout."
  }]
}
```

- Choose an animated illustration by meaning. Use `split` for a split surviving a clean worktree, `toggle` with a short `setting` such as `Single File Diff` for a live switch, or the default `comparison` for a generic before/after. Adapt the illustration in an edit-local copy when the story calls for one.
- All scene times exclude the card. Start each side at zero using pairs of seconds and PNG paths. Each action has a start, end, imperative label and rectangle or `null`. The underline ends at the input and the outline appears after half a second. Order multiple actions without overlap. Place the corresponding screenshot at the input time. Each highlight has start and end seconds followed by left, top, right and bottom.
- For example, set `"zoom":true` in the plan and `"zoomTo":[0.75,1.5,300,100,902,500]` in a scene. The target uses logical points in the initial panel. Start with a source or crop matching the panel aspect ratio. Position outlines in the displayed panel after the move. Avoid static outlines during the move.
- `result` starts the mint caption. Override `intro` or `resultHighlight` per plan or scene. The benefit lasts for `duration - result - resultHighlight`. Extend the duration for longer copy. Keep both phrases on one line. In this example the SRT cues cover 7–9.5 and 9.5–13 seconds. Keep both overlays out of the clean export.
- Check the cards and every preview, then decode both exports. Inspect the last mint frame, first violet frame and corresponding clean frames. Compare with the SRT and confirm that the chapter labels match the revision map. Older plans with `context` and no `headline` retain their single-caption format.

For a time-based comparison use the format in [timed capture](timing.md). Keep `timing.py` next to `render.py` when bundling the edit. The script uses inline Python dependencies via uv. Running the saved plan inside the matching GitButler checkout avoids copying its licensed assets into the kit.
