# coding=utf-8
"""Server-only chat reminders that work without any SkyblueTech exports."""
import mod.server.extraServerApi as server_api
from stge_scripts.tooldelta.events.server.world import (
    ClientLoadAddonsFinishServerEvent, LoadServerAddonScriptsAfter,
)
from stge_scripts.tooldelta.general import ServerUninitCallback
from stge_scripts.stge.common.bridge import import_module

_INTERVAL_SECONDS = 30.0
_WARNING = (
    "§7[§6!§7] §c《§6彩虹能量§c》缺少前置模组《§6蔚蓝科技§c》。"
    "\n§7[§6!§7] §c已停止工作。§7请启用前置模组后重新进入世界。"
)


class DependencyWarning(object):
    def __init__(self, api, load_module):
        self._api = api
        self._load_module = load_module
        self._resolved = False
        self._timer = None

    def _game(self):
        return self._api.GetEngineCompFactory().CreateGame(self._api.GetLevelId())

    def _notify(self, players):
        msg = self._api.GetEngineCompFactory().CreateMsg(self._api.GetLevelId())
        for player_id in players:
            msg.NotifyOneMessage(player_id, _WARNING)

    def _warn_all(self):
        if not self._resolved:
            self._notify(self._api.GetPlayerList() or ())

    def check(self, player_id=None):
        if self._resolved:
            return
        if self._timer is None:
            # A present host may still be preparing its Loaded event.
            if self._load_module("skybluetech_scripts") is not None:
                self._resolved = True
                return
            self._timer = self._game().AddRepeatedTimer(_INTERVAL_SECONDS, self._warn_all)
        if player_id is not None:
            self._notify((player_id,))

    def stop(self):
        self._resolved = True
        if self._timer is not None:
            self._game().CancelTimer(self._timer)
            self._timer = None


_warning = DependencyWarning(server_api, import_module)


@LoadServerAddonScriptsAfter.Listen()
def on_scripts_loaded(_):
    _warning.check()


@ClientLoadAddonsFinishServerEvent.Listen()
def on_client_ready(event):
    # Also starts the timer if the server event preceded listener registration.
    _warning.check(event.playerId)


@ServerUninitCallback()
def stop():
    _warning.stop()
