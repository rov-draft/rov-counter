"""Fetch current-patch ranked stats, counters and balance changes from RoV LAB (rovlab.app).

usage: python3 -I tools/fetch_rovlab.py sources/rovlab
Writes stats.json ({slug: win/pick/ban/tier} + patch), counters.json ({hero: {counter: strength}})
and changes.json (buff/nerf entries of the last patches).
"""
import json, subprocess, sys, urllib.parse

out = sys.argv[1]


def get(table, query):
    url = f"https://rovlab.app/api/sb?t={table}&q={urllib.parse.quote(query, safe='')}"
    raw = subprocess.run(["curl", "-sf", "-A", "Mozilla/5.0", url], capture_output=True, check=True).stdout
    return json.loads(raw)


patch = get("patches", "select=id,code,released_at&order=released_at.desc.nullslast&limit=1")[0]
heroes = get("heroes", "select=id,slug,name,lane,lanes&order=name.asc")
slug = {h["id"]: h["slug"] for h in heroes}
stats = get("hero_stats", f"select=hero_id,win_rate,pick_rate,ban_rate,tier,matches&patch_id=eq.{patch['id']}&rank_tier=eq.all")
counters = get("hero_counters", "select=hero_id,counter_hero_id,strength&limit=5000")
changes = get("hero_balance_changes", "select=hero_id,kind,changed_at&changed_at=gte.2026-11-07&order=changed_at.desc")

json.dump({"patch": patch["code"], "released": patch["released_at"],
           "heroes": {slug[s["hero_id"]]: {k: s[k] for k in ("win_rate", "pick_rate", "ban_rate", "tier", "matches")} for s in stats},
           "lanes": {h["slug"]: h["lane"] for h in heroes}},
          open(f"{out}/stats.json", "w"), ensure_ascii=False, indent=1)
table = {}
for c in counters:
    table.setdefault(slug[c["hero_id"]], {})[slug[c["counter_hero_id"]]] = c["strength"]
json.dump(table, open(f"{out}/counters.json", "w"), ensure_ascii=False, indent=1)
json.dump([{"slug": slug[c["hero_id"]], "kind": c["kind"], "date": c["changed_at"]} for c in changes],
          open(f"{out}/changes.json", "w"), ensure_ascii=False, indent=1)
print("patch", patch["code"], "| heroes", len(heroes), "| stats", len(stats), "| counter rows", len(counters), "| changes", len(changes))
