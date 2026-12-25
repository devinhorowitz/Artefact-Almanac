"""Check the Artefact Almanac and install it as an MO2 mod.

Checks: every script compiles under LuaJIT 2.0, every script's VERSION matches this build's, every
XML parses, the string ids and textures in use are defined, every language has the English ids, and
the tests pass. Only then mirrors gamedata/ into <mods>\\Artefact Almanac\\gamedata (files no
longer in the source are removed there) and writes its meta.ini.

Installing into the live MO2 folder counts as a launch for the shared game lock: it refuses
unless MO2 and the game are closed and the lock (ALMANAC_LOCK, default
<ALMANAC_GAMMA>\\_baseline\\state\\game-lock.txt) is held by the Almanac ("almanac ...").

    build.py                      check and install into <ALMANAC_GAMMA>\\mods
    build.py --check              check only
    build.py --mods <folder>      install into another MO2 mods folder (no lock needed)
"""
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lua_jit import L  # noqa: E402

ROOT = os.path.dirname(HERE)
GD = os.path.join(ROOT, "gamedata")
NAME = "Artefact Almanac"
VERSION = "1.2.3"
TESTS = ["test_census.py", "test_ingame_census.py", "test_catalog.py", "test_trees.py", "test_page.py", "test_found.py", "test_learn.py", "test_survey.py"]
GAMMA = os.environ.get("ALMANAC_GAMMA", r"D:\GAMMA")
LOCK = os.environ.get("ALMANAC_LOCK", os.path.join(GAMMA, "_baseline", "state", "game-lock.txt"))

META = """[General]
modid=0
version={version}
newestVersion=
category=
installationFile=
repository=
gameName=stalkeranomaly
comments=Artefact Almanac {version}: a guide to the Zone's artifacts.
notes="Built from the Artefact-Almanac repo by tools/build.py. Do not edit here: rebuild."
url=https://github.com/devinhorowitz/Artefact-Almanac
hasCustomURL=true
"""


def check():
    bad = []
    lua = L.LuaRuntime()
    compiles = lua.eval("function(s, n) local f, e = loadstring(s, n) return e end")
    n_lua = 0
    for root, _, files in os.walk(GD):
        for f in files:
            if not f.endswith(".script"):
                continue
            p = os.path.join(root, f)
            text = open(p, encoding="latin-1").read()
            n_lua += 1
            err = compiles(text, f)
            if err:
                bad.append("%s: %s" % (p, err))
            m = re.search(r'(?m)^VERSION = "([^"]+)"', text)
            if m and m.group(1) != VERSION:
                bad.append("%s's VERSION is %s, this build's is %s" % (f, m.group(1), VERSION))
    print("scripts compile: %d, version %s" % (n_lua, VERSION))
    if n_lua == 0:
        bad.append("no scripts under " + GD)
    # every XML parses (string tables as windows-1251); a UI file's first element is <w>, since the
    # engine's UI parser gives up on anything before it and every widget is then nil
    n_xml = 0
    tables = {}     # language -> string id -> text
    tex_defined, tex_used = set(), set()
    for root, _, files in os.walk(GD):
        for f in files:
            if not f.endswith(".xml"):
                continue
            p = os.path.join(root, f)
            text = open(p, "rb").read().decode("cp1251")
            body = text.split("?>", 1)[1] if text.startswith("<?xml") else text
            try:
                tree = ET.fromstring(body)
                n_xml += 1
            except ET.ParseError as e:
                bad.append("%s: %s" % (p, e))
                continue
            if os.path.basename(root) == "ui" and tree.tag != "w":
                bad.append("%s: the root element is <%s>, not <w>" % (p, tree.tag))
            if "\\text\\" in p or "/text/" in p:
                t = tables.setdefault(os.path.basename(root), {})
                for s in tree.iter("string"):
                    t[s.get("id")] = s.findtext("text") or ""
            if os.path.basename(root) == "textures_descr":
                tex_defined |= {t.get("id") for t in tree.iter("texture")}
            elif os.path.basename(root) == "ui":
                tex_used |= {t.text.strip() for t in tree.iter("texture") if (t.text or "").strip().startswith("almanac_")}
    # every string id the scripts and UI files name is in the English table (another language
    # falls back to it); every other language has the English ids, no others, and the same %s in each
    eng = tables.get("eng", {})
    defined = set(eng)
    for lang, t in sorted(tables.items()):
        if lang == "eng":
            continue
        for sid in sorted(set(eng) - set(t)):
            bad.append("%s: %s isn't translated" % (lang, sid))
        for sid in sorted(set(t) - set(eng)):
            bad.append("%s: %s isn't in the English table" % (lang, sid))
        for sid in sorted(set(t) & set(eng)):
            if t[sid].count("%s") != eng[sid].count("%s"):
                bad.append("%s: %s has %d %%s, the English %d" % (lang, sid, t[sid].count("%s"), eng[sid].count("%s")))
    used = set()
    for root, _, files in os.walk(GD):
        for f in files:
            if f.endswith((".script", ".xml")) and "\\text\\" not in os.path.join(root, f):
                used |= set(re.findall(r"\b((?:st|ui_mcm)_almanac_[a-z0-9_]+)", open(os.path.join(root, f), encoding="latin-1").read()))
    for sid in sorted(used - defined):
        # MCM builds an option's ids itself (ui_mcm_almanac_<id>, _desc); prefixes used to build
        # ids in code end in "_"
        if not sid.endswith("_"):
            bad.append("string id %s is used but not defined" % sid)
    print("xml parse: %d, string ids used: %d, defined: %d, languages: %s"
          % (n_xml, len(used), len(defined), ", ".join(sorted(tables))))
    # every texture id the UI files and scripts name is described, a 3t button's by its four states
    for root, _, files in os.walk(GD):
        for f in files:
            if f.endswith(".script"):
                text = open(os.path.join(root, f), encoding="latin-1").read()
                tex_used |= set(re.findall(r'"(almanac_(?:app|px|mark|tab)[a-z0-9_]*)"', text))
    for tid in sorted(tex_used):
        if tid not in tex_defined and not all(tid + s in tex_defined for s in ("_e", "_h", "_t", "_d")):
            bad.append("texture id %s is used but not described" % tid)
    print("texture ids used: %d, described: %d" % (len(tex_used), len(tex_defined)))
    for t in TESTS:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, t)], capture_output=True, text=True)
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]
        print("%-24s %s" % (t, last))
        if r.returncode != 0:
            bad.append(t + ": " + last)
    return bad


def lock_is_ours():
    out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout
    busy = [e for e in ("ModOrganizer.exe", "AnomalyDX11AVX.exe") if e in out]
    held = open(LOCK, encoding="utf-8").read().strip() if os.path.isfile(LOCK) else "(no lock file)"
    if busy or not held.startswith("almanac "):
        return "refused: lock=%r running=%s (take the lock first)" % (held, busy)
    return None


def install(mods):
    dest = os.path.join(mods, NAME)
    dest_gd = os.path.join(dest, "gamedata")
    os.makedirs(dest_gd, exist_ok=True)
    want = set()
    for root, _, files in os.walk(GD):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), GD)
            want.add(rel.lower())
            out = os.path.join(dest_gd, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copy2(os.path.join(root, f), out)
    removed = 0
    for root, _, files in os.walk(dest_gd):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), dest_gd)
            if rel.lower() not in want:
                os.remove(os.path.join(root, f))
                removed += 1
    with open(os.path.join(dest, "meta.ini"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(META.format(version=VERSION))
    print("installed %d files into %s (%d stale removed)" % (len(want), dest, removed))


def main():
    args = sys.argv[1:]
    bad = check()
    if bad:
        for b in bad:
            print("FAIL " + b)
        sys.exit(1)
    if "--check" in args:
        return
    if "--mods" in args:
        install(args[args.index("--mods") + 1])
        return
    refused = lock_is_ours()
    if refused:
        sys.exit(refused)
    install(os.path.join(GAMMA, "mods"))


if __name__ == "__main__":
    main()
