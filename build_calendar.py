#!/usr/bin/env python3
"""Build an iCalendar feed of every match played at Allwyn Arena (Agia Sophia,
Nea Filadelfeia). Source: FotMob's public per-team .ics feeds, filtered by venue.

Usage: python3 build_calendar.py [output.ics]
"""
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

# FotMob team ids whose fixtures might be played at the stadium.
TEAMS = {
    8563: "AEK Athens",
    6383: "Greece",
    5905: "Greece (W)",
}
# Club whose home games with no venue listed yet are treated as "probably here".
HOME_CLUB = "AEK Athens"

VENUE_RE = re.compile(r"allwyn arena|opap arena|agia sophia|aek arena|hagia sophia", re.I)
FEED = "https://pub.fotmob.com/prod/pub/api/v2/calendar/team/{}.ics"
OUT = sys.argv[1] if len(sys.argv) > 1 else "allwyn-arena.ics"

# Reminders before kick-off: (minutes before, text)
ALARMS = [
    (24 * 60, "Match at Allwyn Arena tomorrow - plan your parking"),
    (6 * 60, "Match at Allwyn Arena in 6 hours - plan your parking"),
    (4 * 60, "Match at Allwyn Arena in 4 hours - streets will fill up soon"),
]


def fetch(team_id):
    req = urllib.request.Request(FEED.format(team_id), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text)


def fold(line):
    out, b = [], line.encode("utf-8")
    while len(b) > 75:
        cut = 75
        while (b[cut] & 0xC0) == 0x80:  # don't split a UTF-8 sequence
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b" " + b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n".join(out)


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def parse_events(ics):
    events = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", unfold(ics), re.S):
        block = re.sub(r"BEGIN:VALARM.*?END:VALARM", "", block, flags=re.S)
        props = {}
        for line in block.strip().splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                props[key.split(";")[0].strip()] = val.strip()
        events.append(props)
    return events


def raw(v):
    return v.replace("\\,", ",").replace("\\;", ";").replace("\\n", "\n").replace("\\\\", "\\")


def main():
    picked, failures = {}, 0
    for tid, name in TEAMS.items():
        try:
            events = parse_events(fetch(tid))
        except Exception as e:  # keep going if one feed fails
            print(f"WARN: feed {tid} ({name}) failed: {e}", file=sys.stderr)
            failures += 1
            continue
        for ev in events:
            loc = raw(ev.get("LOCATION", ""))
            summary = re.sub(r"\s+", " ", raw(ev.get("SUMMARY", "")).replace("⚽️", "")).strip()
            tbc = False
            if not VENUE_RE.search(loc):
                if name == HOME_CLUB and not loc and summary.startswith(HOME_CLUB + " -"):
                    tbc = True
                else:
                    continue
            match_id = ev.get("UID", "").split("-")[0]
            if not match_id or match_id in picked:
                continue
            picked[match_id] = (ev, summary, tbc)
    if failures == len(TEAMS):
        sys.exit("All feeds failed; leaving existing calendar untouched.")
    if failures and not picked:
        sys.exit("Nothing fetched; leaving existing calendar untouched.")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//allwyn-arena-calendar//EN",
        "METHOD:PUBLISH",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Allwyn Arena matches",
        "X-WR-CALDESC:" + esc("Every match at Allwyn Arena (Agia Sophia), Nea Filadelfeia. "
                              "Auto-updated from FotMob."),
        "X-WR-TIMEZONE:Europe/Athens",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]
    for match_id, (ev, summary, tbc) in sorted(picked.items(), key=lambda kv: kv[1][0].get("DTSTART", "")):
        desc_raw = raw(ev.get("DESCRIPTION", ""))
        competition = desc_raw.split("\n")[-1] if "\n" in desc_raw else ""
        title = f"⚽ {summary}" + (" (venue TBC)" if tbc else "")
        # FotMob appends "(home-away)" to the title once a match has a score.
        m = re.fullmatch(r"(.+?) - (.+?) \((\d+)-(\d+)\)", summary)
        score = ""
        if m:
            kickoff = datetime.strptime(ev["DTSTART"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            # Allow for extra time and penalties before calling a score final.
            over = datetime.now(timezone.utc) > kickoff + timedelta(hours=3)
            label = "Final score" if over else "Score (match in progress)"
            score = f"{label}: {m[1]} {m[3]} - {m[4]} {m[2]}"
            h, a = int(m[3]), int(m[4])
            ahead = m[1] if h > a else m[2] if a > h else None
            if over:
                score += f"\nWinner: {ahead}" if ahead else "\nResult: Draw"
            else:
                score += f"\nLeading: {ahead}" if ahead else "\nCurrently level"
        desc = "\n".join(x for x in [
            score,
            competition,
            "Venue not confirmed yet - AEK home game, very likely at Allwyn Arena." if tbc else "",
            f"https://www.fotmob.com/match/{match_id}",
        ] if x)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{match_id}@allwyn-arena-calendar",
            f"DTSTAMP:{ev['DTSTART']}",  # stable, so the file only changes when fixtures do
            f"DTSTART:{ev['DTSTART']}",
            f"DTEND:{ev.get('DTEND', ev['DTSTART'])}",
            "SUMMARY:" + esc(title),
            "LOCATION:" + esc("Allwyn Arena, Fokon 11, Nea Filadelfeia, Athens"),
            "DESCRIPTION:" + esc(desc),
            f"URL:https://www.fotmob.com/match/{match_id}",
            "TRANSP:TRANSPARENT",
            "STATUS:" + ("TENTATIVE" if tbc else "CONFIRMED"),
        ]
        for minutes, text in ALARMS:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc(f"{text}: {summary}"),
                      f"TRIGGER:-PT{minutes}M", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")

    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")
    print(f"Wrote {len(picked)} matches to {OUT}")


if __name__ == "__main__":
    main()
