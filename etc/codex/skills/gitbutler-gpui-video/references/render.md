# Render plan

Run from the GitButler root so the renderer can load Inter, Geist Mono and the GitButler release icon. Use the absolute skill directory as SKILL. Run from another directory with `--repo /path/to/gitbutler`. Output goes one level above the plan file. Use a fresh output directory or expect same-named exports to be replaced.

```sh
uv run "$SKILL/scripts/render.py" "$OUT/edit/plan.json" --preview
uv run "$SKILL/scripts/render.py" "$OUT/edit/plan.json"
```

The preview exports a PNG per scene, SRT and any measurements. The full command also writes the captioned MP4 and a matching -clean.mp4. Each scene has one short caption. Keep title and subtitle within the width checks. Paths in the plan are relative to its directory. A global optional crop is [left, top, right, bottom] in actual PNG pixels. Panels are padded to 902 × 600. Use a crop near that ratio so text stays large. Highlight coordinates are local to each output panel, including padding.

## Editorial example

Capture the states in order with the same driver script on both builds. Each pair below selects a PNG at a scene-relative second. Start each side at zero. The optional highlight entries give start and end seconds followed by the four rectangle edges. A scene's preview time defaults to 60% of its duration.

```json
{
  "name":"split", "fps":30,
  "context":"Uncommitted changes", "revisions":["20d584a375","0116c6ac2d"],
  "scenes":[{
    "title":"Discarding the last change", "duration":5,
    "caption":"The graph now stays open when the last edit disappears.",
    "before":[[0,"before/start.png"],[1,"before/discard.png"],[2,"before/settled.png"]],
    "after":[[0,"after/start.png"],[1,"after/discard.png"],[2,"after/settled.png"]],
    "highlights":{"after":[[2.2,4.8,346,300,839,562]]}
  }]
}
```

For a time-based comparison use the format in [timed capture](timing.md). Keep `timing.py` next to `render.py` when bundling the edit. The script uses inline Python dependencies via uv. Running the saved plan inside the matching GitButler checkout avoids copying its licensed assets into the kit.
