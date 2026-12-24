# StarFront handover (as of v1.34, 24 Dec 2026)

Read `CLAUDE.md` first: workflow (push to `main`, bump the version by 0.01 in `scripts/game_data.gd` and
`project.godot`, `CHANGELOG.md`, `scripts/whats_new.gd`), test commands and code notes. Every push rebuilds the
web build, the Windows exe and the Android apk (GitHub release `latest-build`). No Warhammer names or designs.

## Done recently (v1.09 to v1.22)
- **Ray-traced sprites**: vehicles and infantry are 3D models in Python (`tools/sprites/`), ray traced from
  above by `tracer.c` into colour, normal-map and height images. Bake: `python3 tools/sprites/bake.py [name|vehicles|infantry] [--quick]`.
- **Sun shadows** cast from the height images (`scripts/sun_shadow.gdshader`); a switch in Options.
- **Infantry look**:
  - Sworn armour redesigned (realistic plates).
  - Realistic guns and swords.
  - Heavy guns stand on tripods apart from the gunner when set up, and are carried on the shoulder otherwise.
  - Proper lying-down images for every kind (legs baked in, elbows out, weapon held well forward); corpses use them.
  - Mortars are baked models: carried on the shoulder with the baseplate on the back, or set up on baseplate and bipod.
  - The Pyre Warden's pilot light is dimmer.
- **Performance (v1.22)**:
  - Roofs are baked into one image each: with the whole map in view, ~730 draw calls instead of ~4,600, and
    ~34k triangles instead of ~210k.
  - Sun shadows search only as far as the caster is tall.
  - The spacing check uses a grid and runs every other frame.
  - "Performance readout" in Options (also `--perf-hud`).
  - Test aids: `--log-draws`, `--live-roofs`, `--hide-patches`, `--hide-particles`, `--gallery-packed`.

- **Airstrikes (v1.24)**: share one moving light and one glow per side instead of a light per blast; roofs repaint once
  the blasts stop; strike shaders are warmed up while the battle loads (`Support._warm_up`); the molten scar is a baked
  strip plus a glow shader. It burns men on it for 20 s, and everyone routes round it (`Support._burn`, `BattleMap.hot`).
  The bombardment follows the drawn path, bends and all (v1.32, `StrikePath`).
- **Combined update (v1.32)**: also the after-battle summary, new close combat sounds, wheeled steering, deadlier close-range fire, wind-blown
  smoke, tanks picking their own gun setting, sponson guns and trench fighting. Balance with it all in: 60 battles, Legion 29, Sworn 31, but the
  Sworn won 12 of 15 on the foundry (and 14 of 20 there just before the sponsons): worth evening up.

- **Goliath (v1.33)**: the Legion's super-heavy transport, with breaking parts, a shield, firing ports and driving through buildings, all built to be
  reused; see "Giants" in `CLAUDE.md`. Still to come: giants for the Sworn, picking a part to aim at, track repair in the field, sheltering behind the
  hull. It isn't balanced: meant to be formidable until the Sworn have an answer.

- **Cinder Ridge (v1.30)**: a hilly map with trenches, bunkers and wire (`scripts/ridge_map.gd`); see "Hills" in `CLAUDE.md`.

## Key findings
- In GL Compatibility only rectangles batch: every circle, thick line or polygon is its own draw call, so
  detailed static drawing should be baked into images.
- Explosion and fire lights with wall shadows roughly double draw calls while they're lit (wall shadows are off
  on phones by default, on for PC).
- Don't create or free viewports mid-battle (Android drivers crashed on it); use one reused viewport made when
  the map is ready, as the roof and patch kits do.
- The cloud machine renders in software, so its frame times are much worse than real hardware: compare runs
  against each other, not with real devices.

## Waiting on / next steps
1. **Phone readout**: the owner is to play a big firefight on the phone with the Performance readout on and send
   a screenshot, to pick the next bottleneck.
2. **Remaining optimisation ideas**:
   - Don't redraw soldiers who are off-screen.
   - Fewer or cheaper short-lived lights in big fights.
   - Possibly a single sprite atlas so men batch together.
   - The spotting check is still compare-everyone, every 0.25 s.
3. **Realism plan, still to do**:
   - A colour and detail pass on all models (grime, stowage, panel lines, muted colours).
   - A battlefield colour-grade shader, with a phone toggle.
4. **Optional**: soften the sharply bent far arm on some lying men.
