# Changelog — Jay's iClone MCP

Fork of [gorbabor/mc-iclone8-mcp](https://github.com/gorbabor/mc-iclone8-mcp).
Tested against iClone 8.77.5927 (Python API 0.8.4) on Windows.

## 0.3.0 — 2026-12-11

### Added
- Live Link Transfer tools (`tools/livelink.py`), driving Reallusion's iClone
  Unreal Live Link plugin through its own API object (`livelinkkit.live_link_api`):
  `get_livelink_status`, `livelink_set_transfer_items`,
  `livelink_set_transfer_options`, `livelink_set_target`, `livelink_transfer`
  (needs `confirm: true`) and a restricted `livelink_call`.
- Tool modules are discovered automatically from `tools/`, so a new tool file
  only needs Stop -> Start in the plugin window.

### Verified
- First character transfer to Unreal 5.8 started from MCP (HD Ariana, iClone
  8.77). The transfer does not need an active Live Link connection.

## 0.2.0 — 2026-12-11

First release of the fork.

### Added
- `bridge/iclone-bridge.mjs`: dependency-free stdio bridge for Claude desktop
  and other stdio-only clients. Stays up when iClone is closed (local
  handshake, tool list from `bridge/tools-snapshot.json`, clear error on calls)
  and sends `tools/list_changed` once the plugin is listening.
- `bridge/make_snapshot.py`: regenerates the tool snapshot outside iClone.
- Server autostart when iClone loads the plugin (`"autostart"` in
  `mcp_config.json`).
- `CHANGELOG.md`.

### Changed
- Renamed to **Jay's iClone MCP** (menu, window, server name
  `jays-iclone-mcp`). Tool names, port 8766 and the `/mcp` URL are unchanged.
- Plugin UI in English. Closing the window no longer stops the server, and
  reopening it shows the current status.
- `list_objects` reports types by name (`prop`, `camera`, `directionallight`)
  instead of numeric codes.
- The Start button also reloads `tools/common.py`, so helper edits only need
  Stop → Start.

### Fixed
- Notifications (e.g. `notifications/initialized`) now get `202 Accepted` with
  no body instead of a JSON-RPC error; errors keep the request id.
- `GET /mcp` returns `405` so clients skip the optional SSE stream.
- Rotation in `set_transform`, `set_camera_transform` and path keys failed with
  a `RQuaternion_FromRotationMatrix` type error (shared `euler_to_quaternion`).
- `list_objects` (default type) and `get_project_info.object_count` returned
  nothing: `EObjectType_Object` is not a catch-all filter in iClone 8.77.

## Upstream baseline

`cf68a0f` — gorbabor/mc-iclone8-mcp, "Harden MCP serialization and shared
validation" (90 tools).
