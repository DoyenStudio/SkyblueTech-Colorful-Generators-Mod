# coding=utf-8
from stge_scripts.tooldelta.mod_main import ToolDeltaMod, RegisterMod
from stge_scripts import entry


@RegisterMod()
class SkyblueTechGeneratorExpansion(ToolDeltaMod):
    name = "SkyblueTechGeneratorExpansion"
    version = (1, 0, 0)

    def OnServerInited(self):
        entry.init_server()

    def OnClientInited(self):
        entry.init_client()
