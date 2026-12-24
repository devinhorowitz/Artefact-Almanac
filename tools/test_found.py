"""Run almanac_found.script under LuaJIT 2.0 against a made-up actor and check the finds it keeps.

The world: a pack holding an artifact, a lead box with another inside and a gun; then artifacts
taken from the ground, a trader, a dead stalker, a living one, a stash, the Melter's window and a
talk. Checked: the quiet scan at the first update (and a take before it), one find per artifact,
a container counting as what it holds, how each find came and its words, the PDA message and MCM's
switch for it, one message for finds made together, other words for one heard of first, the
artifacts stored in boxes at a save's first load with the Almanac (no message when one is taken
later; not noted on a later load; kept in the save; dropped once no box holds one), the date, the
counts, a save and a load into a fresh copy of the script, and a load of a broken record. With a
stand-in for Artefact Identification: no message for a type still to be identified until it is.

    python test_found.py            the real script
    python test_found.py MUTANT     a broken copy (see MUTANTS); the run must fail
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lua_jit import L  # noqa: E402

SCRIPT = os.path.join(HERE, "..", "gamedata", "scripts", "almanac_found.script")

#: name -> (text in the script, its broken replacement); each must make this test fail
MUTANTS = {
    "container": ('    if kind == "i_arty_cont" then\n', "    if false then\n"),
    "once": ("    if not a or found[a] then\n", "    if not a then\n"),
    "quiet_scan": ("mark(obj:section(), true, carried)", "mark(obj:section(), false, carried)"),
    "before_scan": ("    if not scanned then\n        mark(sec, true, carried)\n",
                    "    if not scanned then\n        mark(sec, false, take_source())\n"),
    "trade": ('            if gui.mode == "trade" then\n', "            if false then\n"),
    "living": ("            elseif IsStalker(partner) and living(gui, partner) then\n", "            elseif false then\n"),
    "craft": ("    if ws and ws:IsShown() then\n", "    if false then\n"),
    "news_off": ("    return not (ok and v == false)\n", "    return true\n"),
    "load_plain": ("                out[sec] = plain(at)\n", "                out[sec] = at\n"),
    "learn_found": ("    if not a or learned[a] or (found[a] and not hidden(a)) then\n", "    if not a or learned[a] then\n"),
    "learn_once": ("    if not a or learned[a] or (found[a] and not hidden(a)) then\n", "    if not a or (found[a] and not hidden(a)) then\n"),
    "learn_hidden": ("    if not a or learned[a] or (found[a] and not hidden(a)) then\n", "    if not a or learned[a] or found[a] then\n"),
    "hidden_message": ("    if not quiet and not hidden(a) then\n", "    if not quiet then\n"),
    "identified_message": ("    if a and found[a] and not almanac_page.jailbreak() then\n", "    if false then\n"),
    "identified_sync": ('how ~= "sync" and artifact_of(sec)', "artifact_of(sec)"),
    "identified_found": ("    if a and found[a] and not almanac_page.jailbreak() then\n", "    if a and not almanac_page.jailbreak() then\n"),
    "identified_jailbreak": ("    if a and found[a] and not almanac_page.jailbreak() then\n", "    if a and found[a] then\n"),
    "identified_words": ('jailbreak() then\n        announce(learned[a] and "held" or "new", a)', 'jailbreak() then\n        announce("new", a)'),
    "identified_undeclared": ("    if almanac_page and almanac_page.identification() then\n", "    if true then\n"),
    "learn_saved": (", learned = plain_all(learned),", ","),
    "learn_quiet": ("    learned[a] = at\n    if not quiet then\n", "    learned[a] = at\n    if true then\n"),
    "strip_comma": ('s = ok and type(s) == "string" and s:gsub("[,%s]+$", "") or nil',
                    's = ok and type(s) == "string" and s or nil'),
    "vertex_check": ("    if gg and gg:valid_vertex_id(place.gv) then\n", "    if gg then\n"),
    "schema": ("m_data.almanac = { v = SCHEMA, found = plain_all(found)", "m_data.almanac = { found = plain_all(found)"),
    "survey_saved": ("survey = ok and survey or nil, stored = ids, seen = counts }", "survey = nil, stored = ids, seen = counts }"),
    "survey_restored": ("        pcall(almanac_survey.restore, type(d) == \"table\" and d.survey or nil)\n", ""),
    "who": ('s = string.format(s, (how.who and how.who ~= "") and how.who or T("st_almanac_by_someone"))',
            's = string.format(s, T("st_almanac_by_someone"))'),
    "no_batch": ("    queue.due = queue.due or time_global() + BATCH_MS\n", "    queue.due = time_global()\n"),
    "held_words": ('not hidden(a) then\n        announce(learned[a] and "held" or "new", a)', 'not hidden(a) then\n        announce("new", a)'),
    "learn_batched": ('    learned[a] = at\n    if not quiet then\n        announce("new", a)',
                      '    learned[a] = at\n    if not quiet then\n        announce("held", a)'),
    "stored_quiet": ("        mark(sec, true, how)\n        return\n", "        mark(sec, false, how)\n        return\n"),
    "stored_kept": ("        stored[id] = nil\n        local how", "        local how"),
    "stored_first_only": ("pcall(first and note_stored or prune_stored)", "pcall(note_stored)"),
    "stored_saved": ("stored = ids, seen = counts }", "seen = counts }"),
    "stored_boxes_only": ("        if artifact_of(se:section_name()) and in_box(sim, se) then\n",
                          "        if artifact_of(se:section_name()) then\n"),
    "prune": ("        if not in_box(sim, sim:object(id)) then\n", "        if false then\n"),
    "no_key_first": ("    first = d == nil\n", "    first = true\n"),
    "seen_ground_only": ('    if how.kind == "ground" then\n', "    if true then\n"),
    "given": ('kind = own and "given" or "ground"', 'kind = "ground"'),
    "given_pack_only": ("made and se.parent_id == 0 and se:section_name()", "made and se:section_name()"),
    "given_reused_id": ("    owned[se.id] = made and se.parent_id == 0 and se:section_name() or nil\n",
                        "    owned[se.id] = made and se.parent_id == 0 and se:section_name() or owned[se.id]\n"),
    "given_released": ("made and se.parent_id == 0 and", "se.parent_id == 0 and"),
    "given_same_section": ("    local own = owned[id] == sec\n", "    local own = owned[id]\n"),
    "record_kept": ("        return record(se, made, ...)\n", ""),
    "record_guarded": ("            pcall(note_made, se, made)\n", "            note_made(se, made)\n"),
    "retaken": ("    owned[id] = sec\n", ""),
    "stored_no_window": ('            how.kind = "stash"      -- out of its box with no window open\n', ""),
    "seen_first_find": ('    if at and at.lvl and at.how and at.how.kind == "ground" then\n', "    if false then\n"),
    "seen_order": ("            return n[x] > n[y]\n", "            return n[x] < n[y]\n"),
    "seen_saved": ("stored = ids, seen = counts }", "stored = ids }"),
    "seen_plain": ("                    seen[sec][lvl] = tonumber(k)\n", "                    seen[sec][lvl] = k\n"),
}

WORLD = r"""
LOG, NEWS = {}, {}
function printf(fmt, ...)
    local p, i = { ... }, 0
    fmt = string.gsub(tostring(fmt), "%%s", function() i = i + 1 return tostring(p[i]) end)
    LOG[#LOG + 1] = fmt
end
STR = { st_almanac_new_entry = "New: %s", st_almanac_now_held = "Held: %s", st_almanac_in = "in %s", l01_escape = "Cordon",
        st_almanac_got_ground = "picked up", st_almanac_got_trade = "bought from %s",
        st_almanac_got_body = "taken from %s", st_almanac_got_gift = "given by %s",
        st_almanac_got_stash = "from a stash", st_almanac_got_craft = "made", st_almanac_got_carried = "carried",
        st_almanac_by_someone = "someone", st_almanac_title = "Almanac",
        st_almanac_got_news = "radio, %s found one", st_almanac_got_task = "%s asked" }
game = {
    translate_string = function(id) return STR[id] or id end,
    get_game_time = function() return { get = function() return 2012, 5, 14, 8, 30, 0, 0 end } end,
}
LEVEL = "l01_escape"
level = { name = function() return LEVEL end }
KIND = { af_k = "i_arty", af_l = "i_arty", af_m = "i_arty",
         af_a = "i_arty", af_b = "i_arty_junk", af_c = "i_arty", af_d = "i_arty", af_e = "i_arty",
         af_f = "i_arty", af_g = "i_arty", af_h = "i_arty", af_i = "i_arty", af_j = "i_arty",
         af_b_lead_box = "i_arty_cont", wpn_pm = "w_pistol" }
function SYS_GetParam(_, sec, key, def) return key == "kind" and KIND[sec] or def end
NAMES = { af_a = "Ay", af_b = "Bee", af_c = "Cee", af_d = "Dee" }
ini_sys = { r_string_ex = function(_, s, k) return k == "inv_name" and NAMES[s] or nil end }
almanac_data = { held_by = function(sec) return (sec:gsub("_lead_box$", "")) end }
MCM = {}
ui_mcm = { get = function(k) return MCM[k] end }
function vector() return { set = function(self, x, y, z) self.x, self.y, self.z = x, y, z return self end } end
function game_graph()
    return { valid_vertex_id = function(_, gv) return gv < 100 end,
             vertex = function(_, gv)
                 if gv >= 100 then error("no such vertex") end
                 return { level_id = function() return 1 end }
             end }
end
-- the alife's objects: a box, what it holds, what lies free
OBJS = {}
function alife() return { level_name = function(_, id) return "l01_escape" end,
                          object = function(_, id) return OBJS[id] end } end
function IsInvbox(o) return o.box == true end
function sobj(id, sec, parent, box)
    OBJS[id] = { id = id, parent_id = parent or 65535, box = box, section_name = function() return sec end }
end
almanac_census = { each_object = function(fn) for _, o in pairs(OBJS) do fn(o) end end }
RECORDED = {}
function alife_record(se, made) RECORDED[#RECORDED + 1] = made end
NOW = 0
function time_global() return NOW end
dynamic_news_helper = { GetPointDescription = function(t) return "in Cordon, near the village, " end }
function obj_at(gv, extra)
    local o = extra or {}
    o.game_vertex_id = function() return gv end
    o.position = function() return { x = 1.23, y = 2, z = 3 } end
    return o
end
TALK = false
INV = { "af_a", "af_b_lead_box", "wpn_pm" }
db = { actor = obj_at(5, {
    give_game_news = function(_, title, text) NEWS[#NEWS + 1] = title .. "|" .. text end,
    iterate_inventory = function(self, fn)
        for _, s in ipairs(INV) do fn(self, { section = function() return s end }) end
    end,
    is_talking = function() return TALK end,
}) }
NEXT_ID = 1000
function item(sec, id)
    if not id then NEXT_ID = NEXT_ID + 1 id = NEXT_ID end
    return { section = function() return sec end, id = function() return id end }
end
function IsStalker(o) return o.stalker == true end
SPEAKER = { character_name = function() return "Barman" end, game_vertex_id = function() return 7 end,
            position = function() return { x = 0, y = 0, z = 0 } end }
function get_speaker() return SPEAKER end
GUI = nil
ui_inventory = setmetatable({}, { __index = function(_, k) if k == "GUI" then return GUI end end })
WS = { IsShown = function() return false end }
ui_workshop = { GUI = WS }
function window(mode, partner, extra)
    local g = extra or {}
    g.mode = mode
    g.IsShown = function() return true end
    g.GetPartner = function() return partner end
    return g
end
function npc(name, alive)
    return obj_at(8, { stalker = true, character_name = function() return name end, alive = function() return alive end })
end
CALLBACKS = {}
function RegisterScriptCallback(name, fn) CALLBACKS[name] = fn end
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
    fails = []
    n = [0]

    def eq(what, got, want):
        n[0] += 1
        if got != want:
            fails.append("%s: got %r, want %r" % (what, got, want))

    try:
        lua = L.LuaRuntime(unpack_returned_tuples=True)
        g = lua.globals()
        lua.execute(WORLD)
        load = lua.eval("function(src) local e = setmetatable({}, { __index = _G }) "
                        "local f = assert(loadstring(src, 'almanac_found')) setfenv(f, e) f() return e end")
        F = load(src)
        F.on_game_start()
        cb = g.CALLBACKS
        eq("callbacks", sorted(cb.keys()), ["actor_on_first_update", "actor_on_item_take", "actor_on_update",
                                            "load_state", "save_state"])

        def kind(sec):
            at = F.found_at(sec)
            return at and at.how and at.how.kind

        def news():
            return list(g.NEWS.values())

        def wait(ms=2000):
            g.NOW = g.NOW + ms
            cb.actor_on_update(0)

        cb.load_state(lua.table_from({}))
        # a take before the first update (the engine's own, at load) counts as carried, quietly
        cb.actor_on_item_take(g.item("af_e"))
        eq("before the scan", (kind("af_e"), news()), ("carried", []))
        cb.actor_on_first_update()
        eq("scan", (kind("af_a"), kind("af_b"), F.is_found("wpn_pm"), F.is_found("af_b_lead_box")),
           ("carried", "carried", False, False))
        eq("scan is quiet", news(), [])
        # from the ground: a find and a message; the same again: nothing
        cb.actor_on_item_take(g.item("af_c"))
        eq("ground", kind("af_c"), "ground")
        wait(1000)
        eq("no message before the batch's time", news(), [])
        wait(600)
        eq("message", news(), ["Almanac|New: Cee"])
        cb.actor_on_item_take(g.item("af_c"))
        cb.actor_on_item_take(g.item("af_a"))
        wait()
        eq("once each", (len(news()), kind("af_a")), (1, "carried"))
        # bought, from a body, given by a living stalker, from a stash
        g.GUI = g.window("trade", g.npc("Sakharov", True))
        cb.actor_on_item_take(g.item("af_d"))
        wait()
        eq("trade", (kind("af_d"), F.found_at("af_d").how.who), ("trade", "Sakharov"))
        eq("trade words", F.describe(F.found_at("af_d")), "bought from Sakharov in Cordon, near the village")
        g.GUI = g.window("loot", g.npc("Vasya", False))
        cb.actor_on_item_take(g.item("af_f"))
        wait()
        eq("body", (kind("af_f"), F.describe(F.found_at("af_f"))), ("body", "taken from Vasya in Cordon, near the village"))
        g.GUI = g.window("loot", g.npc("Petya", True))
        cb.actor_on_item_take(g.item("af_g"))
        wait()
        eq("living", kind("af_g"), "gift")
        g.GUI = g.window("loot", g.obj_at(9, {}), lua.table_from({"npc_is_box": True}))
        cb.actor_on_item_take(g.item("af_h"))
        wait()
        eq("stash", kind("af_h"), "stash")
        g.GUI = None
        g.WS.IsShown = lua.eval("function() return true end")
        cb.actor_on_item_take(g.item("af_i"))
        wait()
        eq("craft", kind("af_i"), "craft")
        g.WS.IsShown = lua.eval("function() return false end")
        g.TALK = True
        g.MCM["almanac/news"] = False
        cb.actor_on_item_take(g.item("af_j"))
        wait()
        eq("talk", (kind("af_j"), F.found_at("af_j").how.who), ("gift", "Barman"))
        # six messages before the switch (ground, trade, body, gift, stash, craft), none after it
        eq("silenced", (len(news()), any("(silenced)" in x for x in g.LOG.values())), (6, True))
        g.TALK = False
        g.MCM["almanac/news"] = None
        # heard of: once, never for what's found, quietly when asked, in words like a find
        place = lua.table_from({"gv": 5, "x": 1, "y": 2, "z": 3})
        eq("learn", F.learn("af_k", lua.table_from({"kind": "news", "who": "Vasya", "place": place})), "af_k")
        wait()
        eq("learn message", news()[-1], "Almanac|New: af_k")
        eq("learn words", F.describe(F.learned_at("af_k")), "radio, Vasya found one in Cordon, near the village")
        eq("learn once", F.learn("af_k", lua.table_from({"kind": "task", "who": "X"})), None)
        eq("learn what's found", (F.learn("af_a", lua.table_from({"kind": "task"})), F.is_learned("af_a")), (None, False))
        before = len(news())
        eq("learn quietly", (F.learn("af_l", lua.table_from({"kind": "task", "who": "Sid"}), True), len(news()) - before), ("af_l", 0))
        wait()
        eq("learn quietly: nothing later either", len(news()) - before, 0)
        eq("learned isn't found", (F.is_learned("af_l"), F.is_found("af_l")), (True, False))
        # taken together: one message; one heard of first, in its own words after it
        before = len(news())
        g.NAMES.af_m, g.NAMES.af_n = "Em", "En"
        g.KIND.af_n = "i_arty"
        cb.actor_on_item_take(g.item("af_m"))
        wait(500)
        cb.actor_on_item_take(g.item("af_k"))
        wait(500)
        cb.actor_on_item_take(g.item("af_n"))
        wait()
        eq("taken together", news()[before:], ["Almanac|New: Em, En", "Almanac|Held: af_k"])
        eq("heard of, then found", (F.is_found("af_k"), F.is_learned("af_k")), (True, True))
        # heard of on a looted PDA, three at once: one message
        before = len(news())
        for sec in ("af_p1", "af_p2", "af_p3"):
            g.KIND[sec] = "i_arty"
            F.learn(sec, lua.table_from({"kind": "pda", "who": "Vasya"}))
        wait()
        eq("heard of together", news()[before:], ["Almanac|New: af_p1, af_p2, af_p3"])
        # where it was picked up: each pickup off the ground counts its level (a first find from the
        # ground too), most first (two in Cordon so far); what's bought counts nowhere
        eq("seen: a first find from the ground", list(F.seen_on("af_c").values()), ["l01_escape"])
        g.LEVEL = "l02_garbage"
        for _ in range(3):
            cb.actor_on_item_take(g.item("af_c"))
        g.LEVEL = "l01_escape"
        eq("seen: most first", list(F.seen_on("af_c").values()), ["l02_garbage", "l01_escape"])
        g.GUI = g.window("trade", g.npc("Sakharov", True))
        cb.actor_on_item_take(g.item("af_d"))
        g.GUI = None
        eq("seen: not what's bought", list(F.seen_on("af_d").values()), [])
        wait()
        # made in the player's pack (a task's reward): received, no level counted; made on the ground
        # with the same id later, a pickup; dropped and taken back, no second pickup
        g.KIND.af_r, g.KIND.af_s = "i_arty", "i_arty"
        def record(id, sec, parent, made=True):
            g.sobj(id, sec, parent)
            g.alife_record(g.OBJS[id], made)
            g.OBJS[id] = None
        record(500, "af_r", 0)
        cb.actor_on_item_take(g.item("af_r", 500))
        eq("a reward: received", (kind("af_r"), list(F.seen_on("af_r").values())), ("given", []))
        record(500, "af_s", 65535)
        cb.actor_on_item_take(g.item("af_s", 500))
        eq("made on the ground: picked up", (kind("af_s"), list(F.seen_on("af_s").values())), ("ground", ["l01_escape"]))
        g.LEVEL = "l05_bar"
        cb.actor_on_item_take(g.item("af_s", 500))
        eq("dropped and taken back: no level", list(F.seen_on("af_s").values()), ["l01_escape"])
        # its id given up, then a field's (made by the engine, unrecorded): a pickup; so is one whose
        # id was another section's
        record(500, "af_s", 0, False)
        cb.actor_on_item_take(g.item("af_s", 500))
        g.LEVEL = "l02_garbage"
        cb.actor_on_item_take(g.item("af_r", 500))
        eq("an id used again: a pickup", (list(F.seen_on("af_s").values()), list(F.seen_on("af_r").values())),
           (["l01_escape", "l05_bar"], ["l02_garbage"]))
        # the game's own count goes on, whatever it's handed
        lua.execute("alife_record(nil, true) alife_record({}, true) alife_record(5, false)")
        eq("the game's count", list(g.RECORDED.values()), [True, True, False, True, True, False])
        g.LEVEL = "l01_escape"
        wait()
        g.MCM["almanac/news"] = False
        eq("date", F.date_of(F.found_at("af_c")), "14.05.2012")
        eq("count", (F.count_found(), F.count_found(lua.table_from(["af_a", "af_x"]))), (15, 1))
        # a place whose vertex isn't on this mod list: the level alone; a find with no how: the level
        eq("no vertex", F.place_text(lua.table_from({"gv": 500, "x": 0, "y": 0, "z": 0}), "l01_escape"), "in Cordon")
        eq("no how", F.describe(lua.table_from({"lvl": "l01_escape"})), "Cordon")
        # save, and load into a fresh copy
        m = lua.table_from({})
        lua.execute("SURVEY_IN = nil almanac_survey = { state = function() return { asked = 1 } end, "
                    "restore = function(t) SURVEY_IN = t end }")
        cb.save_state(m)
        eq("schema", m.almanac.v, 1)
        eq("the survey saved beside the finds", m.almanac.survey.asked, 1)
        saved = m.almanac.found
        eq("saved", sorted(saved.keys()), ["af_a", "af_b", "af_c", "af_d", "af_e", "af_f", "af_g", "af_h", "af_i", "af_j",
                                           "af_k", "af_m", "af_n", "af_r", "af_s"])
        F2 = load(src)
        F2.on_game_start()
        g.CALLBACKS.load_state(m)
        eq("the survey restored", g.SURVEY_IN.asked, 1)
        g.almanac_survey = None
        eq("loaded", (F2.count_found(), F2.describe(F2.found_at("af_d")), F2.found_at("af_d").how.place.x),
           (15, "bought from Sakharov in Cordon, near the village", 1.2))
        eq("seen loaded", list(F2.seen_on("af_c").values()), ["l02_garbage", "l01_escape"])
        eq("learned loaded", (F2.is_learned("af_k"), F2.is_learned("af_l"), F2.describe(F2.learned_at("af_l"))),
           (True, True, "Sid asked in Cordon"))
        # a broken record: a string where a find should be, a number for a section
        bad = lua.eval("function() return { almanac = { v = 1, found = { af_a = 'x', [3] = {}, af_c = { y = 2012 } }, "
                       "seen = { af_a = 'x', [3] = {}, af_c = { l01_escape = '3', l02_garbage = 2, l03 = 'nope', [4] = 1 } } } } end")()
        F3 = load(src)
        F3.on_game_start()
        g.CALLBACKS.load_state(bad)
        eq("broken record", (F3.is_found("af_a"), F3.is_found("af_c"), F3.count_found()), (False, True, 1))
        eq("broken seen", list(F3.seen_on("af_c").values()), ["l01_escape", "l02_garbage"])
        # a save from before the count: its first find from the ground counts
        F8 = load(src)
        F8.on_game_start()
        g.CALLBACKS.load_state(lua.eval("function() return { almanac = { v = 1, found = { af_c = { y = 2012, lvl = 'l05', "
                                        "how = { kind = 'ground' } }, af_d = { y = 2012, lvl = 'l05', how = { kind = 'trade' } } } } } end")())
        eq("an older save's ground find", (list(F8.seen_on("af_c").values()), list(F8.seen_on("af_d").values())), (["l05"], []))
        F4 = load(src)
        F4.on_game_start()
        g.CALLBACKS.load_state(lua.table_from({"almanac": "garbage"}))
        eq("broken key", F4.count_found(), 0)

        # a save's first load with the Almanac: what lies in boxes is noted, and taking it later is
        # quiet; what lies free, or in a box only later, is news
        g.MCM["almanac/news"] = None
        g.INV = lua.table_from([])
        g.sobj(50, "box", None, True)
        g.sobj(51, "stalker", None, False)
        g.sobj(60, "af_s1", 50)             # in the box
        g.sobj(61, "af_s2", None)           # free
        g.sobj(62, "af_s3_lead_box", 50)    # a container in the box
        g.sobj(63, "wpn_pm", 50)            # not an artifact
        g.sobj(64, "af_s4", 51)             # a stalker's
        g.sobj(65, "af_s5", 50)             # in the box, left there
        for sec in ("af_s1", "af_s2", "af_s3", "af_s4", "af_s5", "af_s6", "af_s7"):
            g.KIND[sec] = "i_arty"
        g.KIND["af_s3_lead_box"] = "i_arty_cont"
        F5 = load(src)
        F5.on_game_start()
        cb = g.CALLBACKS
        cb.load_state(lua.table_from({}))
        cb.actor_on_first_update()
        g.GUI = g.window("loot", g.obj_at(9, {}), lua.table_from({"npc_is_box": True}))
        before = len(news())
        for i, sec in ((60, "af_s1"), (62, "af_s3_lead_box")):
            cb.actor_on_item_take(g.item(sec, i))
        wait()
        eq("stored: quiet", news()[before:], [])
        eq("stored: found, from a stash", (F5.is_found("af_s1"), F5.is_found("af_s3"), F5.found_at("af_s1").how.kind),
           (True, True, "stash"))
        cb.actor_on_item_take(g.item("af_s2", 61))
        cb.actor_on_item_take(g.item("af_s4", 64))
        wait()
        eq("free and a stalker's: news", news()[before:], ["Almanac|New: af_s2, af_s4"])
        m = lua.table_from({})
        cb.save_state(m)
        eq("stored: saved", [m.almanac.stored[i] for i in range(1, len(m.almanac.stored) + 1)], [65])
        # a later load: the saved ids, nothing new noted; one put in a box since is news
        g.sobj(66, "af_s6", 50)
        F6 = load(src)
        F6.on_game_start()
        cb = g.CALLBACKS
        cb.load_state(m)
        cb.actor_on_first_update()
        before = len(news())
        cb.actor_on_item_take(g.item("af_s5", 65))
        cb.actor_on_item_take(g.item("af_s6", 66))
        wait()
        eq("a later load: the saved one quiet, a new one news", news()[before:], ["Almanac|New: af_s6"])
        # one no box holds any more is dropped at the next load
        m = lua.table_from({"almanac": lua.table_from({"v": 1, "stored": lua.table_from([67, 68])})})
        g.sobj(67, "af_s7", None)           # out of its box, on the ground now
        g.sobj(68, "af_s7", 50)             # still stored
        F7 = load(src)
        F7.on_game_start()
        cb = g.CALLBACKS
        cb.load_state(m)
        cb.actor_on_first_update()
        m2 = lua.table_from({})
        cb.save_state(m2)
        eq("stored: dropped once out of a box", [m2.almanac.stored[i] for i in range(1, len(m2.almanac.stored) + 1)], [68])
        # taken out of its box with no window open (a loot-all key): still from a stash
        g.GUI = None
        cb.actor_on_item_take(g.item("af_s7", 68))
        eq("stored: no window", (F7.found_at("af_s7").how.kind, list(F7.seen_on("af_s7").values())), ("stash", []))

        # Artefact Identification (a stand-in for almanac_page.hidden): a type still to be identified is
        # kept as a find without a message, and its message comes when it's identified; its callback is
        # asked for only when the mod is there
        eq("no mod, no callback asked for", "afid_on_identified" in list(g.CALLBACKS.keys()), False)
        lua.execute("HIDDEN, JAIL = { af_u1 = true, af_u2 = true, af_u3 = true, af_u4 = true }, false almanac_page = { "
                    "hidden = function(sec) return HIDDEN[sec] == true and not JAIL end, "
                    "jailbreak = function() return JAIL end, identification = function() return {} end }")
        for sec in ("af_u1", "af_u2", "af_u3", "af_u4", "af_v"):
            g.KIND[sec] = "i_arty"
        F9 = load(src)
        F9.on_game_start()
        cb = g.CALLBACKS
        g.INV = lua.table_from([])
        cb.load_state(lua.table_from({"almanac": lua.table_from({"v": 1})}))
        cb.actor_on_first_update()

        def identify(sec, how="quiet"):
            g.HIDDEN[sec] = None
            cb.afid_on_identified(sec, how)

        before = len(news())
        cb.actor_on_item_take(g.item("af_u1"))
        cb.actor_on_item_take(g.item("af_u2"))
        cb.actor_on_item_take(g.item("af_v"))
        wait()
        eq("hidden: no message, another's as ever", news()[before:], ["Almanac|New: af_v"])
        eq("hidden: kept as a find", (F9.is_found("af_u1"), F9.found_at("af_u1").how.kind), (True, "ground"))
        # named on the radio while the player holds one: heard of, as if he held none
        before = len(news())
        eq("hidden: heard of", F9.learn("af_u2", lua.table_from({"kind": "news", "who": "Vasya"})), "af_u2")
        eq("not hidden: not heard of once found", F9.learn("af_v", lua.table_from({"kind": "news", "who": "Vasya"})), None)
        eq("hidden: heard of once", F9.learn("af_u2", lua.table_from({"kind": "news", "who": "Petya"})), None)
        wait()
        eq("hidden: heard of, its message", news()[before:], ["Almanac|New: af_u2"])
        # both identified in one talk, with one never held: one message each way
        before = len(news())
        identify("af_u1")
        identify("af_u2", "local")
        identify("af_u3")
        wait()
        eq("identified: the messages", news()[before:], ["Almanac|New: af_u1", "Almanac|Held: af_u2"])
        # a co-op host's list at a load: nothing; under the jailbreak its message came with the find
        before = len(news())
        cb.afid_on_identified("af_u1", "sync")
        wait()
        eq("identified: a host's list is no news", news()[before:], [])
        g.JAIL = True
        cb.actor_on_item_take(g.item("af_u4"))
        wait()
        identify("af_u4")
        wait()
        eq("jailbreak: once, with the find", news()[before:], ["Almanac|New: af_u4"])
        g.almanac_page = None
    except Exception as e:
        fails.append("the run crashed: %s" % str(e).splitlines()[0])
    for f in fails:
        print("FAIL " + f)
    if fails:
        sys.exit(1)
    print("ok: %d checks" % n[0])


if __name__ == "__main__":
    main()
