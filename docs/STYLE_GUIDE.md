# StarFront style guide

A brief for anyone making art, sound or writing for the game, including prompts for AI image tools.
StarFront is an original setting: gothic, grim and industrial, in the same broad genre as other
grimdark science fiction, but every name, faction, emblem and design is our own.

## The world
Humanity's worlds are ruled by the **Dominion**, a vast, ancient and decaying empire held together
by faith, bureaucracy and endless war. Its cities are **hives**: kilometre-high stacks of factories,
cathedrals and slums. The first battles take place in the ruins of the hive-city of **Vell**, fought
over street by street.

## Look and feel
- **Gothic industrial:** pointed arches, buttresses, statues of saints with their faces worn away,
  pipework and cabling bolted onto old stone. Buildings are mostly cast concrete ("ferrocrete"),
  weathered and stained, breaking into slabs and twisted rebar rather than bricks.
- **Ruin everywhere:** collapsed floors, craters, scorched rubble, burnt-out vehicles, drifting ash and smoke.
- **Colours:** mostly ash grey, soot, rust, bone and dull bronze. Strong colour is rare and means
  something: firelight, weapon glow, faction colours, stained glass.
- **Light:** low and moody, with warm pools from fires and cold blue-white from energy weapons.
- **Camera:** straight top-down (or very slightly angled) at about 2-3 cm of screen per soldier.
  Silhouettes must read clearly from above: heads, shoulders, weapons and packs.

## Factions

### Dominion Legion
Mass conscript infantry raised from the hives.
- Long drab olive greatcoats, dark helmets with rebreather masks and goggles, bedrolls and packs.
- Lumen rifles (long, simple energy rifles with an orange-red beam), heavy stubbers (belt-fed guns).
- Sergeants: a brass crest on the helmet. Officers: peaked caps and long coats.
- Accent colour: olive with dull brass. Their emblem is a **seven-pointed sunburst**.
- Feel: numerous, tired, frightened, brave in groups.

### The Sworn
Small orders of warrior-monks in heavy powered armour, each bound to a lifelong oath.
- Jointed deep-red plate over a dark undersuit, close-fitting layered shoulder plates with steel edges,
  beaked helmets with a narrow glowing red eye slit, a ribbed power pack on the back with orange vents.
- Mass-reactive carbines (short, heavy guns with blue-white tracers) and rotor cannons.
- Champions wear a tattered bone-coloured cape and carry oath scrolls on chains.
- Emblem: a **broken chain inside a circle**.
- Feel: few, slow, relentless, almost impossible to break.

### Vehicles
All tracked, heavy and old: riveted plates, patched armour, smoke and soot.
- **Drudge Carrier (Legion):** a boxy olive troop carrier with roof hatches, a rear ramp, a pintle
  stubber and the sunburst on its nose. Carries a full conscript squad.
- **Goliath (Legion):** a stepped green fortress on two long track units, firing galleries down both sides, a tall keep at the
  front with an octagonal turret and one great cannon reaching out past the nose, twin stubbers swinging out of bays in its sides, and an electric blue shield. The biggest thing on the field.
- **Vigil Tank (Legion):** a slab-sided battle tank with an octagonal turret, a long siege cannon
  with a muzzle brake, a twin stubber in a sponson on each flank, glowing exhausts at the back.
- **Pilgrim Carrier (Sworn):** deep red with bone trim, a pointed bone-coloured prow, an oath scroll
  fixed to the deck and a rotor cannon on the roof. Carries one talon.
- **Verdict Tank (Sworn):** low and broad, with a domed turret, red sensor lenses and a fusion
  cannon ringed with glowing blue coils, and a mass stubber in a sponson on each flank.
- **Kestrel gunship (Legion):** an old armoured ground-attack craft: slab fuselage, stepped cockpit, two
  shoulder turbines, cranked wings with a lift fan in each, one tail boom, guns and rocket pods. Worn olive, soot, bare steel.
- Vehicle sprites: 8 or 16 directions for the hull, a separate turret sprite that rotates freely,
  track animation, a burnt-out wreck version.

### Later factions (ideas)
- **The Hollowed:** a machine cult that rebuilds the dead as cyborg troops. Grey flesh, brass
  machinery, green lenses.
- **The Swarm:** fast alien raiders, chitin and bone, in packs.

## Unit sprites (the plan for real art)
- Make 3D models (or buy and restyle them), animate them, and render them top-down in Blender to
  sprite sheets: **8 facing directions** at 128 x 128 px per frame.
- Animations: idle, walk, run, fire (rifle and heavy weapon), prone/crawl, hit, die (2 variants), corpse.
- A separate shadow pass, and a team-colour mask so one set of sprites can carry different markings.

## Map art
- Ground in 16 px cells, drawn at 2x, but the cells mustn't show: surfaces run raggedly into each other. Muted, dirty,
  close in tone: dried mud, worn tarmac, chipped grey stone. Colour is for what matters (men, vehicles, fire).
- No outlines, no flat fills, no bright flecks. Things look solid because they have a height: they cast shadows
  (down and right, as the soldiers do), corners are shaded and slopes catch the light. Never paint a shadow or a lit
  edge by hand.
- Props are baked from 3D models, in the same worn materials as the vehicles. Marks (soot, damp, scorches) are soft.
- Light sources (fires, lamps, burning vehicles) as real 2D lights with flicker.

## Naming
Latin-flavoured, worn-down and bureaucratic for the Dominion (Vell, the Ashen Chapel, Lumen rifle,
Conscript Squad II). Short, oath-like words for the Sworn (Talon, Champion, Brother).
