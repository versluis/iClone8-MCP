"""Access to Reallusion's iClone Unreal Live Link plugin (OpenPlugin/ICLiveLink).

The Live Link plugin keeps its API object (main.LiveLinkApi, compiled) in the
module-level global ``live_link_api`` of its ``livelinkkit.py``. All iClone
plugins share one Python interpreter, so this module finds that object in
sys.modules and calls the same methods the Live Link panel uses.

Read-only for now: get_livelink_status only inspects state.
"""
import sys

_READ_METHODS = (
    "is_connected",
    "get_target_engine_list",
    "get_engine_ip_port",
    "get_current_fps",
    "get_current_frame_range",
    "is_trial_version",
    "is_trial_content_mode",
    "is_current_export_embed_textures",
    "is_current_export_delete_unused_morphs",
    "is_current_export_delete_hidden_mesh",
    "is_current_export_subdivision_mesh_enabled",
    "is_current_ignore_morph_targets",
    "get_current_export_max_image_size",
    "get_current_export_texture_format",
    "get_character_dictionary",
    "get_prop_dictionary",
    "get_camera_dictionary",
    "get_light_dictionary",
    "get_character_checked_dictionary",
    "get_prop_checked_dictionary",
    "get_camera_checked_dictionary",
    "get_light_checked_dictionary",
    "get_character_ue_bone_structure_dictionary",
)


def _find_api():
    """Return (api, module_name) or (None, reason)."""
    candidates = []
    for name, module in list(sys.modules.items()):
        if module is None:
            continue
        api = getattr(module, "live_link_api", None)
        if api is not None:
            return api, name
        if hasattr(module, "LiveLinkQmlInterface") or name.lower().endswith("livelinkkit"):
            candidates.append(name)
    if candidates:
        return None, "Live Link module loaded (%s) but its API is not initialised yet; open Plugins > Unreal Live Link once." % ", ".join(candidates)
    return None, "Live Link plugin not loaded in this iClone session."


def _plain(value):
    """Convert Qt/RL values to JSON-friendly data."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {str(_plain(k)): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_plain(v) for v in value]
    for converter in ("toVariant", "toPython"):
        convert = getattr(value, converter, None)
        if callable(convert):
            try:
                return _plain(convert())
            except Exception:
                pass
    return repr(value)


def get_livelink_status(_args):
    api, where = _find_api()
    if api is None:
        return {"available": False, "reason": where}
    result = {"available": True, "module": where, "api_class": type(api).__name__, "values": {}, "errors": {}}
    for method in _READ_METHODS:
        function = getattr(api, method, None)
        if not callable(function):
            result["errors"][method] = "missing"
            continue
        try:
            result["values"][method] = _plain(function())
        except Exception as error:
            result["errors"][method] = str(error)
    result["methods"] = sorted(name for name in dir(api) if not name.startswith("_"))
    return result


def register(registry):
    registry["get_livelink_status"] = {
        "handler": get_livelink_status,
        "main_thread": True,
        "description": "Read-only: report whether iClone's Unreal Live Link plugin is loaded, whether it is connected, its target engine, IP/port, export settings, and the characters, props, cameras and lights it can link or export.",
        "inputSchema": {"type": "object", "properties": {}},
    }
