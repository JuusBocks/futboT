"""Discord entry point. Importing this module never starts a bot."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from scoreboard import COMMANDS, chunks, render

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions"


def preview():
    """Demonstrate the production formatter without third-party dependencies."""
    path = Path(__file__).with_name("examples") / "demo.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    print("Offline preview · fictional clubs and results")
    for command, (endpoint, _) in COMMANDS.items():
        team = "Northbridge" if command == "ucl_team_stats" else ""
        print(f"\n!{command} {team}".rstrip())
        print(render(command, data[endpoint], team))


def create_bot():
    import aiohttp
    import discord
    from discord.ext import commands

    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(
        command_prefix="!", help_command=None, intents=intents,
        allowed_mentions=discord.AllowedMentions.none(),
    )

    async def respond(ctx, team_name=""):
        command = ctx.command.name
        endpoint, heading = COMMANDS[command]
        if command == "ucl_team_stats" and not team_name.strip():
            await ctx.send(render(command, {}, ""))
            return
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as client:
                async with client.get(f"{BASE_URL}/{endpoint}") as response:
                    response.raise_for_status()
                    data = await response.json()
            message = render(command, data, team_name)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, TypeError, AttributeError):
            message = f"{heading} unavailable right now. Please try again later."
        for part in chunks(message):
            await ctx.send(part)

    @bot.command()
    async def ucl_scores(ctx):
        await respond(ctx)

    @bot.command()
    async def ucl_fixtures(ctx):
        await respond(ctx)

    @bot.command()
    async def ucl_standings(ctx):
        await respond(ctx)

    @bot.command()
    async def ucl_team_stats(ctx, *, team_name=""):
        await respond(ctx, team_name)

    @bot.command()
    async def ucl_news(ctx):
        await respond(ctx)

    return bot


def main():
    parser = argparse.ArgumentParser(description="Champions League Discord bot")
    parser.add_argument("--demo", action="store_true", help="preview fictional data offline")
    args = parser.parse_args()
    if args.demo:
        preview()
        return
    token = os.getenv("TOKEN", "").strip()
    if not token:
        parser.error("Set TOKEN for Discord or pass --demo for an offline preview.")
    create_bot().run(token)


if __name__ == "__main__":
    main()
