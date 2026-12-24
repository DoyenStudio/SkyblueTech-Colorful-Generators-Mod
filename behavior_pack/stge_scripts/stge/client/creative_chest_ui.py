# coding=utf-8
"""Native two-slot creative chest, including client inventory preflight guards."""
import mod.client.extraClientApi as clientApi

from stge_scripts.stge.common.bridge import require_module

_runtime = require_module("tooldelta.cli")
_ui = require_module("tooldelta.ui")
_events = require_module("tooldelta.events.client")
_nbt = require_module("tooldelta.utils.nbt")
_machinery_ui = require_module("client.export.machinery")
CF, LEVEL_ID = _runtime.CF, _runtime.LEVEL_ID
Binder = _ui.Binder
MachinePanelUIProxy = _machinery_ui.MachinePanelUIProxy

_events.ClientBlockUseEvent.AddExtraBlocks(set(("stge:creative_chest",)))


class _TryAddCreativeChestItem(_events.PlayerTryPutCustomContainerItemClientEvent):
    # ToolDelta lite does not wrap the native merge event. Its payload is the
    # same as Put, but it must be guarded separately for occupied target slots.
    name = "PlayerTryAddCustomContainerItemClientEvent"


@_ui.RegistToolDeltaScreen("STGECreativeChestUI.main", is_proxy=True)
class CreativeChestUI(MachinePanelUIProxy):
    def _can_edit_template(self):
        return CF.CreateGame(LEVEL_ID).GetPlayerGameType(clientApi.GetLocalPlayerId()) == 1

    def _is_our_event(self, event):
        return (
            event.collectionType == "netease_container"
            and (event.x, event.y, event.z) == tuple(self.pos[1:])
        )

    def _guard_put(self, event):
        if self._is_our_event(event) and (
            event.collectionIndex != 0 or not self._can_edit_template()
        ):
            event.cancel()

    @MachinePanelUIProxy.Listen(_events.PlayerTryPutCustomContainerItemClientEvent)
    def on_put_item(self, event):
        self._guard_put(event)

    @MachinePanelUIProxy.Listen(_TryAddCreativeChestItem)
    def on_add_item(self, event):
        self._guard_put(event)

    @MachinePanelUIProxy.Listen(_events.PlayerTryRemoveCustomContainerItemClientEvent)
    def on_take_item(self, event):
        if self._is_our_event(event) and event.collectionIndex == 0 and not self._can_edit_template():
            event.cancel()

    @Binder.binding(Binder.BF_BindBool, "#STGECreativeChestUI.template_locked")
    def template_locked(self):
        return not self._can_edit_template()

    @Binder.binding(Binder.BF_BindBool, "#STGECreativeChestUI.output_empty")
    def output_empty(self):
        data = CF.CreateBlockInfo(LEVEL_ID).GetBlockEntityData(tuple(self.pos[1:]))
        return data is None or not _nbt.GetValueWithDefault(
            data.get("exData", {}), "stge:creative_has_template", False,
        )
