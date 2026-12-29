# 🧊 Building a 3D insert scene for a new kind of product

Only on Fix's order. Using a scene that exists: `insert3d.md`. Work in the repo clone
(`/opt/data/centralized-nas-container-management/hermes-agent/skills/shopee-clip/`), not in the live copy.

Which kind next, with its steps and number: `scenefit.py survey` (rank = how often it comes, not what it sells). A finished scene leaves that list by itself, because
`insert3d.scene_of` is asked first.

## Order of work
1. `git pull --ff-only`, `sync.sh --pull` BEFORE the first edit: a later `--pull` copies the live docs over yours, and your scene is gone from `insert3d.md` without a word
   (`grep -c <scene>` in the docs before the commit). Test and sync rules: `reference-clip-and-skill-change.md`. Register the order (`intake`, `photo`, `size`) and send Fix one status line first: the scene and its
   tests take a while and he sees nothing of it.
2. **Decide the facts before drawing.** One needed number that titles print (`need`; titles rarely print any = `()`, the scene stands without one and shows it when printed: `watch`), at most two steps, each step one spoken phrase. What a
   listing does not say (chip count, brand logo, inner layout) is drawn neutral and never named.
3. **`assets/insert3d/<scene>.js`**: start from the nearest scene (`ssd.js` board + chips, `psu.js` shell + fan). `build(kit, spec)` returns
   `render(t)`; everything is a function of `t` alone, because a killed render resumes in the middle.
4. **`scripts/insert3d.py`, every place a scene is named:** title regex + a NOT_ regex, `scene_of`, `SCENES`, `THEME`, `FITS`, `facts_from`,
   `board_line`, `ASKS` (own key when the unit reads differently, e.g. `vram_gb` against `gb`), `claims`, `shape_problem`, `scene_steps`,
   `window` optional steps, `texts_of`, `scene_spec`, the sound cue in `mux`.
5. **Tests** (`test_insert3d.py`): titles that fit, titles that only name the product (PC set, notebook, bracket, cable, spare part), two sizes,
   wrong facts, `test_every_scene_is_wired`, the asset list. An old `None` case may now rightly be the new scene. Run `scene_of` over all
   products of `clip-log.jsonl` as well: no old product may change scene. The `scenefit.py` row of this kind needs another key and name for what is left of it
   (a kind may not be called like a scene), with its tests.
6. **Docs:** `insert3d.md` (table, voice example, facts), the 🧊 line in `product-mode.md` and `presenter-post.md`, `kit.js` comment, `.notes`.
7. Full tests, commit, push, `sync.sh`, and only then `board --check`: the live copy has to know the scene to offer its 🧊 line.

## Stills instead of a full render
`node insert3d_render.mjs <chrome> ../assets/insert3d ../../gameplay-clips/fonts spec.json <dir> 0.1,1.6,2.8,4.8` draws only those seconds, in a few
seconds (`<chrome>` = `insert3d.chrome()`). Existing frames are skipped, so after each edit
run it with `--fresh`: it takes its own frames out of `<dir>` first. Never `rm -rf` the dir: that asks Fix for a button (wd-passport-2tb 12-25, 5 hours). The text layout gate runs on stills too.

The theme's `hot` colour tints glowing parts (blue theme = blue coils): a pixel check for copper finds nothing on a good frame.
One full render before the sync: `insert3d.render(<dir>, <spec>, 230)`.

**The vision gate allows few re-reads.** Put all variants (part counts, colours, longest name) and all key moments on ONE sheet before the
first read, and ask about margins, hidden parts and labels literally. A variant nobody looked at is reported to Fix as not looked at.

## Geometry that costs a rerun
- **The bundled `three.min.js` ships a fixed set of constructors** — Box, Buffer, Circle, Cylinder, Extrude, Plane, Ring,
  RoundedBox, Torus, Tube (`grep -oE '[A-Za-z]+Geometry' assets/insert3d/three.min.js`). A `SphereGeometry` or any other
  constructor outside it throws `X is not a constructor` at `renderAt` and the run produces ZERO frames, which reads like a
  broken renderer rather than a missing constructor: for a ball use `RoundedBoxGeometry(d, d, d, 2, d / 2)`. Check the
  constructor exists in that grep BEFORE writing it into a scene.
- The frame is narrow: visible half-width ≈ 0.167 × camera distance, about 144 px per unit at distance 15. A 4.4-unit product turned ~0.45 rad
  needs distance ~15. Work this out before the first still.
- Lift a part in WORLD space (its own group in the scene, yaw copied from the body). Moved along the body's own z it slides out sideways once
  the body is turned.
- Lifted part above, opened body below: aim the camera between them, so that the part clears the title (y < 330) and the body stays above
  the subtitle band where possible.
- Labels are clamped to y 336-640: place them beside the part they name, then check on the still that none covers it.
- A long product name does not fit the big title line: move its prefix to the small line above.
