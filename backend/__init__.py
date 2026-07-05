from .nodes.skopon_get_package_item import SkoponGetPackageItemNode
from .nodes.skopon_json_get import SkoponJsonGetNode
from .nodes.skopon_stage_input import SkoponStageInputNode
from .nodes.skopon_unpack import SkoponUnpackNode


NODE_CLASS_MAPPINGS = {
    "SkoponStart": SkoponStageInputNode,
    "SkoponUnpack": SkoponUnpackNode,
    "SkoponJsonGet": SkoponJsonGetNode,
    "SkoponGetPackageItem": SkoponGetPackageItemNode,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SkoponStart": "Skopon Start",
    "SkoponUnpack": "Skopon Unpack",
    "SkoponJsonGet": "Skopon JSON Get",
    "SkoponGetPackageItem": "Skopon Get Package Item",
}

__all__ = [
    "SkoponStageInputNode",
    "SkoponUnpackNode",
    "SkoponJsonGetNode",
    "SkoponGetPackageItemNode",
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
]
