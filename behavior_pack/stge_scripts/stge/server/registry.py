# coding=utf-8
from stge_scripts.tooldelta.general import ServerUninitCallback

LOADED = {}


def add(machine):
    LOADED[(machine.dim,) + machine.xyz] = machine


def remove(machine):
    position = (machine.dim,) + machine.xyz
    if LOADED.get(position) is machine:
        del LOADED[position]


@ServerUninitCallback()
def clear():
    LOADED.clear()
