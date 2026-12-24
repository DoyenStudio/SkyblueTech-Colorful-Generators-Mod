# coding=utf-8
from stge_scripts.tooldelta.events.basic import CustomS2CEvent


class GeneratorParticles(CustomS2CEvent):
    name = "stge:generator_particles"

    def __init__(self, dimension, kind, points):
        self.dimension = dimension
        self.kind = kind
        self.points = points

    def marshal(self):
        return {"dimension": self.dimension, "kind": self.kind, "points": self.points}

    @classmethod
    def unmarshal(cls, data):
        return cls(data["dimension"], data["kind"], data["points"])
