# StarFront

A real-time squad tactics game (Close Combat style) in an original grimdark gothic sci-fi
setting, made with Godot 4 (4.3+, GL Compatibility renderer, GDScript). See `README.md` for the
layout and `docs/STYLE_GUIDE.md` for the setting. `HANDOVER.md` has where the work stands and what is next.

## Workflow
- Commit and push straight to `main`. The owner pulls and runs it in the Godot editor on their PC.
- Every change to the game bumps the version by 0.01: `VERSION` in `scripts/game_data.gd` and
  `config/version` in `project.godot`. Add an entry at the top of `CHANGELOG.md` (version, date,
  what changed in plain words).
- When a change is something a player would notice, also update the short running summary in
  `scripts/whats_new.gd` (shown by clicking the version on the title screen): one concise line per
  feature, newest first, no version numbers except a heading for each whole version (1.0, 2.0 ...).
- The setting must stay original: no Warhammer 40,000 (Games Workshop) names, factions, symbols or
  designs. Keep the gothic grimdark feel, but with our own names and looks.

## Code
- Scenes are built in code from `scenes/main.tscn` -> `scripts/main.gd`, so there is little to edit in
  the editor. Classes use `class_name`. Map units: 1 cell = 16 px.
- Soldiers, vehicles and the things on the map are baked from 3D models in Python (see Sprites below); the rest is drawn with `_draw()`.
- How the map gets its look: `MapPainter` paints the colours and `HeightPainter` (the same code with `relief` on) paints how high
  everything stands, each with a cell of margin; `scripts/map_compose.gdshader` puts them together with sun shadows, shaded corners
  and slopes. `Roofs` does the same for each roof. So anything new must be drawn in both: use `_sprite`, `_slab`, `_stain` and the
  other helpers, which do it, or check `relief`. Heights are map units (`MapPainter.height`, up to about 15; walls 11).
  The bare ground is `scripts/ground.gdshader`, blending the pictures from `python3 tools/make_ground.py [preview.png]`
  (needs numpy, scipy, pillow; also makes the roofing) by a cover map from `MapView._make_ground`.
  Props are `python3 tools/sprites/bake.py scenery` (`tools/sprites/scenery.py`, seconds): it packs `sprites/scenery.png` and
  `scenery_h.png` (heights) and writes `scripts/scenery.gd` (where each is). Don't edit that file by hand.
- Hills (`map_type` "ridge", built by `scripts/ridge_map.gd`): `BattleMap.zs` is the height of each cell in map units (walls 11, 4.4 to
  the metre), read with `ground_z(p)`; `hilly` is false on flat maps and every height rule checks it. Sight (`_los_over`) and shells
  (`first_obstacle`, with `aim` when the shot carries past its target) run from `EYE` above the ground; thrown things use `first_wall`. The
  advantage is `high_ground(from, to)`, used in `resolve_shot`, `cover_vs` and spotting; `slope_mult` slows climbing. Hillsides are shaded by
  `hills()` in `map_compose.gdshader` and coloured in the Cover view by `height_view.gdshader`. Tracks (`track_mask`) must stay clear: they are the
  only way through the trenches for vehicles. That map has no chapel (`chapel` is an empty rectangle off the map): use `objective_rect`.
- The map is painted by `MapPainter` into 20x20-cell tiles at 2x resolution (`MapView`), repainted when
  `BattleMap.cells_changed` fires. Painting must stay deterministic per cell (hash-seeded), so a
  repaint only changes what was destroyed. Damage repaints 5x5-cell patches laid over the tiles,
  painted in one set of viewports made when the map is ready (`_make_patch_kit`) and copied into images.
  Don't make or free viewports mid-battle: Android graphics drivers crashed on that. Nothing is painted in headless runs.

## Web version
- `.github/workflows/web.yml` exports the web build (`export_presets.cfg`, preset "Web", no threads,
  so it runs on GitHub Pages without special headers) and deploys it to Pages on every push to main.
- `.github/workflows/native.yml` exports Windows (preset "Windows Desktop", one .exe with the pack
  embedded) and Android (preset "Android", prebuilt template, arm64, signed with a key kept in the
  Actions cache) on every push, and replaces the GitHub release `latest-build` with them. Android needs
  `textures/vram_compression/import_etc2_astc` on in project.godot.
- Performance: `--test-mass` (with `--autotest`, under xvfb to include drawing) orders every squad across
  the map at once and prints the frame times, the time spent drawing soldiers and redraws per second.
  In the web build, `?massdemo` does the same in the browser console; `alwaysdraw` redraws every soldier
  every frame (the old way) for comparison.
- Touch controls switch on with a touch screen (or `--touch`); on phones the UI is laid out for a
  screen about 620 points tall. Emulated mouse events from touches are ignored in `main.gd`.
- To test the web build here: download `Godot_v4.3-stable_export_templates.tpz` (resume with
  `curl -C -` if the connection drops), put `templates/web_nothreads_release.zip` and `version.txt` in
  `~/.local/share/godot/export_templates/4.3.stable/`, export, serve `build/web`, and drive it with
  `tools/web_touch_test.js` (Playwright, emulated Pixel 7 sideways). Give it `'?bake=0'` as the second argument for menu tests.
- Any menu that could outgrow the screen puts its middle in a `MenuScroll` (title above, buttons below).

## Testing (in a cloud session)
- Get Godot: download `Godot_v4.3-stable_linux.x86_64.zip` from the godotengine/godot GitHub releases.
- Check scripts: `godot --headless --import`, then run the game headless.
- `GODOT=path/to/godot tools/autotest.sh [first_seed] [count]` plays computer-vs-computer battles
  (~10 s each) and prints the winner, shots, hits, dead and fled per side, and any script errors.
- Screenshots: `xvfb-run -a -s "-screen 0 1600x900x24" godot --rendering-driver opengl3 --fixed-fps 20 -- --autotest --seed=3 --shot=out.png --shot-time=40 --shot-zoom=2`
  (centres on the fighting at the given battle time). Add `--shot-vehicles` to centre on a vehicle,
  `--shot-tank` for a tank, `--shot-team=0|1` to pick a side, `--shot-at=x,y` for a map position,
  `--shot-wall` for the last wall to fall. `--demo-damage` shells the chapel's west wall at the start
  (to see every damage stage); `--log-walls` prints where walls fall. Rendering under xvfb is software,
  so a full battle there takes a minute or two.
- Performance: `--perf` prints the slowest frame every 40 frames (and how long each repair patch takes
  to paint and to copy into images); `--perf-blast` fires three tank shells into a wall once the map is drawn (`--perf-open`: open ground).
- Sounds are generated by `python3 tools/make_sounds.py` (needs numpy) into `sounds/`; `scripts/sfx.gd` plays
  them (one sound per weapon burst, the weapon -> sound table is `Sfx.WEAPON_SOUND`).
- Voice lines: `python3 tools/make_voices.py` (needs `pip install piper-tts` and the Piper voice
  en_GB-alan-medium, see the top of the script); `Sfx.voice()` plays acknowledgements. `--side=sworn
  --test-voice` (with `--autotest`, under xvfb) checks a move and a target order each get a reply.
- Legion voices: `python3 tools/make_legion_voices.py` (needs `pip install kokoro-onnx piper-tts numpy scipy` and the Kokoro model
  files, see the top of the script) makes `sounds/legion_*.wav`; the same
  `--test-voice` checks them on the Legion side (and that a tank's crew answers a move order). Pain sounds are synthesised (a glottal-pulse voice through formants).
- `--shot-melee` waits (after `--shot-time`) for a close fight and centres the screenshot on it;
  `--debug-assault` prints where the assault squads are and what they're doing every 10 s. Test
  results also print close-combat blows, melee kills and each assault squad's kills.
- `--test-grenades` (with `--autotest`) orders a smoke screen out of a squad's reach and prints whether
  it moved up, threw both grenades and blocked sight, then has a carrier (loaded with smoke) smoke a spot off to its side (it should turn and fire there). `--no-ai-grenades`: the computer throws none.
- `--test-tankgun` (with `--autotest`, headless is fine, `--side=legion|sworn`) stands enemies in front of the player's tank one lot at
  a time and prints whether its main gun setting is right each time, with and without the Gun button (`Vehicle._auto_mode`, `_keep_to_picked`).
- `--player-specials` (with `--autotest`) makes side 0 use its grenades by the player's rules (`Grenades._auto`, `Vehicle._auto_launch`
  with `ours`) instead of the computer's; `--autospecials=0` turns them off (side 0 should then throw none).
- `--shot-menu` / `--shot-whatsnew` (with `--shot=file.png`, under xvfb, no `--autotest`) save the
  title screen, without or with the "What's new" box open.
- `--shot-heavy` (with `--shot-team=0|1`) waits for a set-up heavy gun firing and centres on it. Test
  results print heavy gun kills and the share of time each side's heavy gun was set up.
- `--shot-flame` waits for a flamer's jet and centres on it (it may never come: the flamer is slow);
  `--demo-flame` (with `--shot-at=x,y`) fires a jet there every second, to look at the drawing. Test results also print men killed by
  their own side and kills by the Pyre Warden / Bastion Brother.
- `--gallery` (with `--autotest`, `--shot-at=1290,634 --shot-time=0.2 --shot-zoom=4.5 --shot-nohud`) lines up
  one of each kind of soldier above the chapel and pauses, to look at the soldier drawings (heavy guns set up);
  `--gallery-pose=prone|crouch` lays them all down or kneels them.
- Crawling (`scripts/crawl.gd`): a moving lying man's picture, shadow and outline are drawn on one shared bent grid (`Crawl.mesh_for`).
  Its joints (`_find_build`) must match the `prone` poses in `tools/sprites/infantry.py`; anything drawn on him in code goes through
  `Crawl.point`. `--demo-crawl` (with `--autotest --shot-at=1400,630 --shot-zoom=4 --shot-nohud` and `--write-movie`) films every kind crawling, lying still, getting up and running.
  Getting up (`Soldier.rise_t`: `Crawl.rise_mesh`, then the baked `_rise` and `_crouch` pictures) is for the drawing and his speed only: `posture` (how hard he is to hit) changes at once, and
  drawing code asks `drawn_posture()` instead.
- Swords (`scripts/swordplay.gd`): blows, parries, sway and flourishes are tables of poses (hand, blade angle, foreshortened length,
  body twist); `Soldier._draw_sword_arm` and `_draw_swung_blade` draw them on men standing or kneeling. It's for looks only and must use its own
  random numbers and never change the fight. The arm is `sprites/arm_*` (`bake.py arms`; lengths must match `Soldier.ARM_LENGTH`).
  `--demo-swords` (with `--autotest --seed=3 --shot-at=1330,640 --shot-zoom=6 --shot-nohud` and `--write-movie out.avi`) films them.
- `--test-restart` (under xvfb, no `--autotest`) starts a battle, restarts it from the battle menu and
  prints whether the same battlefield and side came back. `--shot-options` saves the title screen with
  the Options panel open. Options are saved in `user://settings.cfg` (the address / command line wins).
- `--phonetest` (or `?phonetest`) makes the game treat this machine as a phone (fewer lights, no shadows,
  one map tile at a time), to test the phone settings here.
- Test battles stop at 30 minutes (`battle_length` in autotest). Results end with a `KILLS {...}` line:
  kills by kind of killer (`/melee` for close combat), for seeing what drives casualties.
- `--shot-cover` turns on the Cover view for a screenshot; `--shot-pick` (with `--shot-squad=N`) selects
  that squad, to see its sight area, weapon range rings and unit card
  (`--shot-tag` also shows the first weapon's details on the card; `--shot-pace=run|down` presses Pace once / twice).
- `--shot-peek` waits for a man leaning right out round cover and firing, and centres on him. Test results
  print `peeks=[legion, sworn]`: how often men leaned out to shoot.
- `--shot-noroofs` hides the roofs for a screenshot, to see the buildings' furnishings.
- `--map=town|foundry|ridge` picks the battlefield type (otherwise the saved option, default town).
  `--demo-burn` sets alight the flammable cells near `--shot-at` (or the first park) and, 45 s later,
  prints how many are still burning and how many burnt away.
- `--trenches=1` turns on the trench lines option for a test.
- Wounds and hull points are floats (`Soldier.hp`; show them with `GameData.points`). Fire is damage over time: `Soldier.set_alight(dose, from)`
  adds wounds to come, taken in `_tick_burn` (`GameData.BURN_SHARE`, `BURN_LEAST`); a weapon's `burn` is its share of that.
  `--test-burn` (with `--autotest`, headless is fine) prints how long each kind burns and what it costs; `--gallery-burning` (with
  `--gallery`) shows men alight. Test results end with a BURNS line.
- `--shot-beam` waits until the Legion tank's lumen lance has been firing a few frames and centres on the
  beam; `--shot-tank --shot-team=0|1 --shot-zoom=5` for a close look at either tank.
- `--log-mem` prints graphics memory, object / node / resource counts and map patches every 30 s of battle time,
  to find what grows over a long battle (try with `--phonetest`).
- `--log-mem` also prints FRAME lines: draw calls, triangles, process time and the number of ground marks. `--hide-decals`,
  `--decals-unlit`, `--hide-roofs` switch parts off to see what they cost (use `--shot-zoom=0.5` to have the whole map in view).
- Draw calls: `--log-draws` puts the whole map in view and prints draw calls, triangles, lights lit, map patches and
  ground-mark chunks every 2 s (and the most common visible node kinds every 20 s). Roofs are baked into one image each
  (`Roofs._bake`, one reused viewport); `--live-roofs` draws them as shapes for comparison. `--hide-roofs`, `--hide-decals`,
  `--hide-patches`, `--hide-particles` switch parts off. In GL Compatibility only rectangles batch: every circle, thick
  line and polygon is its own draw call, so detailed static drawing should be baked into images.
  `--perf-hud` (or the Options switch "perfhud") shows the performance readout on screen.
- `--log-guns` prints each change of a tank's main gun setting (beam / pulse, AP / HE), each carrier launcher
  salvo (LAUNCH) and each barricade or sandbag cell a vehicle crashes through (BASH).
- Sponson guns ("sponson" in `GameData.VEHICLES`, `Vehicle._work_sponson`) cover only their own flank (`SPONSON_MID`, `SPONSON_ARC`) and aim relative to the
  hull (a gun can have its own "mid", "arc" and "rest"). `--test-sponsons` (with `--autotest`, headless is fine) checks which fire at a man at each angle; `--no-sponsons` leaves
  them off for balance runs; `--shot-sponson` (with `--shot-team=0|1`) waits for one firing and centres a screenshot on its tank.
- `--log-slots` prints, for each squad order, how good the best gun's firing spot is against the squad's average
  (`--no-gun-slots` turns off giving the best guns first pick, to compare).
- `--demo-vdamage` knocks every vehicle down to about a third of its hull a second in (to see the battle damage).
- `--lightfx=normal|strong|max` (or `?lightfx=`) sets the lighting strength for a test; `--shot-paused` pauses for a
  screenshot (your men's outlines show more strongly).
- `--log-lights` (with `--shot`) prints every light lit when the screenshot is taken (energy, radius, where).
- Forces: points and limits are `GameData.COSTS` (budget `BUDGET`); `--random-armies` (with `--autotest`) gives both
  sides a random force and prints them (ARMY lines); otherwise test battles use the standard forces. `--shot-army`
  (with `--shot=file.png`, no `--autotest`) saves the Muster screen; add `--shot-unit=N` to open the Nth unit's preview (`--side=sworn` for the Sworn).
  `--test-army-swipe` (under xvfb, no `--autotest`; add `--touch` for the phone layout) swipes the list with real input
  events and taps a unit, and prints whether the list scrolled and the preview changed only on the tap.
- `--prone` puts the Legion in the Down stance (for screenshots and balance runs); `--shot-squad=N` centres a
  screenshot on the player's Nth squad.
- AI: `AICommander` (lanes, fire and movement, flanking, support); `--ai-old=0|1|all` gives that side the old commander.
  Test results print `AI spread=[legion, sworn]` (how widely the infantry spread north-south on the way in, px) and
  `flank_share` (the share of shots fired from a flank).
- `--no-flank` / `--no-ai-flank` turn off flanking (and crossfire) / the computer's flanking moves, for
  balance comparisons. Balance needs ~48 battles per setting to see a real difference.
- Close-range fire (`GameData.CLOSE_*`, `main.closeness` / `close_vehicle` / `close_wound`): `--test-close` (with `--autotest`, headless,
  seconds) prints hits/wounds per 1000 shots by gun, stance and distance; `--no-close` turns it off for comparisons.
- Trenches: nobody lies down in one (`Soldier.in_trench`, set in `_update_posture`); `BattleMap.trench_cover` gives strong cover across it and
  half as much along it or from inside it, and `Soldier.trench_rear` (by which way he faces) cuts his cover and deepens wounds from behind.
  `--test-trench` (with `--autotest --map=ridge`, headless, seconds) prints the cover from each side and checks nobody lies down
  (it prints where they are, for a second run with `--shot=` and `--shot-at=`).
- `--test-follow` orders the player's squads to move every few seconds during a real battle and prints any
  soldier who didn't go, with his state.
- `--log-stuck` (with `--autotest`, `scripts/stuck_log.gd`) prints units that stand idle away from the objective (STUCK), men and vehicles
  who have somewhere to go but don't get there (HELD), and ends with a STUCKSUM line of seconds per kind and side.
- `--test-touch` gives orders the way a phone does (tap, double-tap, hold-drag, hold) with nobody fighting;
  `--no-enemy` with `--test-follow` does the same for direct orders; `--test-reach` counts unreachable
  destination spots. All print anyone who did not move.
- Deployment: battles open in `main.deploying` (the zone is `DEPLOY_X` from the player's edge); test battles skip it.
  `--test-deploy` (with `--autotest`) runs it: sends one squad inside the zone and one far past it, prints where they
  went and that the support timers stood still, then begins and checks the mortars start set up (with `--shot=file.png`, saves the deployment screen instead).
- Watching: `main.spectate` (the computer commands both sides; `main.ai_controls(team)`); `--watch` (under xvfb, no
  `--autotest`) starts one straight away, e.g. with `--shot=file.png --shot-time=60`.
- `--test-support` (with `--autotest`) calls the player's support at 30 s on the enemy's nearest men and centres any
  screenshot there (gunship at ~36 s, Sworn rods land at ~40 s). Test results end with a SUPPORT line: calls used and men
  killed by each side's strikes.
- `--perf-support` (with `--autotest --fixed-fps 30`, under xvfb; `--perf-open` for open ground) sends a gunship and then
  the rods down with the camera on them and prints frame times before, during and after each. Runs vary: compare several.
- Molten ground: `python3 tools/make_molten.py [preview.png]` (needs numpy, scipy, pillow) makes `sprites/molten*.png`
  (crust, normal map, and the heat map read by `scripts/molten_glow.gdshader`).
  It burns men of either side for `Support.HOT` seconds: `BattleMap.hot` holds its cells, which paths, cover spots and
  destinations avoid (`Soldier.avoid_heat`). `--test-molten` (with `--autotest`, headless is fine) lays a scar in front of
  one squad and under another and prints who stood on it, who got off, and that paths go straight again once it's cold.
  `--demo-molten` (with `--shot-at=x,y --shot-zoom=3 --shot-nohud`) lays one down at 2.5 s with the camera on it; add Godot's
  `--write-movie dir/f.png` (before the `--`) to see it flow, bubble and shimmer. The shimmer (`Support.Haze`) copies the screen, so phones go without.
- Strikes follow a `StrikePath` (`scripts/strike_path.gd`), made from the track the player draws; the molten scar is a strip of triangles
  bent along it (`StrikePath.strip`). `--test-strike-path` (with `--autotest --side=sworn --no-enemy`, under xvfb) draws tracks with
  mouse and touch events and prints whether the strike follows them; `--demo-bend` (with `--demo-molten`) lays an S-shaped scar.
- Wheeled vehicles (`"wheels"` in `GameData.VEHICLES`: the turning circle's radius; only the Outrider so far) drive with
  `scripts/wheels.gd`, not `Vehicle._drive`: they steer along the path and plan a manoeuvre (`_plan`) when that won't do. Their front
  wheels are a picture of their own (`<kind>_wheel`, `bake.py outrider`), and the hull's leaves them out. `--test-wheels` (with
  `--autotest --side=sworn`, headless) sends the buggies on 120 trips and prints how many were late, planned manoeuvres, last-resort
  shuffles (should be about none) and any turning on the spot (`spun`, should be 0). `--demo-wheels` (add `--shot-zoom=3
  --shot-nohud` and `--write-movie`) films them.
- Smoke and dust (`scripts/smoke.gd`, node `main.smoke`): one node draws every puff with one picture (`python3 tools/make_smoke.py` ->
  `sprites/smoke.png`). `Smoke.wind` is the battle's one wind (from the seed; `--wind=degrees` sets it, 0 right, 90 down): anything new that
  drifts must use it. Smoke, flames and ash are unshaded: overlapping see-through puffs under the scene's lights each add the light
  again, which made a white glare and cost ten times as much. `Smoke._glow_at` tints smoke near fires instead, with a limit.
  Sight is blocked by `BattleMap.smoke_screens` ([from, to, radius], trailing downwind; `Grenades._process`). `--demo-smoke` (with
  `--autotest --shot-at=1290,700 --shot-zoom=2 --lightfx=max --shot-time=14`, seed 4, foundry) lands a row of smoke beside a fire (film it with `--write-movie`).
- `--test-mortar` (with `--autotest`, headless is fine) sets the player's mortar team up, gives it an HE fire mission
  (prints how long setting up took, when each round left and how far from the aim it landed), then smoke three times
  (with two salvos left: two full salvos, then refused), then a move (how long packing up took).
- Troop outlines (`TroopOutline`, the "outlines" option, O in battle): traced from the `<name>_h.png` height images.
  `--outlines=1` turns them on for a screenshot; `--test-outlines` (with `--autotest`, under xvfb) presses O, the command bar's
  button and the Options switch and prints how many outlines of each colour show.
- `--test-pace` (under xvfb) gives three squads different paces and prints what the Pace button shows as each is selected.
- `--test-carrier` checks one tap on a carrier selects it and a double tap boards the selected infantry.
- `--test-orders` (with `--autotest`, headless is fine) runs a line order and a planned route and
  prints where the men ended up (and where the squad's best guns ended up) and whether the squad stayed in contact. `--shot-select` selects the
  player's squads for a screenshot (shows links and facing arrows).
- Sprites: `python3 tools/sprites/bake.py [name] [--quick]` (needs numpy, scipy, pillow and cc) bakes vehicle models (`tools/sprites/vehicles.py`: Python
  solids, ray traced straight down by `tools/sprites/tracer.c`) into `sprites/` (colour + `_n` normal map; set
  `mipmaps/generate=true` in a new image's .import). `python3 tools/sprites/preview.py vigil out.png` shows the result;
  `Vehicle.SPRITES` holds the rectangles each image is drawn over. `--no-sprites` draws the old way; `--demo-wreck`
  burns out every tank a second in (with `--shot-tank` to look at the wreck). `--shot-kind=outrider` (any vehicle kind)
  centres a screenshot on the first of that kind (with `--random-armies --seed=1` for an army that has Outriders).
  `bake.py vehicles` bakes them all, with their hull guns (`vgun_*`, over `Vehicle.GUN_RECT`), 6 px a map unit. `<kind>_hurt` is the hull with
  plates and tracks gone on both sides: `Vehicle._draw_sprite_hull` takes the damaged strips from it (`HURT_*` must match vehicles.py).
  Models need sloping sides and tiers of different heights: straight-sided boxes look flat from above. `--gallery-vehicles`
  (with `--autotest --shot=out.png --shot-at=1290,770 --shot-zoom=3.3 --shot-nohud --shot-noroofs`) lines them all up whole, damaged and wrecked.
  Infantry: `bake.py infantry` (or one kind, e.g. `bake.py brother`) bakes `sprites/soldier_<kind>.png` from
  `tools/sprites/infantry.py` (upper body only, 7 px per map unit, drawn over `Rect2(-2.3r, -1.45r, ...)` by
  `Soldier._draw_sprite_body`; legs, blades, tripods, mortars and flashes stay in code). Heavy gunners also get
  `soldier_<kind>_set` (no gun, hands forward on its grips) and `hwgun_<kind>` (the gun alone), drawn apart once set up. Every kind also gets `soldier_<kind>_crouch` (kneeling, legs baked in, as they are in `_set`) and `soldier_<kind>_prone` (lying flat, legs baked in, drawn from x = -3.7r: `Soldier.sprite_rect`;
  heavy gunners also `_prone_set`), used when `posture == "prone"` and for corpses. Mortar gunners get `_set`, `_prone_set` and `mortar_tube`
  (the set-up mortar). Unset pictures always show the weapon carried, `_set` ones never show it. `--gallery-packed` lines the gallery up with heavy guns and mortars carried.
  Men are built mostly from `Model.shell` (a rounded, tapering plate or limb). Torso, helmet and pack are made once and tipped
  forward for lying down; arms reach from the shoulders to the weapon's grips (`SWORN_GRIPS`, `LEGION_GRIPS`).
  Sun shadows: the bake also writes `<name>_h.png` (height in red, 0.4 units a pixel, 30 units of padding); `SunShadow`
  (a child drawn behind its owner) casts them with `scripts/sun_shadow.gdshader` (fixed sun direction and slope in both).
  `--no-sun-shadows` (or the Options switch) turns them off.
  Aircraft: `bake.py kestrel` bakes the Legion gunship from `tools/sprites/aircraft.py` (`kestrel`, `_n`, `kestrel_rotor` drawn
  under the open fan rings, `kestrel_shadow`); `Support.Kestrel` draws it. Its sprites use light layer 2 (moon only), like the roofs.
- Lighting checks: `--test-light=x,y` adds a strong light at a map position; `--debug-normals` shows
  the normal maps instead of the map colours. Normal maps come from `HeightPainter` +
  `scripts/normal_from_height.gdshader` (Godot reads green as "facing up the screen", hence `flip_y`).
- Giants (`scripts/giant.gd`, `Giant extends Vehicle`; so far the Legion's Goliath): any entry in `GameData.VEHICLES` with "parts" is one (make vehicles with
  `Vehicle.make`). Its pieces are meant for the Sworn's giants too: `VehicleParts` (parts that break, each with its own armour), `EnergyShield` ("shield"), firing ports
  ("ports", `Soldier.fight_from_port`), and `BattleMap.find_giant_path` / `flatten` / `occupied` (drive through buildings; others path round it). It's a long
  box, not a circle (its turret stands forward of the middle, "turret_at"): use `hull_gap(p)` and `aim_point(from)`, never the distance to `position`, for how near it is or what to shoot at.
  Models: `tools/sprites/giants.py` (`bake.py giants`, 5 px a unit; `<kind>_tracks` holds the track strips, rolling and broken).
  `--goliath` (with `--autotest`) adds one to the Legion's test force; `--log-giants` prints where it is and its state every 20 s.
  Close-range fire and cover are reckoned from `fires_from(p)` (the nearest point of its hull), not its `position`.
  `--test-goliath-guns` (with `--goliath --no-enemy`, headless, about a minute) prints the hits and wounds its small guns do to men all round it,
  beside a Vigil's; `--demo-shield` (with `--goliath --shot-at=x,y`) strikes its shield every few seconds, to film or to look at in the web build.
  With both `--goliath` and: `--test-goliath` (headless, about 40 s) checks boarding, ports, driving through the objective, the shield and each part breaking;
  `--demo-goliath` drives it through the nearest building; `--gallery-goliath` (with `--shot=out.png --shot-at=1290,770
  --shot-zoom=2.4 --shot-nohud --shot-noroofs`) shows it whole, damaged and wrecked beside a Vigil.
- Insignias (`scripts/insignias.gd`): zoomed out past `Insignias.ZOOM_OUT` they stand in for the units (living men and
  vehicles are faded out with `modulate`). One sheet, `python3 tools/sprites/insignia.py` (needs pillow) -> `sprites/insignia.png`,
  one draw call for all. A new kind of unit needs an entry in `GameData.MARKS`, and a new mark a drawing there plus its name in
  `Insignias.CELLS`. `--test-insignias` (with `--autotest`, headless is fine) checks clicking, boxing and zooming back in;
  `--insignias=0` turns them off. Any `--shot-zoom` under 0.7 shows them.
- Unit results: `BattleRecord` (`main.record`) is told of every wound and death in `Soldier._lose`, `Vehicle.receive_hit` and
  `Vehicle._destroy`; anything new that hurts men must pass who did it, or set `record.strike` for a side's support. `BattleSummary`
  shows it. Test results end with UNIT lines, and UNITSUM says MISMATCH if a loss went missing. `--shot-end` (with `--autotest
  --shot=out.png`, under xvfb; `--touch` for the phone layout) plays without drawing, then saves the summary (`out.png`, `out_2.png`
  swiped, `_3` the enemy, `_4` put away, `_5` back). `--end-at=SECONDS` ends a test battle early.
