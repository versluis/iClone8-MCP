import json
import importlib
import os
import threading

rl_plugin_info = {"ap": "iClone", "ap_version": "8.0"}

try:
    import RLPy
    from PySide2 import QtCore, QtWidgets
    QtCore.QStringListModel
    from shiboken2 import wrapInstance
    _ICLONE_AVAILABLE = True
except ImportError:
    RLPy = None
    QtCore = QtWidgets = wrapInstance = None
    _ICLONE_AVAILABLE = False

_server = None
_dialog = None
_callbacks = []
_lock = threading.RLock()


def _config():
    try:
        with open(os.path.join(os.path.dirname(__file__), "mcp_config.json"), "r") as stream:
            return json.load(stream)
    except Exception:
        return {"server": {"host": "127.0.0.1", "port": 8766}, "plugin": {"autostart": True}}


def _tool_registry():
    # Reload tool modules when the server starts. iClone keeps Python modules in
    # memory after a stop/start cycle, while a developer may have updated them
    # on disk. Modules are discovered from the tools folder, so a new tools/*.py
    # with a register() function only needs Stop -> Start, not an iClone restart.
    import pkgutil
    import tools
    importlib.reload(tools)
    names = sorted(info.name for info in pkgutil.iter_modules(tools.__path__))
    # Shared helpers first, so modules that import from them pick up changes.
    names.sort(key=lambda name: (name not in ("common", "objects"), name))
    registry = {}
    for name in names:
        module = importlib.import_module("tools." + name)
        module = importlib.reload(module)
        register = getattr(module, "register", None)
        if callable(register):
            register(registry)
    return registry


def start_server():
    global _server
    with _lock:
        if _server and _server.running:
            return "http://%s:%d/mcp" % (_server.host, _server.port)
        from dispatch import start as start_dispatch
        from mcp_handler import MCPHandler
        from server import MCPServer
        start_dispatch()
        config = _config()["server"]
        candidate = MCPServer(MCPHandler(_tool_registry()), config["host"], config["port"])
        candidate.start()
        _server = candidate
        return "http://%s:%d/mcp" % (candidate.host, candidate.port)


def _status_text():
    if _server and _server.running:
        return "Status: listening on http://%s:%d/mcp" % (_server.host, _server.port)
    return "Status: stopped"


def stop_server():
    global _server
    with _lock:
        candidate, _server = _server, None
        if candidate:
            candidate.stop()
            return True
        return False


if _ICLONE_AVAILABLE:
    class DialogCallback(RLPy.RDialogCallback):
        def __init__(self):
            RLPy.RDialogCallback.__init__(self)

        def OnDialogClose(self):
            # Closing the window only hides the controls; the server keeps
            # running until Stop is pressed or iClone exits.
            global _dialog
            _dialog = None
            return True


def show_dialog():
    global _dialog
    if not _ICLONE_AVAILABLE:
        raise RuntimeError("Jay's iClone MCP must be loaded inside iClone 8")
    if _dialog is not None:
        _dialog.Show()
        return
    _dialog = RLPy.RUi.CreateRDialog()
    _dialog.SetWindowTitle("Jay's iClone MCP")
    callback = DialogCallback()
    _callbacks.append(callback)
    _dialog.RegisterEventCallback(callback)
    dialog = wrapInstance(int(_dialog.GetWindow()), QtWidgets.QDialog)
    layout = dialog.layout()
    label = QtWidgets.QLabel("iClone 8 MCP server (local only)\nCommands run on iClone's main thread.\nClosing this window leaves the server running.")
    layout.addWidget(label)
    status = QtWidgets.QLabel(_status_text())
    layout.addWidget(status)
    start_button = QtWidgets.QPushButton("Start")
    stop_button = QtWidgets.QPushButton("Stop")
    layout.addWidget(start_button)
    layout.addWidget(stop_button)

    def start_from_ui():
        try:
            status.setText("Status: listening on " + start_server())
        except Exception as error:
            status.setText("Status: error - " + str(error))

    def stop_from_ui():
        status.setText("Status: stopped" if stop_server() else "Status: already stopped")

    start_button.clicked.connect(start_from_ui)
    stop_button.clicked.connect(stop_from_ui)
    _dialog.Show()


def initialize_plugin():
    if not _ICLONE_AVAILABLE:
        raise RuntimeError("Jay's iClone MCP must be loaded inside iClone 8")
    main_window = wrapInstance(int(RLPy.RUi.GetMainWindow()), QtWidgets.QMainWindow)
    menu = main_window.menuBar().findChild(QtWidgets.QMenu, "jays_iclone_mcp_menu")
    if menu is None:
        menu = wrapInstance(int(RLPy.RUi.AddMenu("Jay's iClone MCP", RLPy.EMenu_Plugins)), QtWidgets.QMenu)
        menu.setObjectName("jays_iclone_mcp_menu")
    action = menu.addAction("Open MCP server")
    action.triggered.connect(show_dialog)
    if _config().get("plugin", {}).get("autostart", True):
        try:
            print("Jay's iClone MCP: listening on " + start_server())
        except Exception as error:
            print("Jay's iClone MCP: autostart failed - %s" % error)


def run_script():
    if not _ICLONE_AVAILABLE:
        raise RuntimeError("Jay's iClone MCP must be loaded inside iClone 8")
    initialize_plugin()
