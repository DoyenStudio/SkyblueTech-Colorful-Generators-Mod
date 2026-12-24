# coding=utf-8
from stge_scripts.tooldelta.events.basic import ServerEvent, ClientEvent


class SkyblueTechServerLoaded(ServerEvent):
    name = "SkyblueTechServerLoaded"

    @classmethod
    def GetNamespace(cls):
        return "SkyblueTech"

    @classmethod
    def GetSystemName(cls):
        return "SkyblueTech.TDServer"

    def marshal(self):
        return {}

    @classmethod
    def unmarshal(cls, data):
        return cls()


class SkyblueTechClientLoaded(ClientEvent):
    name = "SkyblueTechClientLoaded"

    @classmethod
    def GetNamespace(cls):
        return "SkyblueTech"

    @classmethod
    def GetSystemName(cls):
        return "SkyblueTech.TDClient"

    def marshal(self):
        return {}

    @classmethod
    def unmarshal(cls, data):
        return cls()
