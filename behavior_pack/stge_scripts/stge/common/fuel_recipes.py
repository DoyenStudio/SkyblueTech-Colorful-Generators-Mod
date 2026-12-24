# coding=utf-8
"""MiniJEI views of the same fuel calculations used by the running machines."""
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.catalog import GENERATOR_KEYS, SPECS
from stge_scripts.stge.common.fuels import fuel_examples

_api = require_module("common.export.recipes")
Item = require_module("tooldelta.define").Item
FUEL_COLLECTIONS = {}
FUEL_RECIPE_CLASSES = {}


class STGEFuelRecipe(_api.GeneratorRecipe):
    def __init__(self, key, example):
        self.key = key
        self.example = example
        self.recipe_icon_id = SPECS[key].id
        self.total_rf = example["total_rf"]
        self.recipe_id = example["recipe_id"]
        inputs = {}
        item_inputs = {}
        for slot, item in example["inputs"].items():
            item_inputs[slot] = _api.Input(item.id, count=item.count, aux=item.newAuxValue)
        if item_inputs:
            inputs[_api.CategoryType.ITEM] = item_inputs
        if example["fluid_amount"]:
            inputs[_api.CategoryType.FLUID] = {
                0: _api.Input("minecraft:lava", example["fluid_amount"]),
            }
        outputs = {}
        if example["outputs"]:
            outputs[_api.CategoryType.ITEM] = {
                2: _api.Output(example["outputs"][0].id, example["outputs"][0].count,
                               aux=example["outputs"][0].newAuxValue),
            }
        ticks = example["total_ticks"]
        _api.GeneratorRecipe.__init__(
            self, inputs, self.total_rf / float(ticks) if ticks else self.total_rf,
            ticks, outputs=outputs,
        )

    @property
    def collection_key(self):
        return self.key, self.recipe_id, self.total_rf, self.tick_duration

    def __hash__(self):
        return hash(self.collection_key)

    def Marshal(self):
        return {
            "key": self.key,
            "example": {
                "inputs": {str(slot): item.marshal() for slot, item in self.example["inputs"].items()},
                "fluid_amount": self.example["fluid_amount"],
                "total_rf": self.total_rf,
                "total_ticks": self.tick_duration,
                "outputs": [item.marshal() for item in self.example["outputs"]],
                "recipe_id": self.recipe_id,
            },
        }

    @classmethod
    def Unmarshal(cls, data):
        source = data["example"]
        return cls(data["key"], {
            "inputs": {int(slot): Item.from_dict(item) for slot, item in source["inputs"].items()},
            "fluid_amount": source["fluid_amount"],
            "total_rf": source["total_rf"],
            "total_ticks": source["total_ticks"],
            "outputs": [Item.from_dict(item) for item in source["outputs"]],
            "recipe_id": source["recipe_id"],
        })


def initialize():
    if FUEL_COLLECTIONS:
        return
    for key in GENERATOR_KEYS:
        recipe_cls = type("STGEFuel_" + key, (STGEFuelRecipe,), {
            "__module__": __name__, "recipe_icon_id": SPECS[key].id,
        })
        FUEL_RECIPE_CLASSES[key] = recipe_cls
        FUEL_COLLECTIONS[key] = _api.RecipesCollection(
            SPECS[key].id,
            *[recipe_cls(key, example) for example in fuel_examples(key)]
        )


initialize()
