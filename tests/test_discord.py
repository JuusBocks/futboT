"""Exercise real command registration with a fake transport. Never connect to Discord."""

import asyncio
import importlib.util
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from futbot import create_bot
from scoreboard import COMMANDS


@unittest.skipUnless(importlib.util.find_spec("discord"), "Install requirements.txt for adapter tests")
class TestCommands(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = create_bot()
        self.session = MagicMock()
        self.client = self.session.return_value.__aenter__.return_value
        self.client.get = MagicMock()
        self.response = self.client.get.return_value.__aenter__.return_value
        self.response.json = AsyncMock(return_value={})
        self.response.raise_for_status = MagicMock()
        patcher = patch("aiohttp.ClientSession", self.session)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addAsyncCleanup(self.bot.close)

    async def call(self, command, **kwargs):
        callback = self.bot.get_command(command)
        ctx = SimpleNamespace(command=callback, send=AsyncMock())
        await callback.callback(ctx, **kwargs)
        return ctx.send.await_args.args[0]

    async def test_all_commands_register_and_route(self):
        self.assertEqual({c.name for c in self.bot.commands}, set(COMMANDS))
        for command, (route, _) in COMMANDS.items():
            args = {"team_name": "test"} if command == "ucl_team_stats" else {}
            self.assertTrue((await self.call(command, **args)).startswith("No "))
            self.assertTrue(self.client.get.call_args.args[0].endswith("/" + route))

    async def test_missing_query_does_not_fetch(self):
        self.assertIn("Usage", await self.call("ucl_team_stats"))
        self.client.get.assert_not_called()

    async def test_timeout_is_handled(self):
        self.client.get.side_effect = asyncio.TimeoutError
        self.assertIn("try again", await self.call("ucl_scores"))

    async def test_news_response(self):
        self.response.json.return_value = {"articles": [{"headline": "Fictional match"}]}
        self.assertIn("Fictional match", await self.call("ucl_news"))
        self.response.raise_for_status.assert_called_once()
