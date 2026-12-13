"""Convert ESPN-shaped data into Discord messages. No network or bot required."""

from urllib.parse import urlsplit


def _rows(items):
    """Iterate object rows only; incomplete upstream records should not hide valid ones."""
    return (row for row in items if isinstance(row, dict)) if isinstance(items, list) else ()


def _link(title, url):
    if isinstance(url, str) and url.startswith("https://") and urlsplit(url).netloc:
        return f"[{title}]({url})"
    return title


def _matches(data, fixtures):
    for event in _rows(data.get("events")):
        competition = next(iter(_rows(event.get("competitions"))), {})
        teams = list(_rows(competition.get("competitors")))
        if len(teams) != 2:
            continue
        first, second = teams
        if first.get("homeAway") == "away" or second.get("homeAway") == "home":
            first, second = second, first
        home = (first.get("team") or {}).get("displayName")
        away = (second.get("team") or {}).get("displayName")
        if not home or not away:
            continue
        status = (event.get("status") or {}).get("type") or {}
        state = status.get("state")
        if fixtures:
            if state == "pre":
                yield f"{home} vs {away} · {event.get('date') or 'Time TBA'}"
        elif state in {"in", "post"}:
            score = f"{first.get('score', '?')}–{second.get('score', '?')}"
            yield f"{home} **{score}** {away} · {status.get('description') or state}"


def _standings(data):
    groups = list(_rows(data.get("standings")))
    if isinstance(data.get("standings"), dict):
        groups.append(data["standings"])
    for child in _rows(data.get("children")):
        table = child.get("standings")
        if isinstance(table, dict):
            groups.append({"name": child.get("name"), "entries": table.get("entries")})
    for group in groups:
        label = group.get("name")
        for entry in _rows(group.get("entries")):
            team = (entry.get("team") or {}).get("displayName")
            stats = {s.get("name"): s.get("value") for s in _rows(entry.get("stats"))}
            rank = stats.get("rank")
            points = stats.get("points")
            # Array order is not a contract. Never report e.g. wins as points.
            if team and rank is not None and points is not None:
                if label:
                    yield f"**{label}**"
                    label = None
                yield f"{rank}. {team} · {points} pts"


def _team(data, query):
    term = query.strip().casefold()
    if not term:
        yield "Usage: !ucl_team_stats <team name>"
        return
    for sport in _rows(data.get("sports")):
        for league in _rows(sport.get("leagues")):
            for row in _rows(league.get("teams")):
                team = row.get("team") or {}
                name = team.get("displayName") or ""
                if term in name.casefold():
                    link = next(iter(_rows(team.get("links"))), {})
                    yield _link(name, link.get("href")) + f" ({team.get('abbreviation') or 'N/A'})"
                    return


def _news(data):
    for article in _rows(data.get("articles")):
        title = article.get("headline")
        if title:
            url = ((article.get("links") or {}).get("web") or {}).get("href")
            yield _link(title, url)


# Route and heading are shared by the real Discord callbacks and the local preview.
COMMANDS = {
    "ucl_scores": ("scoreboard", "Live and final scores"),
    "ucl_fixtures": ("scoreboard", "Upcoming matches"),
    "ucl_standings": ("standings", "Standings"),
    "ucl_team_stats": ("teams", "Team directory"),
    "ucl_news": ("news", "Latest news"),
}


def render(command, data, team_name=""):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    _, heading = COMMANDS[command]
    if command == "ucl_team_stats":
        rows = list(_team(data, team_name))
        if not rows:
            return "No matching UCL team found."
    elif command == "ucl_news":
        rows = list(_news(data))[:5]
    elif command == "ucl_standings":
        rows = list(_standings(data))
    else:
        rows = list(_matches(data, fixtures=command == "ucl_fixtures"))
    if not rows:
        return f"No data available: {heading.lower()}."
    return "\n".join([f"**UCL · {heading}**", *rows])


def chunks(message, limit=1900):
    """Preserve complete lines if possible, leaving space below Discord's limit."""
    while len(message) > limit:
        boundary = message.rfind("\n", 0, limit + 1)
        if boundary <= 0:
            yield message[:limit]
            message = message[limit:]
        else:
            yield message[:boundary]
            message = message[boundary + 1:]
    if message:
        yield message
