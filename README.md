# futboT

Check a Champions League score or find the next fixture without leaving Discord.
Five text commands turn ESPN data into short replies. You can try the same
formatters locally without a Discord account, credentials or network access.

## Try all five commands offline

Use Python 3.13 from the repository root:

```sh
python3 futbot.py --demo
```

Here are three replies from the [fictional matchday](examples/demo.json), rendered
as they would read in chat. These are not live results.

> **!ucl_scores**<br>
> Northbridge FC **2–1** Marsh Rovers · Final
>
> **!ucl_fixtures**<br>
> Orchard City vs Northbridge FC · 2027-03-17T20:00Z
>
> **!ucl_standings**<br>
> **League phase**<br>
> 1. Northbridge FC · 13 pts<br>
> 2. Marsh Rovers · 10 pts

| Command | What you get |
| --- | --- |
| `!ucl_scores` | In-progress and final matches, home team first |
| `!ucl_fixtures` | Scheduled matches with the feed's kickoff timestamps |
| `!ucl_standings` | Rankings and points when the feed identifies both by name |
| `!ucl_team_stats Northbridge` | First case-insensitive name match, abbreviation and link if supplied. This is a team lookup, not a player statistics feed. |
| `!ucl_news` | Up to five headlines with links where available |

## Run in a private test server

1. Clone `https://github.com/JuusBocks/futboT.git` and enter `futboT`.
2. Create a fresh virtual environment and install the runtime dependencies:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

   On Windows PowerShell, use `py -3.13 -m venv .venv` then
   `.\.venv\Scripts\Activate.ps1` before the install command.

3. In your Discord bot settings, enable **Message Content Intent** for the
   prefix commands. Give the bot permission to view and send messages in the
   intended channel.
4. Supply the bot token as `TOKEN` through the process environment or your
   service's secret manager. No file named `.env` is loaded automatically.
   Never commit or print a token.
5. Run `python futbot.py`. Try `!ucl_news` in that channel.

## Verify a change

```sh
python -m unittest discover -s tests -v
```

The formatter tests run on the standard library. With the dependencies installed,
the adapter tests also register the real commands but replace HTTP and message
delivery with local test doubles. No bot token is needed.

[scoreboard.py](scoreboard.py) isolates the feed mapping and message splitting
from [futbot.py](futbot.py), which handles Discord and asynchronous HTTPS.
Requests time out after ten seconds. Missing fields and changed feed schemas can
limit coverage. An offline pass verifies the examples, **not** live feed availability
or Discord permissions.
