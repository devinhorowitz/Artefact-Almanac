# Changelog

## Unreleased

- **The census log no longer grows forever.** At 5 MB, `almanac_census.jsonl` becomes
  `almanac_census.old.jsonl` and a new one is started, so the two take about 10 MB at most. A log
  that is bigger than that already is kept whole as the old one, until the new one is full too;
  copy it somewhere else first if you want it for good.

## 1.2.3 — 2026-12-25

- **Clearer texts:** in English, a crafting tree's counts read "Crafts: 1; layers: 2" instead of
  "1 crafts in 2 layers". MCM's Messages option says it covers the survey's word, and Fewer
  spoilers says an artifact you have only heard of keeps its survey, in English and Russian.
- The README and the install guide are up to date and easier to read. How the mod works is the
  same.

## 1.2.2 — 2026-12-23

- **Artefact Identification:** with that mod, the Almanac no longer tells you what an unidentified
  artifact is. Holding one sends no message, opens no entry and isn't counted in any tab or recipe
  until a scientist identifies its type; then its message comes and its entry opens. If you had
  heard of one, its entry keeps only its name and how you heard of it, and crafting trees show its
  name without its picture. Show everything still shows everything.

## 1.2.1 — 2026-12-22

- **No more hitch from the census:** the count of the Zone's artifacts after each load, emission and
  psi storm ran inside one frame and held it for 17 to 40 ms. It now takes about half a
  millisecond a frame for a second or two.

## 1.2.0 — 2026-12-22

- **Fewer spoilers** (MCM, off by default): an entry shows only what you have learned. Heard of
  only: its name, how you heard of it, the survey, and a task asking for one now; no picture, card,
  tier or description. Once you have held one (or read its Guide article): what the inventory shows
  of it, whether the detector in your slot senses it, the levels where you picked one up, the
  recipes in the books you have read (an unread book named, with where it comes from), and what it
  takes in all only once every book on the way is read. Worked out each time an entry opens, so it
  covers entries unlocked before. Show everything still shows everything.
- **Where you picked one up:** every artifact taken off the ground counts its level, saved with the
  finds; a save's earlier ground finds count too. One you dropped and took back doesn't count again.
- **A task's reward says "received",** not "picked up", when it goes straight into your pack.
- **Messages:** finds that come within a moment of each other share one message. An artifact you
  had heard of gets "First one in hand" when you find one, not "New" again.
- **Stashes on a first load:** artifacts already in your boxes when a save first loads with the
  Almanac are no news; taking one out marks it found quietly.
- **G.A.M.M.A. 0.9.5's despawner** keeps its timers to itself, so the survey couldn't tell which
  artifacts it would release. The Almanac now reads them where the despawner keeps them, and its own
  limit (3 days) in place of 5.
- Whole-world sweeps walk the server's object list instead of trying every id.

## 1.1.0 — 2026-11-07

- **The survey:** on an artifact's entry, ask a scientific network where one could be. Word comes
  1 to 3 game hours later as a PDA message in its leader's voice (Sakharov, Lebedev or Major
  Hernandez), names a level and never a spot, and is good until the next emission or psi storm. One
  question a game day. The network is Seasons of the Zone's forecast network when Seasons runs, so
  one standing buys both; otherwise MCM's pick (the Ecologists, Clear Sky, the ISG, or the best of
  the three).
- **What standing buys:** from 200, "one could turn up" in a level the Zone rolls again when you get
  there (its fields after an emission, Dynamic Anomalies' list after its update), named in
  proportion to its odds, so at first a poor level is often named. Nearer 700 the named level is
  likelier. From 700, "there is one": one lying free now, never a display case's copy, one Dynamic
  Anomalies clears on arrival, or one the despawner releases before the word lapses; else the
  likeliest level, with its odds in a word.
- **Your detector limits it:** the network looks only for what the detector in your slot senses.
- **Leads:** a tab of its own while there's word, each row naming its level; the entry's Survey
  block shows the word, when it lapses (with Seasons, its forecast's hours or bracket), the question
  waiting, and your standing. Questions and leads are saved with the finds.
- MCM: the survey on or off, the network, the two standings, questions a day, and the shortest and
  longest wait.
- Asking keeps the entry where it was scrolled.

## 1.0.1 — 2026-11-06

- **The crafting tree:** an artifact's recipe links to its whole tree, layer by layer, in the page's
  place: the artifact at the top, each craft's artifacts on the row below, wired to it, down to the
  ones only the Zone makes. Each shows its icon, its name (a link to its entry) and the mutant parts
  its own craft takes, counted against what you carry; each row, the book its crafts need and
  whether it's read. An artifact you carry cuts its branch, which dims. Back, or Escape flat,
  returns to the entry.
- A link is followed at the next frame rather than inside its own click.
- **Klondaik** (checked against 1.4e): an artifact's line names Klondaik's own level beside the
  tier ("Artifact, tier 2; Klondaik level 4"), the level its descriptions call "Level: Tier 4", by
  Klondaik's own names (Absolute, Modifier and the rest). Its optional "Artefact spawn modded"
  fields (Agroprom underground, X8, Dead City, the Chernobyl NPP and others) count in "Where the
  Zone makes it".
- Totals and the tree's summary count mutant parts apart from the other items a recipe takes
  (Klondaik's take drugs, kerosene and bandages).

## 1.0.0 — 2026-11-01

- **The census** (`tools/census.py`): a read-only pass over an install's configs, as the game
  reads them, that lists every artifact with its card, tier, perk and detectors, the crafting
  trees, each level's fields and Dynamic Anomalies list, where the books and the Artefact Melter
  come from, and the artifacts that never turn up.
- **The design** (`docs/DESIGN.md`): 1.0 is the almanac and the crafting trees; the survey comes
  in 1.1.
- **The in-game census** (`almanac_census.script`): after each load and each emission or psi storm,
  one line in `almanac_census.jsonl` counting the artifacts lying free and owned on every level,
  who spawned the free ones and how old they are, and the levels due a roll. Read-only.
- **The catalog** (`almanac_data.script`): built once per load from the running game's configs:
  artifacts with containers, tiers and detectors, the workshop's recipes, each level's fields from
  the anomaly zones' own spawn settings, and Dynamic Anomalies' lists. `tools/catalog_lua.py` runs it
  over an install's configs and compares it with the offline census, answer for answer.
- **The crafting trees** (`almanac_trees.script`): any artifact's tree down to the artifacts nothing
  makes and the mutant parts, what it goes into, the totals for one, and what one more takes when
  what you carry is used first, with the workshop's own rules for amounts and books.
- **The page:** the Almanac in your PDA: tabs across the top for all, junk and tiers 1 to 4,
  numbered and marked as the game shows them (tier N has N chevrons, as on its icons), with how
  many you know, the artifacts, and each one's entry with the inventory's stat card, detectors,
  where the Zone makes it, its recipe, what it goes into, and how much you still need. Open it from
  Mod App Creator's tile, its own PDA tab, or a key that opens it flat (MCM). Artifacts you haven't
  met stay unknown unless MCM's "Show everything" is on.
- **Where books come from:** a recipe book you haven't read says who sells it and who may carry one
  ("Carried by Master, Legend-rank stalkers (4%)"), and so does the Artefact Melter when you have
  none with you.
- **Asked for:** each entry says whether one of your tasks wants the artifact now, and which
  traders, squads and named stalkers may ask for one in a fetch task.
- **Links:** every artifact an entry names (its parts, what it goes into, the totals, what's
  missing) opens that artifact's entry. A tab's caption also counts what you've found.
- **Finds:** the first time an artifact comes into your hands, the Almanac remembers it: the date,
  how (picked up, looted, bought, given, made at the Melter) and where, shown on its page, with a
  PDA message (MCM's "Messages" turns them off). Found artifacts stay known. They're kept in your
  save under the Almanac's own key; a save loads fine with the Almanac removed.
- **Hearing of an artifact:** when the radio tells you a stalker found one, or a task asks you for
  one, it stops being unknown, and its entry says who and where ("on the radio, Vasya found one
  in Garbage, near the depot"; "Sakharov asked you for one"), with a PDA message.
- **Russian:** every string of the page, the messages, the Ecologists' talk and MCM, in the game's
  own Russian terms (Плавильщик артефактов, Справочник, учёные).
- **Nearby stashes:** with Craft From Stashes, "With what you carry" also counts what your stashes
  within its range hold (and a Melter in one), as the workshop does, and says so.
- **PDAs and Ecologists:** a dead stalker's PDA you pick up has its owner's notes on one to three
  artifacts you don't know (by its size), and any Ecologist will tell you of one, once a day each
  ("Have your people learned anything new about artifacts?"); those found on the level you're on
  come first.
- **`tools/build.py`** checks the mod (scripts compile under LuaJIT 2.0, versions match, tests
  pass) and installs it into MO2.
- **`tools/release.py`** packages a release zip, and `INSTALL-WITH-CLAUDE.md` lets an AI agent
  install, update or remove the Almanac.
