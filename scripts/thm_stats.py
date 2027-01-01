"""TryHackMe stats for the profile.

The Profile Sync browser extension (github.com/DAGMON-Z/profile-sync) writes
them to profile-sync/tryhackme-<user>.json whenever they change. This turns
that file into the field names the drawing code uses. data/thm.json keeps
only the settings (user, path, privilege).
"""
import calendar
import json
import re
import subprocess
import time
from pathlib import Path


def percent(text):
    """9 from "Top 9%", None from anything else"""
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text) if isinstance(text, str) else None
    n = float(m.group(1)) if m else None
    return int(n) if n is not None and n.is_integer() else n


def top_of(stats, last=None):
    """The rank is always a percentage here, never a place (260754).

    Profile Sync sends "Top 9%" from 1.0.4. An older copy still sends the
    place, which TryHackMe only gives inside the top 10%: then it's the last
    known percentage in there, or else 10.
    """
    n = percent(stats.get("rank"))
    if n is None:
        n = percent(stats.get("top"))
    if n is None and stats.get("rank") is not None:
        n = last if last is not None and last <= 10 else 10
    return n


def last_known(path):
    """The newest percentage in the file's earlier versions"""
    def git(*args):
        r = subprocess.run(["git", *args], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""
    for sha in git("log", "-n", "200", "--format=%H", "--", str(path)).split():
        try:
            s = json.loads(git("show", f"{sha}:{path}")).get("stats") or {}
        except ValueError:
            continue
        for key in ("rank", "top"):
            n = percent(s.get(key))
            if n is not None and n <= 10:
                return n
    return None


def load(user):
    path = Path(f"profile-sync/tryhackme-{user.lower()}.json")
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except ValueError:
        return {}
    s = data.get("stats") or {}
    top = top_of(s)
    if s.get("rank") is not None and percent(s.get("rank")) is None and percent(s.get("top")) is None:
        top = top_of(s, last_known(path))
    synced = None
    if data.get("syncedAt"):
        try:
            synced = calendar.timegm(time.strptime(data["syncedAt"][:19], "%Y-%m-%dT%H:%M:%S"))
        except ValueError:
            pass
    stats = {
        "username": data.get("title") or user,
        "level": s.get("level"),
        "rank": f"Top {top}%" if top is not None else None,
        "topPercentage": top,
        "completedRoomsNumber": s.get("rooms"),
        "badgesNumber": s.get("badges"),
        "totalPoints": s.get("points"),
        "leagueTier": s.get("league"),
        "streak": s.get("streak"),
        "synced": synced,
    }
    return {k: v for k, v in stats.items() if v is not None}
