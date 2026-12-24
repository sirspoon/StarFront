# Changelog

## v1.34 (2026-12-24)
- The Goliath's shield can be seen: a thin blue edge all round it while it's left alone, and a brighter flash over the whole of it, with
  longer lightning, when something hits it.
- The Goliath's anti-infantry guns are much deadlier up close. They did have the close-range boost tanks got, but it was reckoned from
  the middle of its long hull, so men right beside it counted as some way off. It now counts from the nearest part of the hull.
- Those guns are now heavy twin stubbers: longer bursts, more often, and better at getting through armour. Moving no longer spoils
  their aim, as it only crawls along.
- Three more of them, two on its nose and one on its tail: until now nothing could shoot at men right in front of it or behind it.

## v1.33 (2026-12-23)
- New Legion unit: the Goliath, a super-heavy tracked transport about three times as long as a tank. Pick it on the Muster screen (650
  points, one per force); the computer's Legion sometimes brings one too.
- It moves at about half a man's marching pace and takes about 20 seconds to turn right round.
- It carries 30. The men inside fire out of the ports along both sides, each covering 90 degrees; nobody covers the front or the
  back. Your foot squads start the battle aboard, as many as fit. Unload (U) puts everyone out, on the side away from the enemy; with
  just one of the squads inside selected, only that squad gets out.
- Weapons: a great cannon in the top turret with a very large blast (it won't fire where your own men would be caught, and can't
  hit anything close by), and four twin stubbers on the corners against infantry.
- It drives through walls and whole buildings, wrecks, barricades, hedges and wire, and leaves rubble behind. Men are pushed out
  of its way; enemies who don't get clear can be crushed.
- Its turret stands on a tall keep at the front, the gun reaching out past the nose; the front side guns sit
  in tall bays cut into the hull's sides and swing out of them on an upright post, a curved shield turning with them.
- It breaks a piece at a time: either track (it can't move), the turret (no main gun) and each of the four side guns. The unit card and the
  vehicle itself show what's gone.
- A forcefield takes every hit until it's worn down. It's electric blue and barely visible until something hits it, when it flashes
  and buzzes. Left alone it slowly recovers, but once it collapses it's gone for the
  battle. Enemies right up against the hull are inside it.
- Test aids: `--goliath`, `--test-goliath`, `--demo-goliath`, `--gallery-goliath`, `--log-giants`.

## v1.32 (2026-12-23)
- The Sworn's orbital bombardment follows the path you draw with your finger or the mouse, bends and all, instead of a
  straight line between its two ends. The rods land evenly spaced along it, and the molten ground is one scar bent the same way,
  which burns men and is avoided only where it really lies. It reaches as far as before (380), measured along the path.
- The path is shown as it will land while you draw it: a finger's shake is smoothed out, sharp corners are rounded a
  little, and a nearly straight line is made straight. The gunship still flies straight from one end to the other.
- Putting a second finger down while drawing cancels the line (Support stays pressed, so you can draw it again).
- Test aids: `--test-strike-path` and `--demo-bend`.
- After a battle, a summary shows how each unit did: men killed, vehicles destroyed, damage done, time spent on the
  objective, its own dead and fled, and what's left of it. The best figure in each column is lit.
- Buttons switch between your force and the enemy's. Air and orbital strikes have a line of their own, and a unit that
  killed men of its own side says so.
- "Look at the battlefield" puts the summary away; "Battle summary" brings it back.
- Men still riding in a carrier when the battle ends count as survivors (they were left out before).
- Test aids: test results end with a UNIT line for each unit and a check that every loss is accounted for;
  `--shot-end` saves pictures of the summary, `--end-at` ends a test battle early.
- Close combat no longer rings like a bell. The old blade sound was a few pure notes left to ring, used for hits and
  parries alike and mixed into the Sworn's edict blades.
- A blade going home is now a swish and a heavy chop into armour; a blow caught on the other man's blade has its own sound,
  a short hard clack of steel with the edges grinding apart. Edict blades keep their electric crack, over the new chop.
- Outriders drive like the wheeled buggies they are instead of spinning on the spot. The front wheels steer (you can see
  them turn), the back ones follow, and they only turn while they roll.
- To go somewhere behind them they swing round in a wide turn, back up if it's close, or make a three-point turn where there
  isn't the room, and they slow down for tight bends. Tracked vehicles still turn on the spot.
- In a spot too tight for any of that they shuffle round slowly, so they can't get trapped.
- Test aids: `--test-wheels` and `--demo-wheels`.
- Tanks and carriers are much deadlier to infantry close by and out of cover, with all their guns: about three times
  the harm from right alongside, falling away to nothing extra about 15 cells off. Good cover takes the extra away.
- Lying down protects less the closer the enemy is. A tank or carrier alongside hits a man on the ground as easily as
  one standing up. Infantry (and Outriders) right on top of a man lying down hit and wound him about twice as often as
  before (from about 8 cells in). From further off, lying down is as good as it was.
- Test aids: `--test-close` prints hits and wounds at several distances; `--no-close` turns the change off to compare.
- Fixed the white glare that hung over the battlefield with the lights on. It was smoke: every see-through puff of a smoke
  screen caught the light of nearby fires again on top of the last, until it burnt out to white. Smoke now takes only a
  warm tinge from fires near it, and flames keep their own colour.
- That was slow to draw too. In a test with six smoke grenades beside a fire (without a graphics card), the smoke added
  about 290 ms to each frame before and 30 ms now.
- Destroyed vehicles burn out within about a minute instead of lighting up the ground for the rest of the battle, and trail
  a plume of black smoke that greys, thins and dies away over two or three minutes.
- Every battle has a wind, from its own direction, and all smoke, dust and ash goes with it.
- Smoke grenades pour out smoke from where they land for 17 seconds. It trails off downwind, spreading and thinning, and the
  last of it blows away once the grenade is spent. What blocks sight follows the smoke, so think about the wind when you
  throw one. It hides a longer strip than before, for a shorter time (about 22 seconds instead of 26).
- The scorched ground round a wreck fades out instead of ending in a hard circle.
- The performance readout counts fires as well as flashes, and puffs of smoke.
- Your tanks change their main gun setting by themselves, as the computer's do: the lance's beam or the cannon's AP
  when there's an enemy vehicle they can hit (and for ten seconds after), pulses or HE for infantry. A target you order comes first, and a
  wall you tell them to shell gets the setting that breaks walls best.
- The Gun button (V) overrides it: the tank keeps your setting for the next squad, vehicle or wall it engages, and goes back to
  choosing when it moves on to another or you order a different target. It stays on that squad while it can hit it, unless enemy armour turns up.
- A tank set to pulses can now be told to shell a wall: it changes to the beam.
- Test aid: `--test-tankgun`.
- Both tanks have a sponson on each flank with a gun for use against infantry: twin stubbers on the Vigil, mass stubbers on the
  Verdict. They pick their own targets and fire by themselves, each covering its own side from dead ahead round to well
  behind, so men creeping round the side of a tank are no longer safe from it. Dead astern is still a blind spot for them. They
  reach about 21 cells, less than the other guns, and do nothing to armour.
- Test aids: `--test-sponsons`, `--shot-sponson`; `--no-sponsons` leaves them off to compare battles.
- Trenches: men no longer lie down in a trench. They crouch below its lip when they stop, are pinned or are told to go Down, and
  stoop along it when they move.
- A trench now protects a man nearly as well as lying flat in it used to, whatever his stance, against fire from outside.
- Fire along the trench, or from someone inside it with him, finds him with half the cover. So does a grenade that lands in it.
- Being shot or struck from behind in a trench is worse: less cover and deeper wounds, most of all from close by.
- Heavy guns can be set up on the lip of a trench.

## v1.31 (2026-12-23)
- Men get up from the ground properly: they draw their knees up, lift their chest over them, come up on one knee, and
  then stand (or stay kneeling, in cover), in a little under a second, instead of jumping from lying to standing. They pick up speed as they
  get to their feet, so a man told to run while lying down takes a moment to get going. Going down is as quick as before.
- They ease from lying still into the crawl and back out of it, over about half a second.
- Every kind of soldier has a new picture for halfway up (`bake.py infantry --variant=rise`).
- Test aid: `--demo-crawl` now also has them stop, lie still, get up and run.

## v1.30 (2026-12-23)
- A third battlefield, Cinder Ridge (Options, Battlefield): open grassland that rolls across the whole map, rising to a
  long ridge in the middle with the Cinder Redoubt on it, two big bunkers back to back in a ring of trench. That's what
  has to be held.
- Trench lines follow the slopes on both sides of the ridge, with bunkers built into them and two strands of barbed wire in
  front. Bunkers and sandbagged posts hold hilltops nearer each side's edge. Cart tracks are the ways through for vehicles,
  and there are ruined farms, field walls, hedges, scrub and shell holes for cover on the way in.
- Height matters there. Hills block sight and direct fire (mortars and grenades go over them). Men above their target hit up to
  25% more often, take up to 35% off the cover it has and spot up to 25% further; men shooting uphill hit up to 15% less
  often. Climbing is slower and going down a little faster. From high enough up, men can see and shoot over walls and wrecks.
- Hillsides are shaded: light where they face the sun, dark where they face away, with paler grass on the tops and darker
  hollows. The Cover view (C) also lays faint colours over the ground, blue for low through green and yellow to red for
  high, with a contour line every 2 metres.
- "Random" now picks from the three battlefields. The Old Town and the Foundry are flat, as before.
- Barbed wire is drawn along the way its run goes, where runs lie next to each other.
- Test aids: `--map=ridge`; test results there print a HILLS line (shots fired from well above the target).

## v1.29 (2026-12-23)
- The battlefield is redrawn to match the soldiers and vehicles, on both maps. Earth, grass, gravel and tarmac are proper
  worn surfaces that run raggedly into each other, and paving, walls and floors are separate chipped stones.
- About 60 things on the map are now baked from 3D models, like the vehicles: sandbags, rubble, crates, barrels, furniture,
  hedges and bushes, barbed wire, statues, factory machines, chimneys, wagons, and wrecks that match the real vehicles.
- Everything on the map has a height, so walls, rubble and roofs cast shadows the same way the soldiers do, corners and
  craters are shaded, and slopes catch the light.
- Roofs are laid slates, clay tiles, rusting iron, tarred felt and lead, stained and patched, with torn edges round holes.
- The sunburst in the chapel is worked into the carpet instead of running out over the tiles.
- Blast marks are soft, streaked soot instead of hard-edged blobs.
- For looks only: cover, sight and movement are as before. Loading and repairs after damage take about as long as before
  (measured without a graphics card); graphics memory in the test battle went from 330 to 362 MB.
- Fixed the plain map (`bake=0`), which stopped drawing at the first window, bush, hedge, wire or trench.

## v1.28 (2026-12-23)
- Damage can be a fraction of a wound (or of a vehicle's hull point), so weapons, armour and fires can be tuned in small
  steps. Guns, blades and blasts do what they did before.
- Fire burns over time. The Pyre Warden's jet hurts everyone it catches a little and sets them alight: they take most
  of the harm over the next seven seconds or so, instead of a small chance of a whole wound at once. Another jet feeds the
  fire. Armour keeps part of the heat off instead of stopping it altogether or not at all.
- Molten ground burns steadily for as long as a man stands on it, and he carries some of the fire off with him. Burning
  bushes, hedges and furniture set men alight too. Climbing into a carrier puts the fire out.
- Men who are alight show small flames, and anyone wounded shows what he has left under him, down to part of a wound
  (the Legion's men, who have only one, now show it too). The unit card and hull readouts show fractions.
- Test aids: `--test-burn` prints how long each kind of soldier burns and what it costs him; `--gallery-burning` shows men
  alight. Test results end with a BURNS line.

## v1.27 (2026-12-23)
- Squads no longer jam at corners. Each man had to stand on the exact same spot before heading on, so a squad shoved
  itself off it over and over; and the rule that lets a held-up man squeeze past the others had stopped working when the
  spacing check went to every other frame (v1.22). Men now go on to the next point once they're near enough with a clear
  way, squeeze past when held up, and look for another way if that doesn't help. This helps your squads too.
- The computer's units no longer stand facing an enemy they can't hit (one behind a wall, seen by others): after about nine
  seconds without a shot they go and find one. Those holding the objective stay there.
- The computer plans its moves along the real way there instead of in a straight line, which could end behind a wall.
- Vehicles and men told to go somewhere with no way in go as near as they can instead of not moving.
- Two vehicles sent to the same spot no longer push at each other for ever.
- Mortar gunners no longer pack up the mortar to hop into cover, and the computer's move out from under a roof to fire.
- Battles between computers are quicker, as everyone gets to the fight.
- Balance: with nobody jammed the Sworn won about three battles in four, so their brothers, cannoneers, breachers and
  oathblades have 2 wounds instead of 3, and their champions 3 instead of 4. In test battles each side now wins about half.
- Test aid: `--log-stuck` (with `--autotest`) prints units standing idle and men held up.

## v1.26 (2026-12-23)
- Swords are properly handled (`scripts/swordplay.gd`). The Oathblades and their Champion wind up and cut, there and
  back, chop from overhead, thrust and now and then whirl right round, with a faint blue blur behind the blade, and
  they knock blows aside. The Trench Raiders slash, stab and parry with their knives the same way.
- Away from a fight, the Oathblades' swords sway with their stride, and every so often they twirl, circle or salute
  with them. They don't while they're shooting.
- The sword arm really moves: it is two baked pieces (`bake.py arms`) reaching from the shoulder to the hilt.
- For looks only: blows land when and as hard as they did before. Men lying down hold their blades as before.
- Test aid: `--demo-swords` shows them fighting, marching and going through the flourishes in the chapel square.

## v1.25 (2026-12-23)
- Men lying down now crawl instead of sliding: the knees are drawn up and pushed straight in turn, the opposite elbow
  reaches forward with each, and the body sways a little. The feet keep pace with the ground, so slow men crawl slowly,
  and they ease in and out of it as they start and stop. Shadows, outlines, capes and drawn swords move with them.
- It bends the lying-down pictures already there (`scripts/crawl.gd`), so there are no new images to load. Only men on
  screen and close enough to see are redrawn for it.
- Test aid: `--demo-crawl` has one of each kind of soldier crawl to and fro in the chapel square.

## v1.24 (2026-12-23)
- Your troops use their grenades by themselves, as the computer's do: tank-breakers at armour and frags at
  infantry within reach, thrown from where they stand (they never leave their orders for it) and held back when
  their own men are close to the target. Carriers fire HE salvos at a knot of enemies ahead and smoke when hit
  by something that could hurt them. Smoke grenades, mortar smoke and airstrikes still wait for your order.
- New option "Automatic grenades", on to begin with; it changes at once, without restarting the battle.
  `--autospecials=0|1`; `--player-specials` makes the player's side of a test battle use these rules.
- Every vehicle rebuilt with real depth (`tools/sprites/vehicles.py`): armour that slopes in as it rises, in tiers, with
  bolted and overlapping plates, instead of flat boxes with a grid drawn on them. The Vigil has a tall faceted turret,
  engine fans and exhaust drums; the Drudge a raised troop roof with long doors and firing ports; the Sworn's have rounded
  lames over the tracks and bone prows, the Verdict a dome of lapping petals; the Outrider bare suspension, a roll cage
  and a properly armoured driver and gunner.
- Tracks are separate links that run round their wheels; the Outrider's tyres have real lugs that turn.
- Hull guns (stubber, rotor cannon) are pictures of their own that swing on their mounts.
- Battle damage is part of the model: a lost skirt plate shows the track and brackets behind it, a broken track trails its
  links, and a buggy's lost wheel leaves the bare hub (its shadow and outline lose the wheel too). Wrecks are scorched and
  rusting with hatches and doors blown open, rather than near black.
- Vehicle pictures are 6 pixels to a map unit instead of 4: about 25 MB more graphics memory if every kind is on the field.
- Test aid: `--gallery-vehicles` lines up every vehicle whole, damaged and burnt out.
- Every infantry model rebuilt, standing and lying down (`tools/sprites/infantry.py`). The Sworn have jointed
  plate, layered shoulder plates, a ribbed power pack and folded capes; the Legion have belted greatcoats with
  shoulder capes, webbing, buckled packs, puttees and boots. New versions of their weapons too.
- Lying down is a proper firing position: propped on the elbows, legs apart with one drawn up, instead of a
  tipped-over standing body on tube legs. A lying man's sword is in his hand, not at his back.
- Close combat troops stand out from the rest: Trench Raiders in brown coats with a steel back plate, an armoured
  blade arm and a red band across a dark helmet; Oathblades with bone-coloured helms and shoulder plates and a
  bone half cape behind the sword arm (their Champion a full one). Zoomed far out they keep those colours.
- Kneeling men have their own pictures (one knee down, the other up in front, leaning into the weapon) instead of the
  standing one squashed with legs drawn under it; gunners kneel at their set-up weapons the same way.
- The Pyre Warden's fuel tanks are bright orange.
- Heavy guns and mortars look carried until they're set up, lying down too (over the shoulder, along his back), and are
  never shown twice: the mortar's base plate leaves his back once it's down, a lying mortar man has his own
  set-up picture, and a gunner who falls leaves his set-up weapon standing (or has none if another man took it).
- The sprite tracer has a new solid, the shell (a rounded, tapering plate or limb), and thin rods no longer
  come out speckled white.
- Still one picture per man, the same sizes as before, and a kneeling man takes three fewer draw calls. The new kneeling
  pictures add about 2.5 MB to the files (with the rest) and up to ~23 MB of graphics memory if every kind is on the field.
- New option "Troop outlines", off to begin with: a bright line round every soldier and vehicle, white for
  yours, green for whatever is selected, red for enemies your men can see. It isn't darkened by the night
  lighting. Switch it in Options (it changes at once, without restarting the battle) or with O or
  the outlined-man button on the command bar in battle.
  While it's on, it replaces the faint rings round your men and the green selection rings.
- `scripts/troop_outline.gd` and `.gdshader` trace the line from each picture's height image, so new or
  redrawn soldiers get one without extra work. `--outlines=1` / `?outlines=1`; `--test-outlines` checks the switches.
- Zoomed out, each unit's men or vehicles are replaced by one insignia that stays the same size on
  screen: a cut-cornered plate for the Legion, a pointed chapel window for the Sworn, with a mark for the
  kind of unit. White rim yours, green selected, red the enemy; a bar for how much is left (yours only), a
  yellow dot when pinned or shaken, white when running. Small dots show where the men are. Insignias
  can be clicked, tapped and boxed like the units, and move apart rather than cover each other.
  A switch in Options ("Unit insignias when zoomed out") turns them off.
- Much less to draw with the whole map in view: about 210 draw calls instead of 750 early in a battle.
- Test aids: `--test-insignias`, `--insignias=0`.
- The Legion's Kestrel gunship rebuilt as a ray-traced model like the vehicles (`tools/sprites/aircraft.py`), instead of
  flat shapes: worn riveted armour, a stepped two-man cockpit, shoulder turbines, turning lift fans in the wings, wing
  cannons, a nose rotor cannon and rocket pods. It has a new outline (one tail boom, cranked wings). Its shots leave
  its guns and pods with muzzle flashes, its nozzles glow, and a soft shadow follows it over ground and roofs. The
  blasts under it no longer turn it bright yellow. How it flies and hits is unchanged. New Support button icon to match.
- Airstrikes no longer stall the game. A strike is dozens of blasts in a second or so, and each used to
  bring its own shadow-casting light (over 20 at once), smoke and roof repaint. Now one light runs down
  the line with the hits, one more glows over the ground they melt, only the bigger blasts smoke, a hit
  building's roof is repainted once the blasts stop (with its image work on another thread), and walls'
  shadow shapes are remade once a frame. What the graphics card needs for a strike is built while the
  battle loads, not at the first strike.
- The Sworn bombardment's molten ground redrawn: one ragged scar of broken slag plates, molten rock
  glowing in the cracks between them, cooling from yellow through red, from the edges inwards, to black
  crust that stays for the rest of the battle (`tools/make_molten.py` makes the pictures).
- Molten ground is dangerous: for 20 seconds after the last rod it burns any man on it, of either side (worst while
  it's fresh; armour helps), so a bombardment can be used to close off an area. Men caught on it run off it, even pinned
  ones, and both sides' troops go round it unless the way round is very long. Men ordered onto it stop beside it.
  Vehicles can cross it. Its glow now fades to a dull red by the time it's safe, and the Cover view shows it in orange.
- Fresh molten ground is alive: for the first several seconds the melt creeps along the scar and bubbles swell and burst in
  it, slowing as it sets, and the air above it shimmers with heat for about 14 seconds (no shimmer on phones, to save power).
- Strikes' explosions billow (soft fire and dust) instead of being flat discs.
- Test aid: `--perf-support` prints frame times before, during and after each kind of strike.
- Cover view: neighbouring squares of the same kind are joined into one shape, with a line only round its
  outside. The lines stay a full pixel wide zoomed out, so none go missing.

## v1.23 (2026-12-23)
- Menus fit the screen. Options, What's new and the Muster list now scroll between a fixed title and
  fixed buttons, so Apply, Cancel and Close are always in view (on a phone Options ran off the top and
  bottom, and What's new couldn't be scrolled or reached its Close button).
- Swipes scroll from anywhere, on buttons and switches too, without pressing them; lists come to rest on
  whole rows, with a wider scroll bar. (`scripts/menu_scroll.gd`)
- Options: map detail, battlefield and lighting are buttons side by side instead of drop-down lists.
- The battle's bars no longer show behind the title screen, and Esc closes Options or What's new first.
- Test aid: `tools/web_touch_test.js` takes an address ending as a second argument (`'?bake=0'`: ready in seconds).

## v1.22 (2026-12-09)
- Faster drawing, the same look. Roofs were thousands of small shapes, each its own draw call (about
  3,600 of the 4,300 draw calls with the whole town in view); each roof is now painted once into an
  image when the map is ready, in one reused off-screen viewport, and shown as one picture, repainted
  only when it's damaged. Whole-map view: about 730 draw calls and 34k triangles instead of 4,600 and 210k.
  The roof shapes' grit is also drawn in one pass, for when roofs are drawn directly (no screen / plain map).
- Sun shadows only look as far as the thing casting them is tall (men about half as far as tanks), with
  slightly wider steps, so men's shadows cost about half as much; their quads are smaller too.
  `scripts/sprite_heights.gd` (written by the sprite bake) holds each image's tallest point.
- Keeping men apart uses a grid (each man checks only his neighbours) and runs every other frame.
- Options: "Performance readout" shows frame times and where they go (game logic by part, drawing men,
  draw calls, triangles, lights, sun shadows, ground marks), to measure phones. `--perf-hud` / `?perfhud=1`.
- Test aids: `--log-draws` (whole map in view, prints draw calls, lights and what's in the scene every 2 s),
  `--live-roofs` (roofs drawn as shapes, the old way), `--hide-patches`, `--hide-particles`.

## v1.21 (2026-12-09)
- Lying-down soldiers hold their weapons further forward, out past their heads, instead of lying
  on top of them (`PRONE_REACH` in tools/sprites/infantry.py; lying images reach further forward).
- A lying mortar gunner's base plate lies flat on his back instead of sitting on his head.

## v1.20 (2026-12-09)
- Lying-down soldiers tightened up: their legs, hips and boots are now part of the baked image
  (they used to be drawn separately and looked different, with a gap at the waist), their elbows are
  planted out and forward with the forearms in to the weapon, the Legion lie slimmer (no flared
  coat skirt or blanket roll) and the Sworn's backs are armour plate instead of a dark undersuit.
  Dead men use the lying-down image too, so corpses have legs.
- Heavy gunners carry their gun on the right shoulder, one hand steadying it, until they set it
  up (it was held out in front, which looked wrong for a gun that size).
- Mortars are baked models now: the gunner carries the tube on his shoulder with the base plate
  slung on his back; set up, the tube stands on its base plate and bipod with a sight, the gunner
  kneeling behind it. (The bake makes `mortar_tube` and `soldier_mortar_gunner_set`.)
- Test aid: `--gallery-packed` lines the gallery up with heavy guns and mortars packed (carried).

## v1.19 (2026-12-09)
- Proper lying-down images for every kind of soldier: when a man goes prone he now lies flat on
  his front (head forward, pack on his back, weapon pushed out in front with his arms along it)
  instead of being the standing image squashed. A heavy gunner lying behind his set-up gun has his
  own image too, his legs moved back so his hands stay on the grips. (The bake makes
  `soldier_<kind>_prone` and, for heavy gunners, `soldier_<kind>_prone_set`.)
- The Pyre Warden's pilot light is a small, dim flicker at the nozzle instead of a bright blue dot.

## v1.18 (2026-12-09)
- Heavy guns set up properly: once a heavy gun team sets up, the gun stands on its own tripod a
  little in front of the gunner (two legs splayed forward, one back, with foot pads), with the
  gunner behind it holding its grips, instead of a man holding a huge gun with tiny legs hidden
  under it. The gun casts its own shadow. (The bake makes `soldier_<gunner>_set` and `hwgun_<gunner>`.)
- Kneeling and lying Sworn: their legs are dark red armour with steel knee plates instead of bright red.
- Test aid: `--gallery-pose=prone|crouch` (with `--gallery`) lays everyone down or kneels them.

## v1.17 (2026-12-09)
- Infantry weapons rebuilt to look like real guns instead of grey bars with pale tips: dark steel
  and worn gunmetal, with a receiver and sight rail, a barrel ending in a slotted muzzle brake,
  magazines, stocks and handguards (wooden on the Legion rifles), barrel clamps on the rotary guns,
  dull glowing cells and coils instead of bright ones. Heavy guns are dark steel with a dark ammo box.
- Swords: a tapered steel blade with two bevels, a fuller, a crossguard, a leather grip and a pommel,
  in place of the thick bright line. The Sworn blades' field is now a faint glow round the edge,
  only in a fight. Sheathed knives sit in a leather scabbard with a steel tip.

## v1.16 (2026-12-09)
- Sworn infantry redrawn as armoured soldiers: the big round gold-rimmed shoulder pads (which made
  them look like flies) are now two smaller overlapping plates hugging each shoulder, with a dark
  steel edge and the broken chain painted small on the left. A breastplate with a ridge down the
  middle over a dark undersuit, jointed arms with elbow plates and dark gauntlets, a lower power
  pack, and a close helmet with a beaked visor and a narrow glowing slit in place of the round eyes.
  Darker, worn red plate and less gold.

## v1.15 (2026-12-09)
- Sun shadows: every soldier and vehicle casts a soft shadow on the ground from a low, late-day sun
  that stays fixed in the world, so the shadow keeps falling the same way (down and to the right)
  as men and tanks turn. Shadows come from each model's real shape and height (baked by
  `tools/sprites/bake.py` as `sprites/*_h.png`), so a gun barrel or a turret casts its own shadow;
  kneeling men cast shorter ones, men lying down hardly any, the dead none.
- Options: "Sun shadows under men and vehicles" (on by default) turns them off. `--no-sun-shadows`
  does the same for a test.

## v1.14 (2026-12-09)
- Infantry are now ray-traced sprites too, like the vehicles: each kind of soldier (21 of them) is a
  3D model built in code (`tools/sprites/infantry.py`) and baked into an image with a normal map, so
  the battle's lights shade them as they turn. Legion: greatcoats, packs and rolled blankets,
  webbing, helmets and rebreathers; Sworn: great gold-rimmed pauldrons (broken chain on the left,
  sunburst on the right), power packs, helmets with red eye lenses, capes and crests for leaders.
- Legs, leaning out, blows, drawn blades, heavy gun tripods, mortars and muzzle flashes are still
  drawn in code over the image. Dead men lie as a darkened copy of their image. Zoomed far out they
  are still drawn simply. `--no-sprites` draws the old way.

## v1.13 (2026-12-09)
- Verdict Tank: the same nose as the Pilgrim (a sloped, gold-edged glacis with two red lamps) in
  place of the bone prow.

## v1.12 (2026-12-09)
- Pilgrim Carrier: the bone prow (the pointed triangle on the nose) is gone; the nose is now a sloped
  crimson glacis plate edged in gold, with two small red lamps.

## v1.11 (2026-12-09)
A less boxy, more solid-looking Pilgrim Carrier.
- Its armour skirts slope in towards the top, with their outer corners cut away front and back.
- The hull has sloping sides, with a narrower raised casemate on top (sloped all round, tapered at
  both ends, gold-railed at its foot), so it steps up in layers; the vision slits sit in the
  casemate's sides and the bone prow rides higher on the nose.
- All the baked vehicles: faces tilted away from the light are darker and top edges catch a faint
  highlight, so slopes and raised parts read better.

## v1.10 (2026-12-09)
The rest of the vehicles baked as sprites, like the Vigil.
- Drudge Carrier: a tall olive box on tracks, two roof hatches, the rear ramp, the engine grille,
  the stubber's ring mount, grenade launcher tubes on the front corners, jerrycans, a tarp roll and
  an aerial, the sunburst on the nose.
- Pilgrim Carrier and Verdict Tank: a narrow crimson hull between gold-edged armour skirts studded
  in gold, gold filigree ribs, the pointed bone prow, glowing vents, the oath scroll with its seal,
  and the broken chain inside a circle (the Sworn's own emblem, from the style guide) on the skirts.
  The Verdict's faceted dome sits on a gold rim, with red sensor lenses and the fusion cannon's fins
  and coils (which glow blue when it fires); its rotor cannon sits in a sponson on the left skirt.
- Outrider: a crimson wedge on four big treaded wheels (the treads turn), an open cab with the
  driver's helm, a roll cage, and the gunner at his stubber as a turret that swings round.
- Hull guns (stubbers, rotor cannons) are drawn as just their barrels on top of the baked mounts.
- `--shot-kind=outrider` (or any vehicle kind) centres a screenshot on the first one of that kind.

## v1.09 (2026-12-09)
Real vehicle art, first try: the Vigil Tank.
- A sprite baker (`tools/sprites/`): models built in Python from simple solids (boxes, wedges,
  prisms, cylinders, capsules, ellipsoids), textures worked out at each point (riveted plates,
  track links, grilles, the sunburst, dust, chipped paint, burns), ray traced straight down by a
  small C ray tracer with soft overhead light and ambient occlusion, then a colour grade and dark
  edges where the surface steps down.
- One picture serves every heading: the game turns it, and the battle's lights shade it through its
  normal map. The hull has four frames for the tracks rolling; the turret is its own picture.
- The Vigil's hull and turret are drawn from these, with the turret's shadow across the hull, the
  lance's rings and emitter glowing when it fires, and a burnt-out version for the wreck.
  `--no-sprites` draws it the old way; `--demo-wreck` burns out every tank a second in.

## v1.08 (2026-11-13)
A smarter computer commander.
- Lanes: it splits its infantry between northern, central and southern routes (assault troops always
  out on a flank) and comes at the objective from several sides instead of straight at you.
- Fire and movement: squads in the same lane take turns, one moving up while another that's in place
  covers it.
- Flanking: when one of its squads is in a firefight, others nearby swing out wide (on their lane's
  side) and come at the enemy from the side, running the open stretches.
- Base of fire: heavy guns, stubber teams and mortars hang back and fire in support rather than
  walking in with the infantry.
- In test battles its squads spread about 66% wider on the way in (239 against 144 px) and fired from
  a flank more than twice as often; battles are a little shorter. It is no stronger or weaker against
  the old commander (6-6 both ways), and the sides stay even (15-10 over 25 battles).

## v1.07 (2026-11-13)
- Watch a battle: a new button on the title screen. The computer commands both sides, each with a
  force it picks itself, with no deployment and everything in view (no fog). A banner at the top has
  Speed (x1, x2, x4) and Leave (back to the title screen). You can scroll and zoom, pause, use the
  Cover view and click a squad in the list to look at it; there's nothing to command. The end of the
  battle says which side won; Restart replays the same watched battle.

## v1.06 (2026-11-13)
- Muster screen: swipe the list of units up and down with a finger (or drag it with the mouse; the
  mouse wheel works too) instead of having to catch the thin scroll bar. A tap that doesn't move still
  shows the unit in the preview; a swipe doesn't.

## v1.05 (2026-11-13)
- Legion vehicle crews answer orders: "Acknowledged.", "Manoeuvring.", "Advancing." when told to
  drive somewhere, "Target acquired.", "Locked on.", "Engaging." when told to attack. Calm and
  clipped, over a crackling intercom with the engine rumbling under them. They answer when only
  vehicles are selected (with infantry selected too, the infantry answer).

## v1.04 (2026-11-13)
- Legion death and wounded cries more panicked: quicker, higher and strained, the voice shaking
  harder, with a ragged gasp (or panting) for breath before each.
- "Argh, my arm!" (which came out "agg") is now "Aaah! My arm!".

## v1.03 (2026-11-13)
- "They're everywhere!" is said once now (no second "Everywhere!").
- More Legion death sounds: as well as the six screams and groans, the two men now die screaming,
  crying "Nooo! No!", "Mama!", "Help me!", "My legs!", or a fading "Mother...", their voices strained
  and breaking, then hitting the ground with their kit (18 in all).
- Wounded men can also cry "I'm hit!" or "Argh, my arm!" (12 wounded sounds in all).

## v1.02 (2026-11-13)
- "They're everywhere! ... Everywhere!": a longer pause (about a third of a second) before the
  second "Everywhere!".

## v1.01 (2026-11-13)
- Legion line "Get moving, dogs!" is now just "Get moving!".
- "They are everywhere!" is now a desperate "They're everywhere! Everywhere!": a gasp for breath
  first, faster and a little higher, the voice shaking hard.

## v1.00 (2026-11-13)
- Legion line "Get moving, you dogs!" is now "Get moving, dogs!", which flows better.

## v0.99 (2026-11-13)
- Smoother Legion lines: the pauses inside a line are cut down to a short breath and the joins
  crossfaded, commas no longer make the speaker stop mid-phrase, and the small words ("you", "off",
  "them", "we"...) are unstressed so a line runs on ("get MOVing you DOGS", "SAFEty off BOYS"),
  instead of every word getting its own beat. No gap between words is now longer than about a tenth
  of a second.

## v0.98 (2026-11-13)
- More natural Legion voices: the lines are now spoken by Kokoro, an open neural voice that sounds far
  less robotic than the old one, by two different men (one British, one deep) instead of one voice
  pitched down. The processing is lighter too (no pitch shifting, a gentler mask and radio), and
  the lines are clearer: a speech recogniser now catches nearly every word. Same Russian accent
  (v for w, z / s for th, kh for h, a rolled r) and the same lines.

## v0.97 (2026-11-13)
- New Legion lines. Moving: "Onwards, comrades!", "Get moving, you dogs!", "We move together.",
  "Advance!". Attacking: "Let them have it!", "Fire!", "Safety off, boys!", "Not one step backwards!"
  and "Urrah!". The accent keeps its Russian consonants (v for w, z / s for th, a rolled r, kh for h)
  but no longer changes the vowels, which made the shouted lines hard to follow.

## v0.96 (2026-11-13)
Legion voices.
- Your Legion squads answer orders ("Yes, sir!", "Moving out.", "At once!", "Understood. Moving.") and
  attack orders ("Open fire!", "For the Dominion!", "Kill them all!", and a Russian "Urrah!"), in
  Russian-accented English through their rebreather masks and a crackly field radio, with the
  rebreather's hiss after. Two men say each line, one deeper.
- They cry out when one of your squads is pinned ("We are pinned down!", "Heads down!", "They are
  everywhere!") or breaks ("Fall back!", "Get back!", "We cannot hold!"), frightened and shaking.
- Wounded Legion men yelp, grunt or gasp when hit (8 different), and dying men scream or groan,
  their voices breaking, then fall with a clatter of kit (6 different).
- Made by tools/make_legion_voices.py.

## v0.95 (2026-11-13)
- Muster screen: each unit is in its own box; tap or click anywhere on the box (apart from its - and +)
  to show it in the preview. The box being shown is highlighted, and boxes light up under the mouse.
  Men with heavy guns or mortars get more room in the preview picture.

## v0.94 (2026-11-13)
- Fix: support strikes, mortars and grenades no longer carry on during deployment (the computer
  could call its orbital bombardment on you while you were still setting up). Their timers start
  with the battle.

## v0.93 (2026-11-13)
Deployment before the battle.
- Every battle now opens with deployment: time stands still, your end of the map (about the first
  quarter) is shaded with its edge marked, and the enemy is out of sight. Order your squads as usual
  (moves, line-ups, facing; vehicles too) and they go straight to their places; anything sent past the
  edge stops at it. "Begin battle" (top of the screen) starts the fight.
- Heavy guns and mortars placed during deployment start the battle set up and laid.

## v0.92 (2026-11-13)
- Muster screen: the unit preview is now part of the screen and always open (across the top on a
  PC, picture and unit card side by side; to the right of the list on a phone). Tapping a unit's
  name changes who it shows, so it never covers the list. It starts on the first unit.

## v0.91 (2026-11-13)
- Muster screen: tap or click a unit's name to see it up close: its men (or vehicles) drawn as they
  look in battle, the carrier they ride in on a row of its own, and the unit card, whose tags and
  icons show their details as in battle.

## v0.90 (2026-11-13)
Pick your force.
- After choosing a side, the Muster screen lists every unit with its points cost, a short description
  and how many a force may have; + and - add and remove them. Spend up to 1300 points on up to 14
  units. "Standard force" puts back the usual line-up (exactly 1300 points on both sides), "Random"
  rolls one, "Clear" empties it. Your force is remembered for next time (and for restarts).
- Costs: Legion: Conscript Squad 100 (with a Drudge carrier 170), Raider Squad 130, Heavy Gun Team 70,
  Stubber Team 60, Lance Team 70, Mortar Team 110, Vigil Tank 250. Sworn: Sworn Talon 130 (with a
  Pilgrim carrier 200), Oathblade Talon 120, Heavy Gun Team 80, Pyre Warden 90, Bastion Brother 90,
  Breacher Talon 140, Outrider Squadron 200, Verdict Tank 250.
- The computer picks its own force: two or three line squads, then whatever it can afford at random
  (the same force if the battle is restarted).

## v0.89 (2026-11-13)
Fix: blinding light from the Outrider buggies.
- The buggies' turret stubber was treated as a tank's main gun: every burst set off the big-gun
  effect (a huge flash throwing wall shadows, a camera shake, the vehicle rocking). Only tanks' main
  guns do that now; the buggy's gun gives a small kick.
- Rapid fire no longer piles up lights: a muzzle flash or bolt light where one was just started keeps
  that light going instead of adding another (big lights still get their own).
- The lighting strength option boosts small lights (muzzle flashes, bolts) only partly, and no light
  gets brighter than a set limit, including fires, the lance's beam and molten ground. The orbital
  rods' flashes are a little smaller, and a destroyed buggy goes up smaller than a tank.

## v0.88 (2026-11-13)
- Orbital bombardment: the 8 rods are spaced exactly evenly from one end of the drawn line to the
  other (draw a short line to concentrate them, a long one to spread them out), and land in order
  along it, fast, about a tenth of a second apart. Each comes straight down, a white-hot streak
  shortening onto the spot in a quarter of a second. A tap without a line drops them all together.

## v0.87 (2026-11-13)
Support from above.
- New Support button (Q), always on the bar: its icon shows the calls left and a ring filling up
  until the next is ready. Press it, then draw a line on the map (mouse or finger). The strike hits
  everyone on the line, friend or foe; strikes on the way are marked in red, with a countdown, for both sides.
- Legion, Kestrel gunship (5 a battle, 60 s apart, first ready at 40 s): 4 seconds after the call it
  flies straight along the line (its shadow sweeping the ground below), raking it with cannon fire
  and 8 rockets.
- Sworn, Oathfall bombardment (3 a battle, 90 s apart, first ready at 60 s): 10 seconds after the
  call, 8 tungsten rods streak down out of orbit along the line, each a huge blast (it brings down
  walls, wrecks vehicles from above) that leaves the ground molten: white-hot, then orange, then a
  dull red crust, cooling over the next minute to scorched earth.
- The computer calls its side's strike on a knot of four or more of your men it can see, clear of
  its own. In 12 test battles (6 to 6) a gunship run killed about 0.6 men and a bombardment about
  1.9, and both pin a lot more.

## v0.86 (2026-11-13)
- Mortars: the smoke limit is 5 full salvos a battle (every tube fires in each), not 5 rounds shared
  between the tubes. The unit card counts salvos left.

## v0.85 (2026-11-13)
Mortars: slower to set up and pack up; limited smoke.
- Setting up takes about 10 seconds with a loader beside the gunner (15 alone). Told to move, the crew
  first pack the mortar up (about 10 seconds from fully set up) and only then set off; running away,
  they just go.
- 5 smoke rounds for the whole battle (one per tube in a salvo: a full salvo of 3, then 2). With none
  left the Gun button won't load smoke ("no smoke rounds left"). The unit card shows how many remain.

## v0.84 (2026-11-13)
- Mortars: switching to smoke ends the current fire mission, so the smoke goes only where you next
  target (Target, then tap), not onto the spot they were shelling; the log says "pick a target". As
  before, one smoke salvo, then back to HE, and they never fire smoke on their own.

## v0.83 (2026-11-13)
New units: the Legion's Mortar Team and the Sworn's Outrider Squadron.
- Mortar Team (Legion): three mortars, each with a gunner and a loader (one is the sergeant). They
  set up on open ground (not under a roof) and lob rounds over walls, so need no sight of the target:
  - New Target button (reticle, F): then tap a spot for a fire mission; a red reticle marks it. Halt or
    a move order ends it. Without one they shell the nearest enemies your side can see.
  - Range 950 (110 minimum). The three tubes fire within about half a second of each other, so the
    rounds land together as a barrage, every 9 seconds or so. They're inaccurate (more at long range)
    but each salvo on the same mission lands a little tighter as they range in.
  - Gun (V) switches HE / smoke. Smoke fires one salvo (three screens), then they go back to HE and
    the mission ends.
- Outrider Squadron (Sworn): the first squad of vehicles, three fast, lightly armoured buggies (armour
  5 / 4 / 4, 6 hull) with a stubber on a turret that swings round quickly. They move as a wedge;
  the squad list and unit card count all three. Drawn with four wheels, an open cab, a roll cage, a
  pennant and the gunner at his gun; a damaged one can lose a wheel.
- Light vehicles count for less of their side's strength (2, against 4 for tanks and carriers).
- Test battles (12): Legion 8, Sworn 4 (too close to call); the Outriders made about 6 kills a
  battle and the mortars about 2.5.

## v0.82 (2026-11-13)
Smoother as the battle goes on, and when the lumen lance fires.
- Ground marks (blood, burns, scorches, track ruts) were one big drawing, redrawn whole whenever a
  mark was added and drawn whole every frame; as the battle filled up it doubled the drawing work.
  They're now kept in a grid of chunks: a new mark redraws only its own chunk, and chunks off screen
  aren't drawn. The tiny drops and specks are drawn as small squares or octagons instead of full
  circles (the same at that size), and track ruts with fewer tread marks. With the whole map in view
  and the marks at their limit, the drawing work fell from about 200,000 to 120,000 triangles.
- The lumen lance keeps three lights of its own that move with the beam (two on phones), instead of
  starting three new flashes five times a second while it fires.

## v0.81 (2026-11-13)
The Prime Factorium rebuilt as a works.
- Bigger (30 x 20 cells against the chapel's 24 x 14) and L-shaped: a north wing joined to the main
  hall, with a walled loading yard (stacked crates) in the corner the wing leaves open.
- Inside: an engine room at the west end behind a partition wall with three gaps, round the great
  engine (flywheel, cylinders, a glowing firebox; solid, it blocks sight); and the machine hall with
  rows of heavy presses and lathes along the aisles. The machines are waist-high: men shelter behind
  them and fire over them, and they take a lot of punishment before they're wrecked.
- Wide loading bays in the outer walls instead of doors; a hazard-striped main aisle with the brass
  drive-wheel inlaid in it; the roof's skylights over the machine hall, the smokestacks over the engine room.
- What has to be held is the main hall (about the chapel's size). In test battles the bigger,
  cluttered building first led to long stalemates; with the hall as the objective and the machines
  as low cover, battles run 5 to 13 minutes again (1 of 12 went to time).

## v0.80 (2026-11-13)
The Foundry District's objective is the Prime Factorium.
- On the Foundry District map the building in the middle is the Prime Factorium, not the chapel: soot-dark
  brick and iron walls, a corrugated iron roof with rows of sawtooth skylights, a brass drive-wheel
  emblem and two tall smokestacks; inside, riveted iron deck plates, a hazard-striped lane, gantry
  rails and a great brass drive-wheel inlaid in the floor. Round it, an oil-stained concrete yard with
  painted lanes, and great iron cog-wheels on plinths where the chapel has its saints.
- The top bar ("Factorium: ..."), the title screen, the help, the battle log and the end of battle all
  name the factorium on that map. The Old Town keeps the Ashen Chapel.

## v0.79 (2026-11-13)
Unit card: details in their own window; tighter on phones.
- Hovering or tapping a tag or icon on the unit card shows its details in a small window just above
  the card (or beside it if there's no room), instead of adding a line to the card. Tap the window to
  close it; a tapped one closes by itself after 4 seconds.
- On phones the card is more compact: health and morale side by side, the four attack bars two to a
  row with pictures only, close combat, grenades and special abilities on one wrapping line, the range
  lines closer together, and tighter spacing. The PC card keeps its fuller layout.

## v0.78 (2026-11-13)
Outlines on your troops; lighting strength option.
- Your own men have a faint pale ring round them, and your vehicles a faint frame, so they stand out
  from the ground; both show more strongly while the game is paused.
- Options: "Lighting effects: normal / strong / very strong". Stronger makes combat lights (muzzle
  flashes, explosions, the lumen lance, fires) brighter and reach further, and their wall shadows
  deeper.
- The lumen lance now lights the ground along the whole beam and at its muzzle, not only where it
  strikes.

## v0.77 (2026-11-13)
- The Pace button follows the squad you select: it shows that squad's own pace (crouched, running or
  lying down), and new orders keep that pace, instead of carrying over the last squad's setting.

## v0.76 (2026-11-13)
- Carriers: you choose the launcher round. With a carrier selected the Gun button (V) shows the loaded
  round (a burst for HE, a cloud for smoke) and switches it; Grenade then fires that round at the spot
  you tap, instead of the carrier guessing from what's there. The computer's carriers still choose
  for themselves.

## v0.75 (2026-11-13)
- The Halt icon redrawn as a more natural raised hand: rounded fingers of different lengths, spread a
  little, a fuller palm and the thumb angled out.

## v0.74 (2026-11-13)
Command bar: one Pace button, new icons.
- Pace and Stance are one Pace button that cycles crouched (walking) -> running -> lying down, its icon
  showing which: a crouched man with his rifle, a running man, or a man flat on the ground. On a PC,
  R and G still switch running and lying down directly.
- New icons: a pineapple grenade (segmented body, spoon and ring), the cover view as a grid with some
  squares filled in, and unload as the back of a carrier from above with its doors swung open and three
  men fanning out.

## v0.73 (2026-11-13)
Icons on the command bar; solid facing arrows.
- The bar's buttons are white icons instead of words: a walking / running man for pace, a standing /
  prone man for stance, a solid beam / dashed bolts (or a pointed round / a burst for AP / HE) for the
  tank's gun, a grenade, an arrow out of a box for unload, an arrow out from a line for face, a raised
  palm for halt, a shield for the cover view, three figures for the squad list, pause bars (a play
  triangle while paused) and three lines for the menu. On a PC each shows its key in the corner, and
  hovering gives its name.
- Facing arrows (a squad's facing, setting a facing, line orders) are solid white arrows with a dark
  edge, the same size on screen at any zoom, instead of thin blue lines.

## v0.72 (2026-11-13)
Tidier command bar.
- Only the orders that apply to the selected squads are shown: Pace and Stance for infantry, Gun for
  tanks, Grenade when someone selected has grenades or launcher salvos left, Unload when a selected
  carrier has men aboard (or selected men are aboard one), Face and Halt for any selection. Cover,
  Squads, Pause and Menu are always there, after a gap. With nothing selected the bar is just those four.
- The choices say what they're set to: "Pace: Walk / Run" (was Assault), "Stance: Up / Down" (was
  Down), "Gun: Beam / Pulse".
- Help moved into the battle menu ("Controls"); F1 still works. Buttons have tooltips.

## v0.71 (2026-11-13)
One Grenade button for infantry and carriers.
- With a carrier selected, Grenade (T) then a tap fires its launchers at that spot, choosing like
  infantry do: HE if there are enemies there, smoke on open ground. The salvo is centred on the spot.
  The launchers only fire forward, so the carrier turns to face it first (once stopped, if driving).
- The Launch button (B) and the carrier's HE / smoke setting on the Gun button are gone; Gun (V) is
  now only for the tanks' main guns.

## v0.70 (2026-11-13)
Best guns to the best spots; Pick removed.
- When a squad moves or lines up, its best guns (heavy weapons, machine guns, the longest-reaching
  weapons, and so snipers when they come) get first pick of the firing spots: a window or bunker slit
  first, then low cover or rubble. The rest take the nearest spot left. In test battles the best gun
  ended up in a better-than-average firing spot 73% of the time, up from 41%.
- Removed "Pick" (ordering single soldiers): the button, Alt + click and the phone tap.

## v0.69 (2026-11-13)
Vehicles: barging through, grenade launchers, battle damage.
- Tanks and carriers push through barricades, crates and sandbags instead of driving a long way
  round, flattening them and slowing as they do (low stone walls and trenches still turn them).
  They'll still go round sandbagged positions when the detour is short.
- Carriers have grenade launchers: B fires a salvo of six (three from each side) over a forward arc,
  HE further out, smoke closer in as a wall ahead. Three salvos of each; V switches between them.
  The computer's carriers fire smoke when hit by something that can hurt them, and HE at a knot of
  infantry close ahead.
- The Gun and Launch buttons now show what they'll do (e.g. "Gun: Beam", "Launch: HE 3") and are
  greyed out unless a vehicle that has them is selected.
- Battle damage: scorched holes where rounds went through and bright gouges where they glanced off,
  marked where they hit; a skirt plate torn away (and the next left hanging) at 70% hull; a broken
  track trailing its links at 45% (the vehicle slows to 80%); grey smoke from 65%, thick black smoke
  and flames on the engine deck from 35%.
- The unit card shows the launchers and the salvos left.

## v0.68 (2026-11-13)
Unit card redrawn: fewer words, more pictures.
- Icons for men, armour (one to three bands for light / medium / heavy, a plate for vehicles), pace
  (one to four chevrons), health, morale, weapons, range, close combat, grenades (frag, tank-breaker,
  smoke, with counts) and special abilities.
- New range row: each weapon's reach as a line on one scale (to the longest range in the battle),
  over shaded short / medium / long bands, with its range in numbers.
- Weapons and special abilities are tags: hover or tap one and its details show on the card's bottom
  line (range, bursts and rate, damage, how much body armour it pierces, pen against vehicles, blast,
  gun settings). The icons do the same.
- Close combat strength as five pips; attack rows with target pictures (light, medium, heavy
  infantry and a tank).

## v0.67 (2026-11-12)
Unit cards.
- Selecting one of your squads shows its unit card in place of the squad list (the list comes back
  when nothing is selected; with several selected it shows the first and says how many more).
- The card shows: men left (and how many are aboard a carrier) and what they're doing; health and
  morale bars; armour (light / medium / heavy, wounds each, or a vehicle's front / side / rear
  armour); pace; weapons with their reach; close combat strength and weapons; grenades left; special
  abilities (leader, assault troops, heavy gun, loader, bastion armour, flamer, wall breaker,
  carrier, gun settings).
- Bars for how hard the unit hits light, medium and heavy infantry and armour: bright for what the
  men still standing can do, dim for the full unit. The three infantry bars share one scale (the
  hardest-hitting unit in the game), so they can be compared; a tank's bars follow its gun setting.
- The squad list and card sit clear of the command bar.

## v0.66 (2026-11-12)
Another fix for the phone crash mid-battle.
- The last crash note showed it stopped while drawing a map repair after only 32 repairs, so it
  wasn't memory running out but the phone's graphics driver failing as fresh off-screen drawing
  surfaces were made (and old ones freed) during the battle.
- Now one set of drawing surfaces is made when the map is ready and reused for every repair; each
  finished repair is copied into plain images (about 0.6 ms). No surfaces are made or freed while
  the battle is on.
- The crash note now names each step of a repair (drawing, normal map, copying).

## v0.65 (2026-11-12)
Tank main gun settings.
- The Legion tank's lumen lance beam now holds for 4 seconds instead of 1.3, doing the same harm in
  all (to armour, walls and men), spread over the longer beam. If its target dies the beam swings on
  to the next one, or holds where it is, instead of sweeping round with the hull.
- New "Gun (V)" button: switches a selected tank's main gun setting.
  - Legion: Beam (anti-armour, melts walls) or Pulse (four quick bolts every ~2.4 s, for men in the open).
  - Sworn: AP (a piercing fusion bolt, harder hitting against armour than before, small burst) or HE
    (a wide blast for infantry and walls, little use against tanks).
  - Changing over takes the crew 1.5 s. The squad list shows the setting next to the hull.
- The computer's tanks pick for themselves: the anti-armour setting while an enemy vehicle is in sight
  and range (and for 15 s after), otherwise the anti-infantry one.

## v0.64 (2026-11-12)
Fix for the phone crash a few minutes into a battle.
- Every patch of map repainted after damage (walls hit, shell holes, burnt or crushed bushes) kept two
  off-screen drawing surfaces alive until the battle ended. In a long fight these piled up until the
  phone ran out of graphics memory, crashing while it painted the next repair.
- Now only the most recent repairs stay live (16 on phones, 64 elsewhere); older ones are copied into
  plain images (about 0.3 ms each, one per frame) and their surfaces freed, so memory stays flat.
- The crash note (Options, ?debug) now says when a map repair was being painted, with how many are
  live and stored, and the in-battle note adds the graphics memory in use.

## v0.63 (2026-11-12)
Vehicles: new looks, handling, and guns that hit hard.
- Handling: vehicles gather speed and slow down smoothly (braking to stop on the spot) instead of
  starting and stopping dead; they turn while moving, slowing through a turn and only pivoting on the
  spot when they need to turn hard; they take corners smoothly; and for a short move to somewhere
  behind them they back up rather than turning all the way round.
- Redrawn in detail: tracks with tread plates running round, the drive sprocket and idler at the ends.
  Legion vehicles: slab-sided riveted olive steel, a sloped glacis catching the light, fenders with
  jerrycans and a toolbox, spare track links, caged headlamps, the driver's hatch, an engine deck with
  its grille and twin glowing exhausts; the carrier's two big roof hatches, its ramp and aerial. Sworn
  vehicles: crimson armour in angled gothic plates, studded skirts edged in gold over the tracks, ribs of
  gold filigree, a bone-white prow, glowing vents, an oath scroll and the sunburst sigil. Turrets: the
  Legion's slab-sided with a mantlet, the commander's cupola and periscopes, smoke dischargers and a whip
  aerial; the Sworn's a faceted gothic dome with a gold rim and red sensor lenses. Hull guns sit in ball
  mounts (three barrels for the rotor cannon). Damage shows as scorch marks and bright gouges.
- The Legion tank's main gun is now a lumen lance: a searing beam held for over a second, tracking its
  target. It burns men in its path, cuts into vehicles, melts through walls (so it can still breach
  them), and sets alight anything that burns where it lands. It passes over its own side.
- The Sworn tank's fusion cannon (and any main gun) now fires with a great flash and a cone of fire out of
  the muzzle, a shockwave ring racing outward, gunsmoke, dust kicked up round the hull, the tank rocking
  back, and the camera shaking if you're close.
- Vehicles' machine guns and rotor cannons are on steady mounts: more accurate than infantry's, so
  they're dangerous to men in the open.
- In test battles the Legion wins about two in three (much as before).

## v0.62 (2026-11-12)
- Bunkers have two sloping concrete buttresses braced against each side wall.
- The white lintel line over the bunker doorway is gone.

## v0.61 (2026-11-12)
- Bunker roofs: the sandbags along the edges are proper bags now, in two staggered rows like the
  sandbag walls (rounded, seamed, tied off, lit along one edge), with a gap over the doorway.
- The doorway stands out from above: a dark opening in the back wall with steps going down, under a
  pale concrete lintel between two posts.
- The ledge over the firing slit is a bright, sunlit concrete lip now (it read as a shadow), with the
  slit in deep shade beyond it.

## v0.60 (2026-11-12)
- Bunkers show which way they face with their roof on: the roof juts out over the firing slit, so
  there's a deep band of shade along the front under a pale concrete lip, and a short sandbag blast
  wall stands a step outside the doorway at the back (open at both ends).
- Awnings over shops and taverns are no longer striped: faded, grimy canvas in dull colours with
  sagging folds, or (about a third of them) corrugated tin streaked with rust.
- The painted name boards on the roofs are gone (lettering seen at an angle from straight above didn't
  work); instead a small sign board on an iron bracket juts out over the street from the front wall.

## v0.59 (2026-11-12)
Bunkers.
- Small concrete bunkers out on the approaches of the defended places: two by the chapel (east and
  west) and one by each other fortified building, facing the enemy's approach. Thick walls of dark
  military concrete take about three times as much to break as a building's, and the roof shrugs off
  most shell damage.
- A long firing slit runs along the front wall: men firing out of it are in much better cover than at an
  ordinary window (and the computer's men seek it out). A doorway at the back faces what the bunker
  defends.
- Drawn with a flat concrete roof edged with sandbags and an armoured periscope cupola; inside (when the
  roof fades), ammunition boxes, a bench and a field telephone.
- In test battles the balance is unchanged (the Legion wins a little over half).

## v0.58 (2026-11-12)
Defences that defend something, and trenches.
- Fortifications are now built round what's worth holding: the chapel, and two or three key buildings
  (warehouses, taverns, offices, works). Each has fighting positions out on its approaches: sandbag
  rings, arcs and straight walls (often at an angle), all facing outward, with their way in at the back,
  towards what they defend, and barbed wire strung in front. The chapel is ringed on all sides; other
  buildings are fortified on the side facing the nearer enemy. Barricades block the streets leading in,
  each with a gap. The scattered sandbags, barricades and wire in random places are gone.
- Trench lines (Options: "Trench lines dug across the battlefield", off by default): a zig-zag fire
  trench across the battlefield in front of each side's start, communication trenches running back
  from it, and a trench round the chapel square. Men in a trench are in good cover and hard to spot
  (and very hard to hit lying down in one); moving along one is a little slow. Vehicles can't cross a
  trench: the streets and causeways left in the lines get them through. Drawn with shored walls,
  duckboards, puddles and the spoil heaped along the lip; brown in the Cover view.
- Close combat against men who are pinned or lying Down is a little less one-sided: they still get no
  chance to fend off blows and are easier to hit, but some blows still glance off, and only heavy
  blades do extra damage to them. Raiders' knives and sabres cut through armour less easily. (The
  Raiders were killing the Sworn's pinned men wholesale.)
- In test battles the Legion now wins a little over half on the Old Town map (it was winning three in
  four); with trench lines on, the Legion wins about three in four.

## v0.57 (2026-11-12)
Heavy industry, statues, a grander chapel, and fires that catch.
- Heavy industry blocks: a big warehouse (corrugated roof with a strip of skylights down the ridge,
  aisles of stacked crates inside you can take cover behind) and a yard with storage tanks, brick
  furnace houses with tall stacks, crate stacks (cover) and a railway siding with a goods wagon on it.
  Tanks, furnaces and wagons are solid: they block movement and sight like a wall.
- A choice of battlefield (Options): Old Town (homes, shops, taverns, parks; the odd industrial
  block), Foundry District (mostly warehouses, works compounds and machinery yards), or either at
  random.
- Statues of saints on stepped plinths (pale stone or old bronze, with a sword or a cupped candle):
  four flanking the chapel's west and east doors, and one or two in each park. They're solid too.
- The chapel's roof: an octagonal tower at the west end rising to a lead spire with a gilded finial,
  throwing a long shadow, gilded cresting along the ridge, and pinnacles at the corners.
- The Pyre Warden's flames set things alight: bushes, hedges, crates, wooden barricades and the
  furnishings of rooms catch and burn for 20-35 seconds (fire, smoke and firelight), occasionally
  spreading to a neighbour, then go out. Bushes and hedges burn away to charred stumps and ash,
  crates and barricades are destroyed, rooms are left scorched. Anyone standing in a fire is
  frightened, and now and then burnt.
- Maps from a given seed are laid out a little differently again.
- In test battles on the Old Town map the Legion now wins about three in four (it was a little over half).

## v0.56 (2026-11-12)
A town people lived in.
- Every building was something before the war: a home, a shop, a tavern, an office or an industrial
  works (the walled compounds hold works).
- Inside (seen when the roof fades as your troops come near): homes have beds, dressers, stoves,
  tables and chairs and worn rugs; shops have shelves of goods, counters and crates; taverns a bar
  lined with bottles, barrels and round tables; offices filing cabinets, desks and strewn papers;
  works have machines with flywheels and dials, pipes along the walls, barrels, crates and oil stains.
- Outside: striped awnings over shop and tavern fronts, washing lines in the yards behind homes, and
  barrels and crates stacked round the works.
- Roofs to match: corrugated iron with rust and big brick chimneys on the works, dark tar roofs with
  skylights on shops, concrete on offices, old clay tiles on taverns, slate on homes. Shops, taverns
  and works have a painted sign over the front facing the street (Candle & Censer, The Drowned Saint,
  Vell Ironworks...). Smoke curls from the chimneys of the works, taverns and some homes (not on
  phones).
- All of it is scenery: it doesn't change cover or movement. Maps from a given seed are laid out a
  little differently from before.

## v0.55 (2026-11-12)
Leaning out round cover.
- A man with a wall in front of him, while his squad is fighting, now looks for a shot by leaning out
  to either side, and if he finds one, leans out and fires (before, a man whose view was blocked
  just waited). He stays leaned out for the whole burst.
- It's clear on screen: he leans further out, his body twists round the corner and stretches from
  where he's standing (his shadow stays there) to where he looks out.
- Leaning out is a risk: while he's out, enemies can see and shoot him there, with only part of the
  wall's cover. Shots snatched this way are less accurate than from a steady position.
- In test battles men lean out a few hundred times a battle; the balance and battle length are
  unchanged.

## v0.54 (2026-11-12)
Seeing cover, sight and range.
- Cover view (the Cover button, or C on a PC): colours the ground by what it gives your men. Green:
  low cover (sandbags, barricades, low walls) they can fire over. Blue: windows, cover they can shoot
  through. White: standing walls and wrecks that block sight, shots and movement. Yellow: rubble and
  craters, some cover. Olive: bushes and hedges. Red crosses: barbed wire. A collapsed wall shows no
  colour at all, so it's easy to tell what's still standing. A key to the colours shows at the top
  while it's on. It also comes on by itself while you drag out a move order.
- A selected squad (one or two at a time) shows what it can see: a shaded area out to sight range,
  cut off by walls, wrecks, hedges and smoke, with a fainter ring inside it where they can still pick
  out enemies keeping still in cover. An orange ring, labelled, marks the reach of each of its weapons.

## v0.53 (2026-11-12)
Longer, more tactical battles (around 8-10 minutes instead of 2-3).
- Shooting hits far less often (all weapons), and fewer of the hits that land wound: most only graze
  a man or tear through his kit. Misses and grazes still frighten men, so fire pins them down as
  much as ever; it just kills much more slowly.
- Fewer blows in close combat wound (except on men pinned or lying Down).
- Nerve drains more slowly under fire, and men who break can rally: once clear of the fire they
  recover quickly and stop running instead of always fleeing the field.
- Holding the chapel unchallenged now takes 4 minutes to win (was 3), and a side is beaten when
  fewer than 15% of its men are still fighting (was 20%).
- In computer-v-computer test battles: about 8-9 minutes on average (from about 2.5), and the
  Legion now wins a little over half (they were winning about a quarter), mostly by holding the chapel.

## v0.52 (2026-11-12)
- Phones: far fewer combat lights, to stop the Android app crashing in heavy firefights. Every round
  fired used to light up a muzzle flash and a light travelling with it, and with the heavy guns'
  long bursts all 40 lights were lit at once, each making the phone redraw the lit map. Phones now
  have 8 lights, a muzzle flash for about one round in three and no travelling lights (explosions,
  fires and flashes still light up). PCs are unchanged.
- The Android app now notes what it's doing every 5 seconds of a battle (lights, tracers, marks on
  the ground). If a game doesn't finish, Options shows where it stopped, to help track down crashes.

## v0.51 (2026-11-12)
- Android: back to preparing the battlefield one map tile at a time. Four at once (v0.50) made the
  app crash as the battle map loaded, presumably running out of graphics memory. The menus and
  options from v0.50 stay; choosing lower map detail in Options is the way to load faster.

## v0.50 (2026-11-12)
Options, a battle menu, and quicker loading on Android.
- The Android app prepares the battlefield four map tiles at a time instead of one (the one-at-a-time
  pace is only needed in a phone's web browser, which otherwise runs out of graphics memory).
- Options (on the title screen, and in the battle menu): map detail (high, medium or low: lower
  prepares the battlefield faster), wall shadows from fires and explosions (off by default on phones),
  normal maps, combat lights and moonlight, and sound. They're saved on the device. Applying them
  prepares the battlefield again (restarting the battle if one is going).
- A Menu button (Esc on a PC) pauses the battle and offers: Resume, Restart this battle (the same
  battlefield and side), New battle (back to the title screen) and Options.

## v0.49 (2026-11-12)
Smoother, and Windows and Android versions.
- Much less work drawing soldiers: each man is only redrawn when how he looks changes (turning,
  stance, firing, being hit or selected), and a walking man's stride is redrawn a few times a
  second rather than every frame. With the whole army on the move this cuts the drawing work to
  about a quarter, which was what made the game stutter when everyone moved at once. Zoomed right
  out, soldiers are drawn simply.
- Windows and Android versions are built automatically with every update and put on the
  repository's "Latest build" release (Releases, on the GitHub page). Windows: unzip and run
  StarFront.exe. Android: open the release page on the phone, download the .apk and open it.

## v0.48 (2026-11-12)
The Legion's new look, heavy guns that hose, selection while paused.
- The Legion are redrawn in detail like the Sworn: long greatcoats with their skirts flaring
  behind, webbing straps and ammunition pouches, a pack with a rolled blanket, sleeves and gloved
  hands on the weapon, and a steel helmet with a brim over goggles and a rebreather mask whose hose
  runs back to the pack. Sergeants wear a red sash and a gilded crest; raiders have no packs,
  darker coats and bandoliers. Weapons redrawn: lumen rifles with wooden stocks and a glowing power
  cell, the heavy stubber with its ammo box, the lance launcher carried over the shoulder with its
  warhead showing.
- Heavy guns now fire long, sustained streams: a dozen (Legion) or ten (Sworn) rounds a burst, a
  new burst every second or so, five bursts to a load before the loader changes it. Each round is
  less accurate, but the sheer volume pins men down. Their reach is longer (about 38 cells), a set-up
  gun covers a wider arc and keeps to targets inside it, and a gun team watching its arc spots men in
  cover further off, so they find targets far more often. New, longer burst sounds.
- Selecting soldiers while the game is paused now shows the green selection rings straight away.

## v0.47 (2026-11-12)
Tougher troops, clearer heavy guns, new look for the Sworn.
- Everyone is a little harder to kill: about three hits in ten that would have wounded (from
  shots, bursts, blasts and flames) now only graze a man or tear through his kit. He isn't hurt
  but it frightens him, so fire pins men down more and kills them less. Battles last about a
  quarter longer. (Close combat is as deadly as before.)
- Heavy guns are much easier to see: longer and thicker, in lighter metal with a dark outline,
  a perforated cooling jacket, a carry handle, a muzzle brake, a shadow under them and a bigger
  tripod. The Sworn gun has an ammunition box with its belt feeding in; the Legion's a glowing lens
  and a power cable.
- The Sworn are redrawn in much more detail: a power plant on their backs with glowing exhausts
  and cooling vanes, a sculpted breastplate with their sunburst sigil, great rounded shoulder plates
  rimmed in gold (the sigil on the left, a rank stripe for leaders), armoured arms holding the weapon,
  and a helmet with a grilled faceplate and glowing eye lenses. Leaders wear a cloak with a gilded
  hem and a red crest. Every weapon is redrawn too (drum-fed carbines, triple-barrelled rotor cannons,
  fusion carbines with glowing coils), the Pyre Warden carries twin fuel tanks, and the heavy-armoured
  warriors are bulkier with extra plates and an armoured collar. Wounded Sworn show gouges and
  scorching on their armour.
- Balance: in test battles the Legion now wins about one in four (was about one in six).

## v0.46 (2026-11-12)
A proper city to fight in.
- The map is laid out like a city: four avenues running north-south and two cross streets, with
  pavements along them and kerbs that stop at the junctions. The chapel stands in a paved square
  in the middle. Each city block between the streets is one of:
  - built up: rows of buildings facing the streets, with alleys between them and yards behind;
  - a park: dead grass, gravel paths, clumps of bushes and hedges, a low wall (or a hedge) round it;
  - a walled compound: a tall wall round the block with vehicle-wide gates and a breach or two,
    usually with a building inside;
  - a bombed-out lot of rubble and craters.
  The deployment strips at either end stay open. Burnt-out vehicles now mostly lie in the streets.
- Sandbags and barricades can run at angles as well as straight, and there are a few ring-shaped
  sandbagged positions (with angled sides and a way in at the back) with barbed wire in front.
- New ground:
  - Bushes: a man keeping still in them is hard to spot, and they spoil aim a little.
  - Hedges: block sight completely; men can push through, slowly.
  - Barbed wire: no cover, and very slow to get through (men path round it if they can).
  Vehicles flatten all three as they drive over them, and shell bursts blow them apart.

## v0.45 (2026-11-12)
Tracks, running men down, and more blood.
- Vehicles leave track marks in the dirt wherever they drive (two treads with the plates' imprint).
- Vehicles shove men out of their way. Driving fast (a carrier at normal speed, a tank in Assault)
  into enemy soldiers, they knock them down and can kill them; the crews steer round their own men.
- Blood sprays much further from a hit, so it's easier to see, and a man shot or cut down with a
  wall close behind him splashes it up the wall (a splat, droplets and runs).

## v0.44 (2026-11-12)
- The Pyre Warden's flame jet looks like fire now: soft billowing flames with a hot yellow core near
  the nozzle, orange further out and smoky red at the edges, instead of a flat yellow wedge.

## v0.43 (2026-11-12)
Grenade fix, two heavy Sworn warriors, more Legion heavy guns.
- Grenades no longer blow up the men who threw them. Before, a man with a wall right in front of
  him would throw straight into it and it dropped at his feet. Now only a man with a clear throw
  does it (the squad moves up to find one if needed), nobody throws a frag or tank-breaker so
  close that he or a friend is in the blast, and a throw's scatter can't land it at his feet.
- New for the Sworn, both in very heavy armour (four wounds, hard to hurt with rifles) but slow:
  - Pyre Warden: a flame projector. Each jet fills a narrow cone out to about 7 cells, licks round
    cover, burns everyone in it and terrifies them. Walls stop it.
  - Bastion Brother: a hail cannon, a multi-barrelled gun that spins up and sprays ten rounds.
- The Legion now has three Heavy Gun Teams.
- Balance: in test battles the Legion still wins about one in six, as before.

## v0.42 (2026-11-12)
Heavy Gun Team crews.
- The gunner works the gun; the loader changes the ammunition. A load lasts six bursts, then the
  loader swaps in a new belt or power cell in about 3 seconds. Without him (dead, pinned, fighting
  or away from the gun) the gunner takes about 7.5 seconds. The squad card shows "Reloading".
- The loader stays at the gunner's shoulder instead of finding his own cover.
- (Replaces the old rule that the gun simply fired slower without its loader.)

## v0.41 (2026-11-12)
Heavy Gun Teams.
- Each side gets a two-man Heavy Gun Team: a gunner and a loader. The Legion's heavy lumen gun
  fires bursts of searing laser bolts; the Sworn's heavy mass-reactive gun fires bursts of
  exploding rounds.
- The gun has to be set up to fire well. Stopped next to a window, low cover, rubble or a wall
  edge (or in a crater), or with the team in the Down stance, the gunner sets it on its tripod
  over about 2.5 seconds (longer without his loader). Set up, it's far more accurate (about six
  times as accurate as firing it loose); it can't be fired at all on the move.
- A set-up gun covers an arc in front of it; a target well outside it (or a Face order well away)
  means shifting the gun round first, which takes a moment. Moving packs it up.
- Without the loader beside him the gunner fires more slowly. If the gunner falls, the loader
  picks up the gun.
- The squad card shows "Setting up" and "Set up". The computer stops its team in range of the
  enemy and sets up, lying Down if there's nothing to rest the gun on.
- The Sworn gun crew wear lighter armour than other Sworn (two wounds each) to keep the sides
  balanced.

## v0.40 (2026-11-12)
- Crash tracking: the game notes how far it got every 20 seconds during a battle too (not just
  while loading). Add `?debug` to the address to see where the last visit got to on the title
  screen (hidden otherwise).

## v0.39 (2026-11-12)
- The version on the title screen is now a link: click it for a short "What's new" summary of
  the game's improvements (scripts/whats_new.gd).
- Removed the orange note on the title screen about where the last visit stopped loading.

## v0.38 (2026-11-12)
Grenades, and close combat that punishes men on the ground.
- Grenades: press Grenade (T on a PC), then click or tap a spot. Each selected squad throws what
  suits it: tank-breaker charges at enemy armour, frag grenades at enemy infantry, and smoke
  grenades on open ground (two side by side, a screen across the line of sight). If they're too
  far away they move up until a man with the right grenade can reach (about 9 cells), then throw.
  A new move order cancels a throw that hasn't happened yet.
- Most men carry one or two: conscripts a frag, sergeants and champions smoke, lancers and
  breachers a tank-breaker, raiders and Sworn brothers a frag and a tank-breaker. The squad cards
  show what's left (F frag, T tank-breaker, S smoke). Gunners and cannoneers carry none.
- Smoke screens last about half a minute and block sight and shots through them (men can still
  see each other at very close range).
- While picking a spot (PC), rings show how far your men can throw and the marker says what
  would be thrown there.
- The computer throws tank-breakers at armour in reach, and frags at infantry nearby, more
  often when they're dug in or lying low.
- Close combat: men who are pinned, or lying flat in the Down stance, can't fend off blows.
  Assault troops hit them far more often, blades wound them more deeply, and charges into them
  rattle them more. Assault troops go for men on the ground first. Fighting back from the
  ground is slow and clumsy, so get up (turn off Down) when blades are coming.

## v0.37 (2026-11-12)
Close combat and assault squads.
- New Legion Raider Squad: eight fast trench raiders with short-ranged ripper guns, trench
  knives and a sergeant with a hook sabre.
- New Sworn Oathblade Talon: three armoured warriors with pistols and crackling edict blades
  (a two-handed greatblade for their champion). Few, but deadly up close.
- Assault troops charge any enemy foot soldier who comes within about 8 cells (if there's a
  short way to him and they're not in the Down stance). Men charging in are a little harder to
  hit, and their first blow lands harder. Crashing into the enemy rattles them.
- Anyone else who ends up at arm's length fights with the butt of his gun. Blades strike faster
  and land more often, and parry blows they see coming. A blow from behind, or on a man pinned
  down, lands more easily. Armour can turn a blow; edict blades cut through most of it.
- Men locked in a fight can't simply walk off (an Assault order lets them break away at a run).
  Others won't shoot at an enemy grappling with one of their own.
- New sounds: ripper gun, pistol, blade clashes, gun-butt blows and the edict blade's crackle.
- The computer's assault squads close in from cover to cover, then rush the last stretch.

## v0.36 (2026-11-12)
Less square roof damage.
- Holes in roofs have ragged, wandering edges with broken slates hanging over them, a dark torn
  lip and a shadow falling into the hole, instead of following the map's square cells.
- Shell damage shows as soft round soot stains and a few scattered missing slates, not dark squares.
- Fires and weapon flashes no longer light the roofs: their light was picking out blocky orange
  patches on the slates. The moonlight still does.
- Fixed errors when lights are switched off (lights=0).

## v0.35 (2026-11-12)
Windows and roofs.
- Building walls now have windows (the chapel has a row of stained-glass ones). Men can see and
  fire through a window, and a man standing just inside one is in good cover against fire from
  outside (a little less than ducking behind solid wall would be, but he can shoot back). Nobody can
  climb through. Windows weaken a wall a little, and they fall with it.
- Buildings have roofs (slate, the chapel old lead) drawn over everything inside. A roof fades
  away while any of your soldiers is inside the building or just outside it, so you can see in.
  Spotted enemies under a roof show as red markers.
- Shells and grenades knock holes in roofs: battered slates first, then torn holes with rafters
  showing. When walls fall away beneath a roof, that part of it collapses.

## v0.34 (2026-11-12)
Flanking.
- Each squad braces against the direction its fight is coming from. Fire from well off that front
  (more than about 60 degrees, most from behind) with no cover in the way hits a little more often
  (up to +25%) and frightens the men more (up to +30% suppression). Cover facing the original
  attackers keeps its full strength. The squad slowly turns to face a sustained new threat, so a
  flank attack pays off for a while rather than for ever. Nothing on screen announces it.
- A squad under sustained fire from two clearly opposite directions recovers from fear a little
  slower and loses its nerve a little faster.
- The computer's squads try it too: a free squad swings round to the side of an enemy another of
  its squads is already fighting.
- Ready for later units: a "steadfast" trait ignores flanking, a "flank_bonus" trait strengthens it.
- Conscripts are a little steadier (morale 70, nerve 1.1), since flanking hurts brittle troops most.

## v0.33 (2026-11-12)
- Fixed squad members getting stuck behind squad-mates who arrived first (worst for the big Sworn):
  a man standing still now steps aside for one who is walking, and a man held up for a moment
  squeezes past.
- Spots picked for a squad's men are always within reach of each other, and lines are spaced a little
  tighter, so squads stay in contact when they arrive.

## v0.32 (2026-11-12)
- "Your will" is now said with the stress on "your", so it no longer sounds like "you will".
- New Sworn death sounds: instead of spoken words, a strained, breaking grunt ("uhh", "aargh" or a
  clenched "ngh") through the helmet vox, then the clank of heavy armour hitting the ground.

## v0.31 (2026-11-12)
- The Sworn answer your orders in a deep, armoured, robotic British voice over the vox: "Confirmed",
  "On our way" or "Your will" for a move, and "On my mark", "Fire!" or "Unleash hell!" when told to
  target an enemy or shell a wall. Sworn infantry grunt as they die.
- The voices are made by `tools/make_voices.py` (a neural text-to-speech voice, then processed).

## v0.30 (2026-11-12)
PC controls brought in line with the phone.
- Right click: move. Shift + right click: add a waypoint (Shift + right-drag adds a line at the end
  of the route).
- Right-drag: spread the squad along the line, in cover. Pause at the end of the line, then keep
  dragging to set the way they'll face.
- Right-drag starting on the selected squad, or on the last waypoint of its route: turn them to face
  that way (at the end of the route if they have one).
- Right click an enemy (focus fire), your carrier (board) or a wall (shell it) as before.
- Scrolling also works by pushing the mouse against the screen edge; the wheel zooms towards the cursor.
- The button bar now shows on PC too, with each button's key (Assault R, Down G, Halt H, Unload U,
  Pause Space, help F1). The help panel starts hidden; the ? button shows it.

## v0.29 (2026-11-12)
- Fixed every infantry weapon playing the Legion's laser sound: the Sworn's carbines and rotor cannon,
  the stubbers, lance rockets and fusion carbines now make their own sounds.
- Fixed squads leaving men behind: pinned soldiers ignored move orders, so part of a squad walked off
  and lost contact. Pinned men given an order now crawl after the squad (unless the fire is very
  heavy), the order steadies them a little, and a man who gets out of contact ahead of slower
  squad-mates waits for them to catch up.
- No time limit on the battle for now (win by holding the chapel or breaking the enemy).

## v0.28 (2026-11-11)
Sound changes.
- Armour hits are now a heavy thud on a hollow hull, with booming hull tones ringing inside it.
- Bullet weapons (stubbers, carbines, rotor and tank cannon) have their own ricochet: a sharp crack
  and a gritty, tumbling whizz. Lumen and fusion weapons keep the electric whine.
- Vehicle engines are lower and heavier, and groan as they pull away from a standstill.

## v0.27 (2026-11-11)
Sound.
- Sound effects, made from scratch by `tools/make_sounds.py` (no recordings): heavy explosions with
  rumble and falling debris, the tank's siege cannon echoing round the ruins, crackling fusion zaps,
  the Legion's lumen rifles popping, stubbers rattling, the Sworn's mass-reactive carbines firing
  rapid bursts with the bolts bursting downrange, the rotor cannon spinning up, lance rockets
  whooshing off, ricochet whines, rounds clanging off armour, and walls collapsing into rubble.
- Tanks and carriers rumble and clatter, revving up when they move (the tank deeper than the carrier).
- Sounds come from where things happen on the map: they pan and fade with distance from the camera.
- The Sworn's mass-reactive carbines now fire 4-round bursts (same firepower overall).
- `?sound=0` in the web address turns sound off.

## v0.26 (2026-11-11)
More battle effects.
- Ricochets: shots glancing off armour, walls and cover sometimes fly off as a bright streak.
- Blood: a hit sprays droplets and streaks away from the shooter, and wounded men leave smears as
  they move. Each body lies in its own pool, irregular in shape and size, sometimes with a smear or
  spatter around it.
- Small burn marks where shots strike the ground (more from heavy weapons).
- More smoke: shell bursts leave smoke hanging about, heavy weapons give a puff of gunsmoke, and
  burning wrecks smoke more.
- Ground marks are redrawn at most four times a second, and the oldest small ones are cleared once
  there are 700, so long battles don't slow down.

## v0.25 (2026-11-11)
Stances.
- Soldiers in cover now kneel (knee forward, foot tucked behind, lower outline), and a man firing
  from behind a wall corner or wreck leans out to the open side to take his shots, then ducks back.
- New Down stance (button on phones, G on PC): the squad lies flat, with legs stretched out behind.
  Flat men aim better (+25%), are harder to hit (-30%, and -30% more in rubble or a crater) and
  harder to spot until they fire. Anyone behind waist-high cover stays kneeling so he can see over it.
  Squads in the Down stance crawl slowly when ordered to move.
- Run is now Assault (button on phones, R on PC): faster movement, and men fire on the move, but
  badly until they stop. Turning it on or off with squads selected changes the orders they are
  already carrying out too. Assault and Down cancel each other.

## v0.24 (2026-11-11)
- When hold-dragging a line for a squad to spread along, pause at the end of the line: it locks
  (a blue ring shows) and further dragging sets the way they'll face, without lifting your finger.

## v0.23 (2026-11-11)
- Tapping a carrier selects it straight away instead of waiting to see if a double tap follows.
  Double-tapping it still sends the infantry that were selected aboard.

## v0.22 (2026-11-11)
- Hold on your selected squad, then drag: they turn to face that way. If they have a route planned,
  that's the way they'll face when they get to the end of it.
- Hold on the last waypoint of a selected squad's route, then drag: sets the way they'll face there.
- A blue arrow shows the direction while dragging, and the route shows the final facing.
- Hold-drag away from the squad still moves them and spreads them along the drag.

## v0.21 (2026-11-11)
- Fixed the game freezing for a moment when a big explosion hits a wall. Instead of repainting
  whole 20x20-cell map tiles (and copying them back from the graphics chip), only small 5x5-cell
  patches around the damage are repainted, one per frame, and laid over the map. In testing the
  stall per shell dropped from about 200 ms to about 40 ms.

## v0.20 (2026-11-11)
- Hold, then drag to move a squad and spread it along the drag (a ring shows when the hold has
  registered). Holding and letting go without dragging still adds a waypoint. Tap-then-drag scrolls.
- Tapping your carrier selects it. Double-tap it with infantry selected to make them climb aboard.

## v0.19 (2026-11-11)
Touch controls reworked.
- Drag always scrolls the map, even with a squad selected.
- Double-tap the ground: move there. Tap, then drag: move there, spread out along the drag.
- Tap and hold the ground: add a waypoint; hold again for more, and finish the route with a
  double-tap or tap-drag. The route shows as numbered points, and the squad follows it in order.
- The first order after selecting a squad replaces its old orders; waypoints then add on.

## v0.18 (2026-11-11)
- On phones the first tap switches the browser to full screen (no address bar) and locks it to
  landscape. Browsers only allow full screen after a tap, so it can't happen on load.
- The web version can be installed: Chrome's "Add to Home screen" gives a StarFront icon that always
  opens full screen, in landscape.

## v0.17 (2026-11-11)
- Double-tap the ground with a squad selected to move it there (dragging still works too). A lone
  tap on empty ground still clears the selection, just after a moment's wait for a second tap.
- Tapping a squad's card selects it and glides the camera over to it.

## v0.16 (2026-11-11)
- Loading screen: the menu shows straight away over a dark backdrop with a loading bar, and the
  battlefield only fades in once it is fully drawn. Picking a side before then starts the battle as
  soon as loading finishes.

## v0.15 (2026-11-11)
Touch controls refined.
- Tapping a soldier or vehicle always selects its squad (it no longer toggles off).
- Moving now always takes a drag: with a squad selected, drag to where it should go (infantry line
  up along the drag in cover; vehicles drive to where the drag ends).
- Tapping empty ground clears the selection, so a one-finger drag then scrolls the map. Taps on an
  enemy (focus fire) or a wall (shell it, with a tank or lance team) still give orders.
- Orders can be given while paused, and while paused every squad's planned route is shown.

## v0.14 (2026-11-11)
- Phones draw the detailed map one tile per frame with a short pause between (desktop still does
  four), since `?safe` showed the crash happens while drawing map tiles. `?batch=1/2/4/8` overrides it.

## v0.13 (2026-11-11)
More phone crash hunting.
- Turned off 2D anti-aliasing in the project: the renderer used on the web doesn't support it, and it
  may upset phone graphics chips.
- `?safe` now goes further: no detailed map at all (a plain flat one, `?bake=0` on its own), and fire
  lights off too. If that runs on a phone, the detailed map preparation is the problem.
- The crash breadcrumbs now note each step of preparing the map, and keep ticking while the menu is up.

## v0.12 (2026-11-11)
Finding what crashes phones.
- Graphics switches in the web address: `?safe` (everything heavy off), or one at a time with
  `?shadows=0/1`, `?normals=0`, `?lights=0`, `?detail=low/medium`. The menu shows what's in use.
- Wall shadows from fires and explosions are off by default on phones (`?shadows=1` turns them on).
- The game remembers in the browser how far it got; if the last visit stopped early, the menu says
  where, so a crash on a phone can be tracked down.

## v0.11 (2026-11-11)
Phone fixes.
- The map is now prepared four tiles at a time instead of all forty at once. Doing them all together
  needed a big burst of graphics memory that made a phone's browser give up ("WebGL context lost").
- Map detail can be chosen from the web address: add `?detail=medium` or `?detail=low` for phones
  that still struggle (full detail is the default).
- Fire, smoke, dust and ash are drawn by the game itself: Godot's built-in particles lost their red
  in web browsers, so ash showed up cyan and flames green.

## v0.10 (2026-11-11)
Play it on a phone.
- A web version, built and published to GitHub Pages automatically on every push, playable in a
  phone's browser (full detail kept for now).
- Touch controls, switched on automatically on touch screens: tap a soldier to select his squad
  (tap again to deselect), tap the ground to move, drag to line a selected squad up in cover (the
  preview shows where each man goes), drag with nothing selected or use two fingers to scroll,
  pinch to zoom. Tap an enemy to focus fire, your carrier to board, a wall to shell it.
- A button bar: Run, Face (then tap where to look), Pick (then tap single soldiers), Halt,
  Unload, Squads (show or hide the squad cards), Pause and help.
- On phones the interface is laid out for a smaller screen so text and buttons are a usable size.
- The camera no longer shows the empty space past the edge of the map, and a battle starts
  looking at your own troops. "Preparing the battlefield..." shows while the map is drawn.

## v0.09 (2026-11-11)
Cover and squad control.
- New low cover: sandbag emplacements (lines, L-shapes and horseshoes), steel-and-plank barricades
  across the roads and in the open, and stretches of the ruins' walls crumbled to waist height.
  It stops most fire from its far side (sandbags best, then low walls, then barricades) but troops
  can see and shoot over it. Infantry can clamber over it slowly; vehicles go round.
- Low cover is tougher than a full wall: it takes more shelling to destroy, and shots that miss a
  man behind it chew into it (sandbags burst, planks splinter) until it gives way. What's left is
  drawn as burst bags, broken planks or chunks of concrete.
- Troops use cover: when they move they pick spots behind cover facing the threat, idle men caught
  in the open hop into nearby cover, and men in cover crouch.
- Right-drag to line a squad up along the line you draw: each man snaps to cover near his spot and
  they face away from where they came from. A preview shows where each man will go (green = in cover).
  Several selected squads share the line out between them.
- Ctrl + right-click sets the direction a squad watches; they prefer targets in that arc.
- Alt + click picks out individual soldiers so you can move just them.
- Squad coherency, as in Epik: every man must stay within reach of a squad-mate. Orders to picked-out
  men are limited to keep that, and stragglers make their way back. Selected squads show their links
  (red when a man is out of contact).
- Balance: Legion rifles a little more accurate, Sworn carbines a little less, Sworn armour a little
  thinner (computer v computer was about 70% Sworn wins; now about even).

## v0.08 (2026-11-11)
Normal-mapped lighting.
- Every map tile now has a normal map, worked out from a height pass (raised walls with sloping
  front faces, rubble mounds, sunken craters, wreck hulls) plus the fine detail in the tile's colours
  (stones, cracks, slab edges). Lights now pick out the relief: the side of a rubble heap facing a
  fire glows while the far side stays dark, wall faces light up only from in front, and stones and
  crater rims catch the light.
- Lights now have a height (fires stand above the ground, bolts skim low, big explosions come from
  higher up), so they strike surfaces at an angle.
- A faint cold moonlight from the north-west shows the relief across the whole map.
- Wall shadows now match the raised tops of the walls, so a light in front of a wall reaches its face.

## v0.07 (2026-11-11)
Lighting, soot and smoke.
- The battlefield is darker, and combat lights it up: muzzle flashes, laser bolts and tracers that
  light the ground as they fly, rockets with a moving glow, and explosions that flare and fade.
  Exploding vehicles light up the whole area.
- Walls cast shadows: fires and explosions throw shadows past them, and light spills through
  doorways and breaches.
- Shelled walls are blackened with soot, scorch streaks and shrapnel pits. Footings of walls
  that were blown down are scorched too.
- Hit walls smoulder, with smoke rising for 20-35 seconds; collapsing walls throw up a dust cloud.
- Pausing now freezes flashes, tracers and explosions instead of letting them fade.

## v0.06 (2026-11-11)
Concrete walls.
- Walls are now cast concrete instead of bricks: weathered slabs with the same gritty texture as
  the ground, damp and bleached patches, aggregate showing through, panel joints where the formwork
  met, and a front face with rain streaks and tie holes. Each building has its own batch of
  concrete; the chapel's is paler and older.
- Where a wall has collapsed the standing part ends in a torn, jagged edge with rusty reinforcing
  bars sticking out. Damaged walls have chunks blown out showing the rebar inside.
- Collapsed walls leave a broken concrete footing, slab chunks and twisted rebar instead of bricks.

## v0.05 (2026-11-11)
Textured floors and deeper cracks.
- Floor slabs now have a worn stone surface like the ground outside (each slab gets its own patch,
  so no two match), with grain and pitting, bevelled edges, chipped corners and the odd stain of
  soot, damp or old blood. The chapel's marble and the tops of walls get the same treatment, lighter.
- Cracks have depth: a dark gap that is widest in the middle, a lit lip on one side, small chips
  knocked out along it, and branches. Damaged walls use the same cracks.

## v0.04 (2026-11-11)
Ruins that look ruined.
- Where a wall has collapsed, the wall left standing next to it now breaks off raggedly: each course
  of stones stops at a different point, with shadowed broken ends, loose stones hanging off and
  fallen ones lying in the gap.
- Collapsed walls leave their outline behind: a dark footing in line with the rest of the wall, its
  lowest stones broken off unevenly, a few still standing, and masonry thrown out to either side.
- The gaps the ruins start the battle with are drawn the same way, so every building shows the full
  outline of its old walls. The chapel's doorways stay clean.

## v0.03 (2026-11-11)
Sharper battlefield and walls that can be destroyed.
- The map is now painted at twice the detail, in tiles: textured ground with stones, cracks, dead
  grass, puddles and stray bricks; craters with rims, thrown-out earth and water at the bottom;
  roads with kerbs, worn markings and potholes; flagstone floors with soot and cracks; rubble heaps
  with shaded stones, bricks and rebar.
- Walls now look raised: brick coping on top, a shaded front face and lit edges. The chapel has a
  marble floor, a torn red runner, a mosaic sunburst and shattered stained glass.
- Walls can be destroyed. Explosions (tank shells, lance rockets) chip them: first cracks, then
  missing stones, then they collapse into rubble you can walk and see through. Chapel walls are tougher.
- New order: select a tank or the Lance Team and right-click a wall to shell it until it falls.
- Stray shells now burst on the first wall in their way instead of passing through.
- Scorch marks no longer pile up into black blots.

## v0.02 (2026-11-11)
Vehicles.
- Each side gets a troop carrier and a tank: the Legion's Drudge Carrier and Vigil Tank, the
  Sworn's Pilgrim Carrier and Verdict Tank. They drive on tracks, turn before moving, and tank
  turrets swing round to aim.
- Carriers start the battle with a squad inside. Right-click your carrier with infantry selected
  to climb in, press U to unload. Ordering a squad that's aboard drives its carrier. If a carrier
  is destroyed, the men inside bail out, shaken, and some don't make it.
- Armour depends on which side is hit (front, side, rear). Only weapons with enough penetration
  can hurt vehicles; rifles just bounce off.
- New anti-tank infantry: the Legion's Lance Team (rocket launchers) and the Sworn's Breacher Talon
  (short-ranged fusion carbines). The Legion also gets a fourth Conscript Squad.
- Tank guns fire high explosive: blasts that kill, pin and leave scorch marks, and hit friends too.
- Destroyed vehicles become burning wrecks that block movement and sight.
- Fix: dead soldiers were hidden under the map; their bodies now stay on the battlefield.

## v0.01 (2026-11-11)
First playable prototype.
- Godot 4 project with a procedurally generated ruined city: buildings, a central chapel, craters,
  rubble, burning wrecks with smoke and firelight, and falling ash.
- Two factions: Dominion Legion (4 squads of conscripts) and The Sworn (3 talons of armoured warrior-monks).
- Squad orders (move, run, focus fire, halt), soldiers that pick cover near their destination.
- Line of sight with fog of war, cover, suppression, pinning, morale and routing.
- Computer opponent that advances on the chapel and fights from cover.
- Win by holding the chapel, breaking the enemy, or holding it when time runs out.
- Headless autotest and screenshot mode for testing.
