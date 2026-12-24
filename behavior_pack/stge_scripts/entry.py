# coding=utf-8
from stge_scripts.stge.common.bridge import import_module
from stge_scripts.stge.common.loaded_events import SkyblueTechServerLoaded, SkyblueTechClientLoaded

_server_started = False
_client_started = False
_server_listening = False
_client_listening = False


def _start_server(_):
    global _server_started
    if _server_started:
        return
    from stge_scripts.stge.common import dependency_warning
    from stge_scripts.stge import server
    server.initialize()
    _server_started = True
    dependency_warning.stop()


def _start_client(_):
    global _client_started
    if _client_started:
        return
    from stge_scripts.stge import client
    client.initialize()
    _client_started = True


def init_server():
    global _server_listening
    if not _server_listening:
        from stge_scripts.stge.common import dependency_warning  # register server listeners
        SkyblueTechServerLoaded.Listen()(_start_server)
        _server_listening = True
    events = import_module("common.export.events")
    if events is None:
        print("[STGE] SkyblueTech is not loaded; waiting for its server loaded event")
    elif not hasattr(events, "IsServerLoaded"):
        raise RuntimeError("Generator Expansion requires current SkyblueTech addon exports")
    elif events.IsServerLoaded():
        _start_server(None)


def init_client():
    global _client_listening
    if not _client_listening:
        from stge_scripts.stge.client import mei  # listen before either ready event
        SkyblueTechClientLoaded.Listen()(_start_client)
        _client_listening = True
    events = import_module("common.export.events")
    if events is None:
        print("[STGE] SkyblueTech is not loaded; waiting for its client loaded event")
    elif not hasattr(events, "IsClientLoaded"):
        raise RuntimeError("Generator Expansion requires current SkyblueTech addon exports")
    elif events.IsClientLoaded():
        _start_client(None)
