# coding=utf-8
from stge_scripts.stge.common.bridge import require_module

MachineryOperationC2S = require_module("common.export.events").MachineryOperationC2S


class RedstoneModeRequest(MachineryOperationC2S):
    name = "stge:redstone_mode"
    extra_attrs = ("mode",)

    def __init__(self, x, y, z, mode, player_id=""):
        MachineryOperationC2S.__init__(self, x, y, z, player_id)
        self.mode = mode
