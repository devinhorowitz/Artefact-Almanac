"""Run almanac_census.script under LuaJIT 2.0 against a small made-up alife and check what it writes.

The world: artifacts lying free on two levels (one Dynamic Anomalies tracks, one a field spawned,
some the despawner saw days ago), artifacts the player, a stalker, a box and a mutant own, one
whose owner is gone, a container and a non-artifact, and m_data's levels due a roll. Checked: the
counts per level, owners, sections, sources and ages, the due list, the JSON (it parses, keys
sorted, strings escaped), the summary line, the schedule (the waits after a load and a storm,
each census once, other interactions ignored), the walk (a fixed share of ids a frame, every id
once, one census at a time), and that an error or an unwritable log stays inside the census.

    python test_ingame_census.py            the real script
    python test_ingame_census.py MUTANT     a broken copy (see MUTANTS); the run must fail
"""
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lua_jit import L  # noqa: E402

SCRIPT = os.path.join(HERE, "..", "gamedata", "scripts", "almanac_census.script")

#: name -> (text in the script, its broken replacement); each must make this test fail
MUTANTS = {
    # the log's size
    "log_unbounded": ("    if (f:seek(\"end\") or 0) >= MAX_BYTES then\n", "    if false then\n"),
    "log_anew_each_time": ("    if (f:seek(\"end\") or 0) >= MAX_BYTES then\n", "    if true then\n"),
    "log_dropped": ("            assert(os.rename(aside, old))\n", "            os.remove(aside)\n"),
    "log_before_stays": ("            os.remove(old)\n", "            assert(not io.open(old))\n"),
    "log_before_first": ("            os.remove(aside)\n", "            os.remove(aside)\n            os.remove(old)\n"),
    "log_stray_aside": ("            os.remove(aside)\n", "            assert(not io.open(aside))\n"),
    "log_full_unguarded": ("        local ok, err = pcall(function()\n            local aside", "        local ok, err = true, (function(g) return g() end)(function()\n            local aside"),
    "log_full_silent": ('            printf("! [almanac-census] the log is full', '            local _ = ("! [almanac-census] the log is full'),
    "free_is_owned": ("if pid == nil or pid >= 65535 then", "if pid == nil then"),
    "actor_owner": ("    if pid == AC_ID then\n", "    if false then\n"),
    "gone_owner": ('    if not p then\n        return "other"', '    if not p then\n        return nil'),
    "box_owner": ("    if IsInvbox(p) then\n", "    if false then\n"),
    "kinds": ("    if not KINDS[kind] then\n", "    if false then\n"),
    "source": ('add(e.by, w.dao[id] and "dao" or w.fields[id] and "field" or "other")', 'add(e.by, "other")'),
    "age_days": ("local days = sec / 86400", "local days = sec / 3600"),
    "past_limit": ("    if sec >= D.limit then\n", "    if false then\n"),
    "no_upvalues": ("            up[name] = v\n", ""),
    "limit_ignored": ('limit = tonumber(read("af_spawn_duration_limit")) or DESPAWN_LIMIT', "limit = DESPAWN_LIMIT"),
    "keep_ignored": ('keep = type(keep) == "table" and keep or {}', "keep = {}"),
    "no_old_fields": ("        local ok, v = pcall(function() return G[k] end)\n", "        local ok, v = true, nil\n"),
    "no_walk": ("    if sim.iterate_objects then\n", "    if false then\n"),
    "walk_by_id_skips": ("    for id = 1, MAX_ID do\n", "    for id = 1, 105 do\n"),
    "due_any": ("            if yes then\n", "            if true then\n"),
    "due_sorted": ("    table.sort(out)\n    return out\n", "    return out\n"),
    "no_wait": ("AFTER_LOAD_MS = 45000", "AFTER_LOAD_MS = 0"),
    "storm_wait": ('queue("emission", AFTER_STORM_MS)', 'queue("emission", 0)'),
    "psi": ('    elseif name == "psi_storm_end" then\n', '    elseif false then\n'),
    "any_interaction": ('    if typ ~= "anomalies" then\n', '    if false then\n'),
    "every_update": ("            table.remove(pending, i)\n", ""),
    "one_frame": ("IDS_PER_FRAME = 1000 ", "IDS_PER_FRAME = 65534 "),
    "ids_skipped": ("    for id = w.id + 1, last do\n", "    for id = w.id + 2, last do\n"),
    "ids_twice": ("    for id = w.id + 1, last do\n", "    for id = w.id, last do\n"),
    "stops_early": ("    return last == MAX_ID\n", "    return last > 60000\n"),
    "never_done": ("        walk = nil\n        w.c.ms", "        w.c.ms"),
    "walk_dropped": ("    walk = walk or begin(cause)\n", "    walk = begin(cause)\n"),
    "two_at_once": ("    if walk then\n        advance()\n        return\n    end\n",
                    "    if walk then\n        advance()\n    end\n"),
    "first_only": ("    for i = 1, #pending do\n", "    for i = 1, 1 do\n"),
    "broken_stays": ("    if not ok then\n        walk = nil\n", "    if not ok then\n"),
    "frames_uncounted": ("    w.c.frames = w.c.frames + 1\n", ""),
    "time_of_last_frame": ("    w.sec = w.sec + (os.clock() - t0)\n", "    w.sec = os.clock() - t0\n"),
    "overwrite": ('    f:write(line, "\\n")\n', '    f:close() f = io.open(p, "w") f:write(line, "\\n")\n'),
    "unguarded": ("    local ok, err = pcall(frame, cause)\n", "    local ok, err = true, frame(cause)\n"),
    "log_failure_stops": ("    local ok, err = pcall(function() append(to_json(c)) end)\n",
                          "    append(to_json(c))\n    local ok, err = true, nil\n"),
    "quote": ("if ch == '\"' then return '\\\\\"' end", "if ch == '\"' then return '\"' end"),
    "unsorted": ("        table.sort(keys)\n", ""),
    "no_real": ('    c.real = os.date("%Y-%m-%d %H:%M:%S")\n', ""),
}

WORLD = r"""
LOG = {}
-- the game's printf: it fills %s only, through a function
function printf(fmt, ...)
    local p, i = { ... }, 0
    fmt = string.gsub(tostring(fmt), "%%s", function() i = i + 1 return tostring(p[i]) end)
    LOG[#LOG + 1] = fmt
end

AC_ID = 0
CLS = { arty = 1, stalker = 2, box = 3, monster = 4, item = 5, actor = 6 }
function IsArtefact(o) return o:clsid() == CLS.arty end
function IsStalker(o) return o:clsid() == CLS.stalker or o:clsid() == CLS.actor end
function IsInvbox(o) return o:clsid() == CLS.box end
function IsMonster(o) return o:clsid() == CLS.monster end
KIND = { af_medusa = "i_arty", af_soul = "i_arty", af_ear = "i_arty_junk", ['af_"odd"'] = "i_arty",
         af_medusa_lead_box = "i_arty_cont", wpn_pm = "weapon" }
function SYS_GetParam(_, sec, key, def) return key == "kind" and KIND[sec] or def end

OBJ = {}
LEVELS = { [1] = "l01_escape", [2] = "l02_garbage" }
GV_LEVEL = { [10] = 1, [20] = 2 }
BROKEN = false
function alife()
    if BROKEN then error("alife broke") end
    local sim = { object = function(_, id)
                      CALLS = CALLS + 1
                      SEEN[id] = (SEEN[id] or 0) + 1
                      CLOCK = CLOCK + 1e-6
                      return OBJ[id]
                  end,
                  level_name = function(_, lid) return LEVELS[lid] end }
    -- Modded Exes' walk over the alife's objects; a true result would stop it
    if WALK then
        sim.iterate_objects = function(_, fn)
            for _, o in pairs(OBJ) do
                if fn(o) == true then return end
            end
        end
    end
    return sim
end
CALLS, SEEN = 0, {}
WALK = true
-- the clock moves a millionth of a second with each lookup, so a census's time is known
CLOCK = 100
os.clock = function() return CLOCK end
function game_graph()
    return { vertex = function(_, gv) return { level_id = function() return GV_LEVEL[gv] end } end }
end
-- game time in plain seconds; CTime:diffSec is the difference
NOW_SEC = 30 * 86400
function ctime(sec) return { sec = sec, diffSec = function(self, o) return self.sec - o.sec end,
                             get = function() return 2012, 5, 14, 8, 30, 0, 0 end } end
game = { get_game_time = function() return ctime(NOW_SEC) end }
level = { name = function() return "l01_escape" end }

local function obj(id, cls, sec, gv, parent)
    OBJ[id] = { id = id, cls = cls, sec = sec, m_game_vertex_id = gv, parent_id = parent or 65535,
                clsid = function(self) return self.cls end, section_name = function(self) return self.sec end }
end
obj(0, CLS.actor, "actor", 10)
obj(2, CLS.stalker, "stalker", 10)
obj(3, CLS.box, "box", 20)
obj(4, CLS.monster, "dog", 20)
-- free on Cordon: Dynamic Anomalies' (seen 6 days ago), a field's (seen half a day ago), an
-- unseen one, and one with an odd name
obj(100, CLS.arty, "af_medusa", 10)
obj(101, CLS.arty, "af_medusa", 10)
obj(102, CLS.arty, "af_ear", 10)
obj(103, CLS.arty, 'af_"odd"', 10)
-- free on Garbage, seen 1.5 and 4 days ago (the despawner's limit here is 5), the second with
-- parent_id nil
obj(110, CLS.arty, "af_soul", 20)
obj(111, CLS.arty, "af_ear", 20, nil)
OBJ[111].parent_id = nil
-- owned: the player, a stalker, a box, a mutant, an owner the alife no longer has
obj(120, CLS.arty, "af_soul", 10, 0)
obj(121, CLS.arty, "af_soul", 10, 2)
obj(122, CLS.arty, "af_medusa", 20, 3)
obj(123, CLS.arty, "af_ear", 20, 4)
obj(124, CLS.arty, "af_ear", 20, 999)
-- not counted: a container (an artifact class here, kind i_arty_cont) and a gun
obj(130, CLS.arty, "af_medusa_lead_box", 10)
obj(131, CLS.item, "wpn_pm", 10)

drx_da_main = { updated_anomaly_levels = { l01_escape = { artefacts = { [100] = "af_medusa" } }, l02_garbage = {} } }
bind_anomaly_zone = { parent_zones_by_artefact_id = { [101] = {} } }
-- the despawner as GAMMA 0.9.5.1 has it: its state file-local, upvalues of delete_artefacts (a
-- limit of 5 days here, not the Almanac's fallback 3)
do
    local af_spawn_duration_limit = 5 * 86400
    local ah_af_sections = { af_soul = true }
    local artefacts_spawned_time = { [100] = { sec = NOW_SEC - 6 * 86400 }, [101] = { sec = NOW_SEC - 43200 },
                                     [110] = { sec = NOW_SEC - 1.5 * 86400 }, [111] = { sec = NOW_SEC - 4 * 86400 } }
    grok_artefact_despawner = {
        t2c = function(t) return ctime(t.sec) end,
        delete_artefacts = function(a)
            if artefacts_spawned_time[a] and af_spawn_duration_limit > 0 and not ah_af_sections[a] then end
        end,
    }
    NEW_DESPAWNER = grok_artefact_despawner
    -- an older copy: the same state in module fields
    OLD_DESPAWNER = { t2c = grok_artefact_despawner.t2c, af_spawn_duration_limit = 2 * 86400,
                      artefacts_spawned_time = { [110] = { sec = NOW_SEC - 1.5 * 86400 } } }
end
M_DATA = { artefact_respawn_levels = { zaton = true, l02_garbage = true, jupiter = false } }
alife_storage_manager = { get_state = function() return M_DATA end }

NOW = 0
function time_global() return NOW end
CALLBACKS = {}
function RegisterScriptCallback(name, fn) CALLBACKS[name] = fn end
function getFS() return { update_path = function(_, root, file) return OUTDIR .. "/" .. file end } end
"""


def main():
    mutant = sys.argv[1] if len(sys.argv) > 1 else None
    src = open(SCRIPT, encoding="utf-8").read()
    if mutant:
        old, new = MUTANTS[mutant]
        if src.count(old) != 1:
            print("MUTANT %s: its text occurs %d times, not once" % (mutant, src.count(old)))
            sys.exit(3)
        src = src.replace(old, new)
    tmp = tempfile.mkdtemp(prefix="almanac_ingame_")
    fails = []
    n = [0]

    def eq(what, got, want):
        n[0] += 1
        if got != want:
            fails.append("%s: got %r, want %r" % (what, got, want))

    try:
        lua = L.LuaRuntime(unpack_returned_tuples=True)
        g = lua.globals()
        g.OUTDIR = tmp.replace("\\", "/")
        lua.execute(WORLD)
        lua.execute(src)
        g.on_game_start()
        cb = g.CALLBACKS
        log_file = os.path.join(tmp, "almanac_census.jsonl")

        def lines():
            if not os.path.isfile(log_file):
                return []
            with open(log_file, encoding="utf-8") as f:
                return [json.loads(x) for x in f.read().splitlines()]

        def tick(ms, frames=70):
            """ms pass, then this many frames: enough for one whole census unless told otherwise"""
            g.NOW = g.NOW + ms
            for _ in range(frames):
                cb.actor_on_update(0)

        # a load: nothing until 45 s have passed, then one census, once
        cb.actor_on_first_update()
        g.CALLS, g.SEEN = 0, lua.eval("{}")
        tick(44000)
        eq("before the wait", (len(lines()), g.CALLS), (0, 0))
        # frame by frame: each looks at its share of the ids and no more (a few lookups besides are
        # owners'), and the line comes with the last
        tick(1000, 0)
        shares = []
        while not lines() and len(shares) < 100:
            before = g.CALLS
            cb.actor_on_update(0)
            shares.append(g.CALLS - before)
        eq("frames", len(shares), 66)
        eq("a frame's share", all(1000 <= x <= 1010 for x in shares[:-1]) and shares[-1] == 534, True)
        eq("after the wait", len(lines()), 1)
        owners = {2, 3, 4, 999}     # looked up again for what they hold
        seen = dict(g.SEEN)
        eq("every id once", all(seen.get(i) == 1 for i in range(1, 65535) if i not in owners), True)
        eq("no id past the last", set(seen) <= set(range(1, 65535)), True)
        tick(1000)
        tick(60000)
        eq("only once", len(lines()), 1)
        c = lines()[0]
        eq("frames in the line", c["frames"], 66)
        eq("its whole time", c["ms"], 65.5)
        eq("cause", c["cause"], "load")
        eq("level", c["level"], "l01_escape")
        eq("date", c["date"], "2012-05-14 08:30")
        eq("real time stamped", bool(re.match(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$", c.get("real", ""))), True)
        esc = c["levels"]["l01_escape"]
        gar = c["levels"]["l02_garbage"]
        eq("Cordon free", esc["free"], 4)
        eq("Cordon sections", esc["sections"], {"af_medusa": 2, "af_ear": 1, 'af_"odd"': 1})
        eq("Cordon sources", esc["by"], {"dao": 1, "field": 1, "other": 2})
        eq("Cordon ages", esc["ages"], {"past the limit": 1, "under 1 day": 1, "unseen": 2})
        eq("Cordon owned", esc["owned"], {"actor": 1, "stalker": 1})
        eq("Garbage free", gar["free"], 2)
        eq("Garbage ages", gar["ages"], {"1-2 days": 1, "2 days or more": 1})
        eq("Garbage owned", gar["owned"], {"box": 1, "monster": 1, "other": 1})
        eq("kinds", c["kinds"], {"i_arty": 7, "i_arty_junk": 4})
        eq("due", c["due"], ["l02_garbage", "zaton"])
        with open(log_file, encoding="utf-8") as f:
            raw = f.read()
        eq("keys sorted", raw.index('"cause"') < raw.index('"date"') < raw.index('"levels"'), True)
        eq("escaped", '"af_\\"odd\\"":1' in raw, True)
        summ = [x for x in g.LOG.values() if x.startswith("[almanac-census]")]
        eq("summary", summ, ["[almanac-census] 2012-05-14 08:30 (load) on l01_escape: 4 free here, "
                             "2 free elsewhere, 5 owned, 2 levels due, 65.5 ms over 66 frames"])

        # each_object (the survey, the finds and the catalog use it): the alife's own walk where the
        # exes have it, else id by id; every object once either way, whatever fn returns
        walk_all = lua.eval("function() local t = {} each_object(function(se) t[se.id] = (t[se.id] or 0) + 1 "
                            "return true end) return t end")
        objects = {i for i in g.OBJ.keys()}
        g.CALLS = 0
        eq("each_object: the walk", dict(walk_all()), {i: 1 for i in objects})
        eq("the alife's walk, not 65k lookups", g.CALLS, 0)
        g.WALK = False
        eq("each_object: id by id", dict(walk_all()), {i: 1 for i in objects if i != 0})
        g.WALK = True
        # the despawner's state, read: its limit, its kept sections; an older copy's fields
        D = lua.eval("despawner")()
        eq("despawner: limit", D["limit"], 5 * 86400)
        eq("despawner: kept", D["keep"]["af_soul"], True)
        eq("despawner: times", D["times"][111]["sec"], g.NOW_SEC - 4 * 86400)
        g.grok_artefact_despawner = g.OLD_DESPAWNER
        D = lua.eval("despawner")()
        eq("an older despawner: limit", D["limit"], 2 * 86400)
        eq("an older despawner: age", lua.eval("age_of")(110, lua.eval("game.get_game_time()")), "1-2 days")
        g.grok_artefact_despawner = lua.eval("{ t2c = NEW_DESPAWNER.t2c }")
        eq("a despawner with nothing to read: the fallback limit", lua.eval("despawner")()["limit"], 259200)
        g.grok_artefact_despawner = None
        eq("no despawner", lua.eval("despawner")(), None)
        eq("no despawner: unseen", lua.eval("age_of")(110, lua.eval("game.get_game_time()")), "unseen")
        g.grok_artefact_despawner = g.NEW_DESPAWNER

        # an interaction that isn't the anomalies' starts nothing; an emission's end waits 30 s
        cb.actor_on_interaction("trade", None, "emission_end")
        cb.actor_on_interaction("anomalies", None, "emission_end")
        tick(29000)
        eq("emission before the wait", len(lines()), 1)
        tick(1000)
        eq("emission after the wait", [x["cause"] for x in lines()], ["load", "emission"])
        cb.actor_on_interaction("anomalies", None, "psi_storm_end")
        tick(30000)
        tick(30000)
        eq("psi storm", [x["cause"] for x in lines()], ["load", "emission", "psi storm"])
        for x in lines()[1:]:
            eq("the same world, the same count (%s)" % x["cause"], (x["levels"], x["kinds"]), (c["levels"], c["kinds"]))

        # one that falls due while another runs waits for it, and each is whole; one queued later but
        # due sooner isn't held up by the first in line
        cb.actor_on_interaction("anomalies", None, "emission_end")
        tick(30000, 10)
        cb.actor_on_interaction("anomalies", None, "psi_storm_end")
        g.CALLS = 0
        tick(30000, 1)
        eq("one census at a time", 1000 <= g.CALLS <= 1010, True)
        tick(0, 55)
        eq("the first is done, the second waits", [x["cause"] for x in lines()][3:], ["emission"])
        tick(0, 66)
        eq("then the second", [x["cause"] for x in lines()][3:], ["emission", "psi storm"])
        eq("both whole", [(x["frames"], x["levels"]) for x in lines()[3:]], [(66, c["levels"])] * 2)
        cb.actor_on_first_update()
        cb.actor_on_interaction("anomalies", None, "emission_end")
        tick(30000)
        eq("due sooner, queued later", [x["cause"] for x in lines()][5:], ["emission"])
        tick(15000)
        eq("and the load's after it", [x["cause"] for x in lines()][5:], ["emission", "load"])

        # a census that breaks, at its start or halfway, logs the error once; the game's update goes on,
        # and the next census is whole
        for what, frames in (("at its start", 0), ("halfway", 30)):
            def errors():
                return len([x for x in g.LOG.values() if x.startswith("! [almanac-census] ") and "alife broke" in x])
            before, had = len(lines()), errors()
            cb.actor_on_interaction("anomalies", None, "emission_end")
            tick(30000, frames)
            g.BROKEN = True
            try:
                tick(0)
                eq("an error stays inside, logged once (%s)" % what, errors() - had, 1)
            except Exception as e:
                fails.append("an error escaped the census (%s): %s" % (what, str(e).splitlines()[0]))
            g.BROKEN = False
            tick(0)
            eq("no line for a broken census (%s)" % what, len(lines()), before)
            cb.actor_on_interaction("anomalies", None, "psi_storm_end")
            tick(30000)
            eq("the next is whole (%s)" % what, [(x["frames"], x["levels"]) for x in lines()[before:]],
               [(66, c["levels"])])

        # a log that can't be written still gives the summary line
        g.OUTDIR = os.path.join(tmp, "no", "such", "dir").replace("\\", "/")
        before = len([x for x in g.LOG.values() if x.startswith("[almanac-census]")])
        cb.actor_on_interaction("anomalies", None, "emission_end")
        try:
            tick(30000)
        except Exception as e:
            fails.append("an unwritable log broke the update: %s" % str(e).splitlines()[0])
        after = len([x for x in g.LOG.values() if x.startswith("[almanac-census]")])
        eq("summary despite the log", after - before, 1)
        eq("the log failure is logged", any(x.startswith("! [almanac-census] the log:") for x in g.LOG.values()), True)

        # a full log: put aside as the old one, a new one started; the next time, the one before
        # goes. One another program holds is written on, and says so
        g.OUTDIR = tmp.replace("\\", "/")
        had = len(lines())
        old_file = os.path.join(tmp, "almanac_census.old.jsonl")

        def sizes():
            return tuple(len(open(p, encoding="utf-8").read().splitlines()) if os.path.isfile(p) else None
                         for p in (log_file, old_file))

        def another():
            cb.actor_on_interaction("anomalies", None, "emission_end")
            tick(30000)
            return sizes()
        eq("the log's limit", g.MAX_BYTES, 5 * 1024 * 1024)
        eq("far from it", sizes(), (had, None))
        g.MAX_BYTES = os.path.getsize(log_file) + 1
        eq("a byte under the limit", another(), (had + 1, None))
        eq("full: a new one, the full one beside it", another(), (1, had + 1))
        g.MAX_BYTES = 1
        with open(log_file + ".tmp", "w") as f:
            f.write("left by a game that stopped halfway")
        eq("full again: the one before goes", (another(), os.path.exists(log_file + ".tmp")), ((1, 1), False))
        said = len(g.LOG)
        lua.execute("RENAME = os.rename; os.rename = function() return nil, 'locked' end")
        eq("one that can't be moved is written on", another(), (2, 1))
        lua.execute("os.rename = RENAME")
        eq("and says so", [("the log is full" in x and "locked" in x) for x in list(g.LOG.values())[said:]], [True, False])
    except Exception as e:
        fails.append("the run crashed: %s" % str(e).splitlines()[0])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in fails:
        print("FAIL " + f)
    if fails:
        sys.exit(1)
    print("ok: %d checks" % n[0])


if __name__ == "__main__":
    main()
