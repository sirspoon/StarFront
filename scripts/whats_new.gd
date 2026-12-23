class_name WhatsNew
extends RefCounted
## The "What's new" list on the title screen: a short running summary of the game's
## improvements, newest first. Not every version: just what a player would notice.
## When a whole version is reached (1.0, 2.0 ...), start a new heading for it.

const TEXT := """PROTOTYPE (before 1.0)
- The orbital bombardment follows the path you draw, bends and all, and so does the molten ground it leaves
- Outriders drive like wheeled buggies: they steer, swing round, back up and make three-point turns instead of spinning on the spot
- A new battlefield, Cinder Ridge: rolling grassy hills with trench lines, bunkers and barbed wire (choose it in Options)
- Hills hide what's behind them; troops higher up see further and shoot better downhill, and climbing is slower. The Cover view colours the ground by height
- A summary after each battle shows how every unit did, on both sides
- Close combat sounds like heavy steel: chops into armour and grinding parries instead of a ringing bell
- Close-range fire is deadlier: tanks and carriers tear up infantry caught in the open, and lying down no longer helps much against anyone close by
- The whole battlefield redrawn: worn ground, tarmac and paving, weathered roofs, solid ruins, wrecks and props with real shadows
- Fire burns over time: flamers, molten ground and burning bushes set men alight, and wounds can be partial
- Squads no longer jam at corners, and the computer's units go looking for a shot instead of standing about
- Sworn infantry are a little less tough, to keep the two sides even
- The Sworn swing their swords in sweeping cuts, chops and spins, and twirl them now and then on the march
- Men lying down crawl on knees and elbows instead of sliding along, and get up by way of one knee
- A new Kestrel gunship: a detailed armoured craft with turning fans, firing guns and its shadow on the ground
- Your troops throw frags and tank-breakers and fire carrier launchers by themselves (switch in Options)
- Clearer Cover view: walls, sandbags and rubble show as whole shapes instead of separate squares
- Fresh molten ground flows and bubbles, and the air shimmers above it
- Every vehicle remodelled with real depth: sloped, layered armour, moving track links, and damage and wrecks to match
- Molten ground burns anyone on it for about 20 seconds, so a bombardment can close off an area; troops go round it
- Smoother airstrikes, with billowing explosions, and orbital rods that leave a cracked molten scar which cools to black
- Menus that fit the screen and scroll properly, with quicker buttons in Options
- Kneeling men have proper poses; the Pyre Warden's fuel tanks are orange
- Close combat troops have their own look; heavy guns and mortars are carried until they're set up
- Every soldier remodelled: jointed armour, proper coats, packs and helmets, and natural poses lying down
- Troop outlines, to pick men out on dark ground: yours white, selected green, enemies in sight red (button on the command bar, O, or Options)
- Zoom out and each unit becomes a clear insignia: white yours, green selected, red the enemy
- Faster drawing (roofs especially) and a performance readout in Options
- Mortars and heavy guns carried on the shoulder; mortars shown properly set up on base plate and bipod
- Lying-down men tightened up: proper legs, arms out to the weapon held well forward
- Men lie properly flat when they go down, weapon out in front; dimmer flamer pilot light
- Heavy guns stand on their own tripods once set up, the gunner behind them on the grips
- More realistic guns and swords: dark steel, muzzle brakes, magazines; tapered blades with hilts
- Sworn infantry look like armoured soldiers: layered shoulder plates, breastplate, visored helmets
- Soft sun shadows under every soldier and vehicle, cast from their real shape (Options can turn them off)
- Every vehicle and soldier is now a ray-traced 3D-rendered sprite, lit by the battle's fires and flashes as it turns; the Sworn's carry the broken chain
- Smarter enemy: it spreads its squads across several lanes, moves under cover of its other squads and swings wide round your flanks
- Watch a battle: the computer commands both sides, at up to four times speed
- Legion vehicle crews answer orders over the intercom
- Legion voices: Russian-accented replies, battle cries, cries when pinned or breaking, and yelps and screams of pain
- Deployment: place your squads in your end of the map before the battle begins
- Pick your force: every unit has a points cost; spend 1300 points before the battle. The enemy picks its own
- Support from above (Q): the Legion's gunship strafing run and the Sworn's orbital bombardment, drawn as a line on the map
- Legion Mortar Team (indirect fire barrages, HE or smoke, Target button) and Sworn Outrider Squadron (three fast gun buggies)
- Foundry District battles are fought for the Prime Factorium: a big L-shaped works with an engine room and a machine hall
- Faint outlines on your own troops (stronger when paused); a lighting strength option for brighter flashes and deeper shadows
- Tidier command bar with icons: only the orders for what's selected, showing what each is set to; solid facing arrows
- Squads put their best guns (heavy weapons, machine guns) at the windows and best firing spots; Pick removed
- Vehicles crash through barricades, crates and sandbags; carriers fire HE or smoke salvos (Grenade button); visible battle damage
- Unit cards: select a squad to see its men, armour, pace, health, morale, weapons and their range, close combat, grenades, specials and attack strengths (hover or tap for details)
- Tank main guns have two settings (V): the lance's 4-second beam or rapid pulses; the Sworn cannon's AP or HE
- Vehicles redrawn and handling smoothly; the Legion tank's lumen lance beam; big guns that shake the ground
- Concrete bunkers with firing slits guarding the chapel and key buildings
- Defences built round the chapel and key buildings, facing outward; optional trench lines
- Foundry District battlefield: warehouses, storage tanks, furnaces and rail yards
- Statues, a spired chapel, and flamers that set the scenery alight
- A lived-in town: homes, shops, taverns, offices and works, furnished inside, with signs and chimneys
- Men behind walls lean out round them to shoot (and can be shot while they do)
- Cover view (C) showing what's standing and where to take cover; sight and weapon ranges for selected squads
- Longer battles (around 10 minutes): fire pins more and kills less, broken men can rally
- Options menu (graphics and sound), and a battle menu to restart or start a new battle
- Windows and Android versions; smoother with big armies on the move
- Tougher troops (more grazes and pinning, fewer quick wipe-outs); clearer heavy guns
- The Legion redrawn in detail: greatcoats, packs, helmets and rebreathers
- Heavy guns fire long sustained streams that pin enemy infantry down
- The Sworn redrawn in detail: power armour, gold-rimmed pauldrons, glowing eyes and exhausts
- A city map: streets, a chapel square, parks, walled compounds, bushes, hedges and barbed wire
- Vehicles leave tracks and run down enemy soldiers; blood sprays further and up walls
- Sworn Pyre Warden (flamer) and Bastion Brother (hail cannon) in very heavy armour
- Heavy Gun Teams: set them up by cover, a window or lying Down for deadly fire
- Grenades: frag, tank-breaker and smoke screens, thrown where you pick
- Close combat: Raider and Oathblade assault squads charge in with blades;
   others fight with gun butts; men pinned or lying down are easy meat
- Windows to fire through, and roofs that hide buildings until you're close
   and cave in as the walls fall
- Flanking: fire from the side or behind, with no cover in the way, hurts more
- Stances: Assault (run) and Down (crawl, hard to hit); men lean out round corners
- Sound effects, and the Sworn answer your orders
- Vehicles: tanks and carriers with front, side and rear armour
- Destructible ruins: shells blow holes in walls, which crumble to rubble
- Cover that matters: sandbags, barricades, low walls, rubble and craters
- Night lighting, fires, smoke, blood and scorch marks
- Play on a PC (mouse and keyboard) or a phone (touch controls)"""
