# coding=utf-8
"""The single boundary between this add-on and the loaded SkyblueTech pack."""
from stge_scripts.tooldelta.internal import InServerEnv


def module_name(name):
    if name == "skybluetech_scripts" or name.startswith("skybluetech_scripts."):
        return name
    if name.startswith("tooldelta."):
        return "skybluetech_scripts." + name
    return "skybluetech_scripts.skybluetech." + name


def import_module(name):
    if InServerEnv():
        import mod.server.extraServerApi as api
    else:
        import mod.client.extraClientApi as api
    return api.ImportModule(module_name(name))


def require_module(name):
    module = import_module(name)
    if module is None:
        raise RuntimeError("Generator Expansion requires current SkyblueTech: " + module_name(name))
    return module
