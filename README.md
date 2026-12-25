# Artefact Almanac

**A PDA guide to the Zone's artifacts.** Every artifact in your game with its stat card, tier,
the detectors that see it and where the Zone makes it, a crafting tree that says how much a higher
tier takes, and a survey: word from a scientific network, earned with your standing, that an
artifact you want could be in a level.

A mod for the S.T.A.L.K.E.R. Anomaly modpack G.A.M.M.A. (Anomaly 1.5.3 with Modded Exes), a
sibling to [Seasons of the Zone](https://github.com/devinhorowitz/seasonsofthezone),
[Arsenal](https://github.com/devinhorowitz/GAMMA-Arsenal-App) and
[Factions of the Zone](https://github.com/devinhorowitz/factionsofthezone).

![The Compass in the Almanac](media/compass.jpg)

## Status

1.2.3 is the latest release: the almanac, the crafting trees, the survey, and an option for fewer
spoilers. How it's built and what may come later are in [docs/DESIGN.md](docs/DESIGN.md).

## How it plays

**The page.** The Almanac in your PDA, in English and Russian. Tabs across the top hold all
artifacts, junk and each tier, marked with the chevrons your inventory puts on an artifact of that
tier. An artifact's entry has:

- the inventory's own stat card and the detectors that show it;
- where the Zone makes it: anomaly fields and shifting anomalies, by level;
- its recipe at the Artefact Melter and the book it needs, with who sells or carries a book you
  haven't read;
- what it goes into, and who may ask you for one;
- how much it takes from scratch, and how much you still lack with what you carry. With Craft From
  Stashes, your stashes within its range count too, as at the workshop.

The artifacts an entry names link to their own entries.

**The crafting tree.** From an artifact's recipe, its whole tree, layer by layer: the artifact at the
top, each craft's artifacts on the row below, down to the ones only the Zone makes. Each artifact
shows the mutant parts its own craft takes against what you carry, and each row the book its crafts
need and whether you've read it. An artifact you already carry cuts its branch.

![The Compass's crafting tree, layer by layer](media/crafting-tree.jpg)

![The Compass's tree: what's still missing with what you carry](media/compass-tree.jpg)

**The survey.** On an artifact's entry, ask a scientific network where one could be: the Ecologists,
Clear Sky or the ISG (with Seasons of the Zone, its forecast's network, so one standing buys both).
Word comes a few game hours later as a PDA message from Sakharov, Lebedev or Major Hernandez. It
names a level, never a spot, and is good until the next emission or psi storm.

- From 200 standing it says where one could turn up when you get there, often a poor guess at first.
- From 700 it can say where one lies free right now, or else names the likeliest level and its odds.
- The network looks only for what the detector in your slot senses, and answers one question a game
  day.
- Leads get a tab of their own while they last.

**Open it your way:** its own PDA tab, Mod App Creator's tile (if you have MAC; MCM swaps it for the
tab), or a key you set in MCM that opens it flat and sharp.

![The Almanac's tile in Mod App Creator's launcher](media/launcher.jpg)

![The Almanac in the 3D PDA](media/in-the-pda.jpg)

**Finds.** The first time an artifact comes into your hands, the Almanac remembers when, how (picked
up, looted, bought, given, received for a task, made at the Melter) and where, and tells you on the
PDA.

**Hearing of one.** You don't have to hold an artifact to learn of it. It stops being unknown, and
its entry says who told you and where, when:

- the radio reports that a stalker found one;
- one of your tasks asks you for one;
- a dead stalker's PDA you pick up has notes on it;
- an Ecologist tells you of it (ask them; once a day each).

An artifact whose article is open in the PDA's Guide is known too. The rest stay unknown; MCM's
"Show everything" opens them all.

![Asking an Ecologist](media/ecologist.jpg)

![What the Ecologist told you, and the artifacts you don't know yet](media/heard-of-one.jpg)

**Fewer spoilers** (MCM, off by default): an entry shows only what you have learned, entries opened
before included.

- Heard of only: its name, how you heard of it, the survey, and any task asking you for one now.
- Once you have held one (or its Guide article is open): what your inventory shows of it, whether
  the detector in your slot senses it, the levels where you picked one up, and the recipes in the
  books you have read.
- The crafting tree and what it takes in all open once you have read every book on the way.

It leaves the game's economy alone: no spawns, prices, loot or stats change. The survey only reads
the world as it is; it never spawns, moves or saves an artifact for you.

## Install

Download `ArtefactAlmanac-<version>.zip` from the
[latest release](https://github.com/devinhorowitz/Artefact-Almanac/releases/latest). In Mod
Organizer 2, choose "Install a new mod from an archive", pick the zip, and enable "Artefact
Almanac". Its place in the load order doesn't matter: it ships only files of its own. Its options
are in MCM under Artefact Almanac.

Or, with Claude Code open in your GAMMA folder, paste:

> Install the Artefact Almanac by following https://raw.githubusercontent.com/devinhorowitz/Artefact-Almanac/main/INSTALL-WITH-CLAUDE.md

**Removing it** is safe at any time. Your finds are kept in your save under the Almanac's own key;
without the mod, that key goes unread and the save loads as before.

**Other artifact mods** show up on their own, since the Almanac reads the game's configs as they
are. With Klondaik, each artifact also shows Klondaik's own level beside the tier, and its optional
"Artefact spawn modded" fields count in where the Zone makes it. With Artefact Identification, an
artifact you carry stays unknown in the Almanac until a scientist identifies its type.

## For modders

**The in-game census** (`gamedata/scripts/almanac_census.script`). Once after each load, and once
after each emission and psi storm, it counts every artifact the game holds, level by level: the
ones lying free, by kind, with who spawned them (a field or Dynamic Anomalies) and how long ago
Artefacts Reinvention's despawner first saw them, and the ones someone owns (you, a stalker, a box,
a mutant). It also lists the levels due their post-emission roll. It only reads, and spreads its
work over a second or two of frames. Each census is one line in `almanac_census.jsonl` in the game's
appdata folder (`<Anomaly>\appdata`), with a summary line in the game's log. At 5 MB the file
becomes `almanac_census.old.jsonl`, in the place of the one before, and a new one is started, so the
two take about 10 MB at most.

```
[almanac-census] 2018-11-02 08:47 (load) on k01_darkscape: 3 free here, 23 free elsewhere, 15 owned, 33 levels due, 31 ms over 66 frames
```

**The catalog** (`gamedata/scripts/almanac_data.script`), what the page reads: built once per load
from the running game's configs, it holds every artifact with its containers, tier and detectors,
the workshop's recipes, each level's anomaly fields and the chance a field's pick names each
artifact, and Dynamic Anomalies' lists.

**The crafting trees** (`gamedata/scripts/almanac_trees.script`), on the catalog: an artifact's tree
down to the artifacts nothing makes and the mutant parts, what it goes into, how much one takes in
all (the Compass: 11 crafts, 4 junk artifacts, 35 mutant parts), and how much is still missing once
what you carry is used.

**The survey** (`gamedata/scripts/almanac_survey.script`): the gate (the network and its standing,
the detector in the slot), the levels the Zone rolls again on arrival with how many of an artifact
each roll is expected to make (Artefacts Reinvention's fields, Dynamic Anomalies' lists), and a
sweep for one lying free that no despawner or arrival clears first. It reads only; its questions
and leads are saved beside the finds.

**The tools** need Python 3 and `lupa` with LuaJIT 2.0. Those that read an install find it by
`ALMANAC_GAMMA`, `ALMANAC_PROFILE`, `ALMANAC_ANOMALY` and `ALMANAC_BASE_CONFIGS` (see
`tools/gamecfg.py`).

- `python -I tools/build.py --mods <folder>` checks the mod and installs it into that MO2 mods folder
  as "Artefact Almanac". `--check` only checks. With neither, it installs into `ALMANAC_GAMMA`'s mods
  folder, and only while a lock file says it may (see the top of the file).
- `python -I tools/release.py` packages a release zip in `build/`.
- `python -I tools/census.py [OUT_DIR]` is the offline census: it reads an install's configs as the
  game would (Mod Organizer 2's file order and DLTX) and writes `census.json` and `CENSUS.md`. They
  list every artifact with its card, tier, perk and detectors; every recipe and each artifact's tree
  to the bottom; each level's fields and Dynamic Anomalies list; who sells or drops each book and the
  Artefact Melter; and the artifacts that never turn up. It changes nothing in the install.
- `python -I tools/catalog_lua.py` runs the catalog over an install's configs and compares it with
  the offline census.
- `python -I tools/traders.py` rewrites `gamedata/configs/plugins/almanac_traders.ltx`, which traders
  use which trade config (the game can't read that from NPC logic). Rerun it when `catalog_lua.py`
  says the map is stale.
- `python -I tools/make_art.py` redraws the mod's textures. It needs Pillow, not `lupa`.

## Tests

```
python -I tools/test_census.py
python -I tools/test_ingame_census.py
python -I tools/test_catalog.py
python -I tools/test_trees.py
python -I tools/test_page.py
python -I tools/test_found.py
python -I tools/test_learn.py
python -I tools/test_survey.py
python -I tools/mutants.py
```

Each test lists mutants, broken copies of the code it covers; `mutants.py` checks that every one
fails.

## License

MIT. See [LICENSE](LICENSE).
