"""Access to Reallusion's iClone Unreal Live Link plugin (OpenPlugin/ICLiveLink).

The Live Link plugin keeps its API object (main.LiveLinkApi, compiled) in the
module-level global ``live_link_api`` of its ``livelinkkit.py``. All iClone
plugins share one Python interpreter, so this module finds that object in
sys.modules and calls the same methods the Live Link panel uses.

Focus: the Transfer tab (sending characters, props, cameras and lights to
Unreal as assets), not live streaming.
"""
import sys

_KINDS = ("character", "prop", "camera", "light")

_STATUS_METHODS = (
    "is_connected",
    "get_target_engine_list",
    "get_engine_ip_port",
    "is_trial_version",
    "is_trial_content_mode",
    "is_3dx_pipeline_installed",
    "get_current_fps",
    "get_current_frame_range",
    "get_end_time_frame_index",
    "is_current_export_embed_textures",
    "is_current_export_delete_unused_morphs",
    "is_current_export_delete_hidden_mesh",
    "is_current_export_subdivision_mesh_enabled",
    "is_current_ignore_morph_targets",
    "get_current_export_max_image_size",
    "get_current_export_texture_format",
    "get_selection_object_list",
    "get_character_support_unreal_bone_structure_dictionary",
    "get_character_ue_bone_structure_dictionary",
) + tuple("get_%s_%s" % (kind, suffix) for kind in _KINDS for suffix in ("dictionary", "checked_dictionary", "type_dictionary"))

# Methods that open dialogs (which would block iClone's main thread while
# waiting for a click) or that run the transfer itself are not callable
# through livelink_call. The transfer has its own tool with a confirm flag.
_BLOCKED = {
    "export_asset",
    "show_ipport_dlg",
    "show_export_dlg",
    "show_ipport_invalid_message",
    "show_3dx_pipeline_trial_remaining_message",
    "show_exceed_remain_days_message",
    "open_export_project_file_dlg",
}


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


def _require_api():
    api, where = _find_api()
    if api is None:
        raise RuntimeError(where)
    return api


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


def _call(api, method, *args):
    function = getattr(api, method, None)
    if not callable(function):
        raise AttributeError("Live Link API has no method %s" % method)
    return function(*args)


def get_livelink_status(_args):
    api, where = _find_api()
    if api is None:
        return {"available": False, "reason": where}
    result = {"available": True, "module": where, "api_class": type(api).__name__, "values": {}, "errors": {}}
    for method in _STATUS_METHODS:
        try:
            result["values"][method] = _plain(_call(api, method))
        except Exception as error:
            result["errors"][method] = "%s: %s" % (type(error).__name__, error)
    result["methods"] = sorted(name for name in dir(api) if not name.startswith("_"))
    return result


def livelink_call(args):
    method = args["method"]
    if method.startswith("_") or method in _BLOCKED:
        raise ValueError("%s is not callable through livelink_call (opens a dialog or runs the transfer; use livelink_transfer)." % method)
    api = _require_api()
    value = _call(api, method, *args.get("args", []))
    return {"method": method, "result": _plain(value)}


def _resolve(api, kind, target):
    """Map a name or id to the Live Link id for a character/prop/camera/light."""
    table = _plain(_call(api, "get_%s_dictionary" % kind)) or {}
    target = str(target)
    for key, value in table.items():
        if key == target or value == target:
            return key
        if isinstance(value, dict) and target in [str(v) for v in value.values()]:
            return key
    raise ValueError("No %s named or numbered %r in Live Link. Known: %s" % (kind, target, table))


def livelink_set_transfer_items(args):
    api = _require_api()
    kind = args["kind"]
    if kind not in _KINDS:
        raise ValueError("kind must be one of %s" % ", ".join(_KINDS))
    checked = bool(args.get("checked", True))
    if args.get("exclusive"):
        current = _plain(_call(api, "get_%s_dictionary" % kind)) or {}
        for key in current:
            _call(api, "set_%s_export_state" % kind, str(key), False, False)
    changed = []
    for target in args.get("items", []):
        item_id = _resolve(api, kind, target)
        _call(api, "set_%s_export_state" % kind, str(item_id), checked, checked)
        changed.append({"item": target, "id": item_id, "checked": checked})
    return {"changed": changed, "checked_now": _plain(_call(api, "get_%s_checked_dictionary" % kind))}


_OPTION_SETTERS = {
    "embed_textures": ("set_current_export_embed_textures", bool),
    "delete_unused_morphs": ("set_current_export_delete_unused_morphs", bool),
    "delete_hidden_mesh": ("set_current_export_delete_hidden_mesh", bool),
    "subdivision_mesh": ("set_current_export_subdivision_mesh", bool),
    "ignore_morph_targets": ("set_current_ignore_morph_targets", bool),
    "max_image_size": ("set_current_export_max_image_size", int),
    "texture_format": ("set_current_export_texture_format", str),
    "place_assets_in_scene": ("set_place_assets_in_scene", str),
    "include_motion": ("enable_export_scene_mode_with_motion", bool),
    "motion_only": ("enable_export_motion_mode", bool),
    "current_frame_only": ("enable_export_motion_current_frame", bool),
    "motion_fps": ("set_export_motion_fps", int),
    "import_fbx_by_ue_editor": ("enable_import_fbx_by_ue_editor", bool),
    "composite_motion_to_sequence": ("enable_composite_motion_to_sequence", bool),
    "embed_timecode": ("enable_embed_timecode", bool),
}


def livelink_set_transfer_options(args):
    api = _require_api()
    applied = {}
    for key, (method, kind) in _OPTION_SETTERS.items():
        if key in args:
            value = args[key]
            if kind is str and isinstance(value, bool):
                value = "true" if value else "false"
            _call(api, method, kind(value))
            applied[key] = value
    if "motion_range" in args:
        start, end = args["motion_range"]
        _call(api, "set_export_motion_range", int(start), int(end))
        applied["motion_range"] = [int(start), int(end)]
    for character, generation in (args.get("ue_bone_structure") or {}).items():
        item_id = _resolve(api, "character", character)
        _call(api, "set_avatar_ue_bone_structure", str(item_id), str(generation))
        applied.setdefault("ue_bone_structure", {})[character] = generation
    return {"applied": applied, "status": get_livelink_status({})["values"]}


def livelink_set_target(args):
    api = _require_api()
    if "engine" in args:
        _call(api, "set_current_target_engine", str(args["engine"]))
        _call(api, "initialize_target_engine")
    if "ip" in args or "port" in args:
        current = _plain(_call(api, "get_engine_ip_port")) or {}
        ip = str(args.get("ip", current.get("ip", "127.0.0.1")))
        port = int(args.get("port", current.get("port", 11111)))
        _call(api, "set_engine_ip_port", ip, port)
    if args.get("connect"):
        _call(api, "connect")
    if args.get("disconnect"):
        _call(api, "disconnect")
    return {
        "engine_list": _plain(_call(api, "get_target_engine_list")),
        "ip_port": _plain(_call(api, "get_engine_ip_port")),
        "connected": bool(_call(api, "is_connected")),
    }


def livelink_transfer(args):
    if args.get("confirm") is not True:
        raise ValueError("livelink_transfer sends the checked items to the target engine. Pass confirm: true once the user has agreed.")
    api = _require_api()
    if not _call(api, "is_connected") and not args.get("allow_disconnected"):
        raise RuntimeError("Live Link is not connected to the target engine. Connect first (livelink_set_target with connect: true), or pass allow_disconnected: true to let the plugin decide.")
    checked = {}
    for kind in _KINDS:
        try:
            checked[kind] = _plain(_call(api, "get_%s_checked_dictionary" % kind))
        except Exception as error:
            checked[kind] = "unavailable: %s" % error
    # export_asset returns None in Live Link for iClone 8.77: the transfer runs
    # in the background (several characters in parallel) with its own
    # progress bar, so there is no completion result to wait for here.
    returned = _call(api, "export_asset")
    return {"status": "requested", "returned": _plain(returned), "connected": bool(_call(api, "is_connected")), "checked_items": checked,
            "note": "Transfer runs in the background in iClone; Unreal starts the import when it receives the files."}


def register(registry):
    registry["get_livelink_status"] = {
        "handler": get_livelink_status,
        "main_thread": True,
        "description": "Read-only: report whether iClone's Unreal Live Link plugin is loaded and connected, its target engine and IP/port, the Transfer export settings, and the characters, props, cameras and lights it knows (with their ids and which are checked for transfer).",
        "inputSchema": {"type": "object", "properties": {}},
    }
    registry["livelink_call"] = {
        "handler": livelink_call,
        "main_thread": True,
        "description": "Call a method of the Live Link plugin's API directly (see 'methods' in get_livelink_status). For probing and for settings without a dedicated tool. Methods that open dialogs, and export_asset, are blocked; use livelink_transfer to transfer.",
        "inputSchema": {"type": "object", "properties": {"method": {"type": "string"}, "args": {"type": "array", "description": "Positional arguments, in the method's order"}}, "required": ["method"]},
    }
    registry["livelink_set_transfer_items"] = {
        "handler": livelink_set_transfer_items,
        "main_thread": True,
        "description": "Check or uncheck characters, props, cameras or lights for the Live Link Transfer tab, by name or Live Link id. exclusive: true unchecks everything else of that kind first.",
        "inputSchema": {"type": "object", "properties": {"kind": {"type": "string", "enum": list(_KINDS)}, "items": {"type": "array", "items": {"type": "string"}}, "checked": {"type": "boolean"}, "exclusive": {"type": "boolean"}}, "required": ["kind", "items"]},
    }
    registry["livelink_set_transfer_options"] = {
        "handler": livelink_set_transfer_options,
        "main_thread": True,
        "description": "Set Live Link Transfer export options. Only the options given are changed. ue_bone_structure maps a character name or id to an Unreal bone generation.",
        "inputSchema": {"type": "object", "properties": {
            "embed_textures": {"type": "boolean"}, "delete_unused_morphs": {"type": "boolean"}, "delete_hidden_mesh": {"type": "boolean"},
            "subdivision_mesh": {"type": "boolean"}, "ignore_morph_targets": {"type": "boolean"}, "max_image_size": {"type": "integer"},
            "texture_format": {"type": "string"}, "place_assets_in_scene": {"type": ["boolean", "string"]},
            "include_motion": {"type": "boolean"}, "motion_only": {"type": "boolean"}, "current_frame_only": {"type": "boolean"},
            "motion_range": {"type": "array", "items": {"type": "integer"}, "minItems": 2, "maxItems": 2}, "motion_fps": {"type": "integer"},
            "import_fbx_by_ue_editor": {"type": "boolean"}, "composite_motion_to_sequence": {"type": "boolean"}, "embed_timecode": {"type": "boolean"},
            "ue_bone_structure": {"type": "object", "additionalProperties": {"type": "string"}}}},
    }
    registry["livelink_set_target"] = {
        "handler": livelink_set_target,
        "main_thread": True,
        "description": "Choose the Live Link target engine (e.g. Unreal), set its IP and port, and connect or disconnect. Returns the engine list, IP/port and connection state.",
        "inputSchema": {"type": "object", "properties": {"engine": {"type": "string"}, "ip": {"type": "string"}, "port": {"type": "integer"}, "connect": {"type": "boolean"}, "disconnect": {"type": "boolean"}}},
    }
    registry["livelink_transfer"] = {
        "handler": livelink_transfer,
        "main_thread": True,
        "description": "Run the Live Link Transfer for the checked items (same as the Transfer button). Writes assets into the connected Unreal project, so it needs confirm: true after the user agrees. Requires a connection unless allow_disconnected is true.",
        "inputSchema": {"type": "object", "properties": {"confirm": {"type": "boolean"}, "allow_disconnected": {"type": "boolean"}}, "required": ["confirm"]},
    }
