"""Regenerate bridge/tools-snapshot.json from the plugin's tool registry.

Runs outside iClone by stubbing the RLPy module, so it only reads tool
names, descriptions and input schemas. Run after adding or changing tools:

    python bridge/make_snapshot.py
"""
import json
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Any:
    def __getattr__(self, _name):
        return _Any()

    def __call__(self, *_args, **_kwargs):
        return _Any()

    def __mro_entries__(self, _bases):
        return (object,)


class _StubModule(types.ModuleType):
    def __getattr__(self, _name):
        return _Any()


sys.modules["RLPy"] = _StubModule("RLPy")
sys.path.insert(0, ROOT)

import main  # noqa: E402

registry = main._tool_registry()
tools = [{"name": n, "description": m["description"], "inputSchema": m["inputSchema"]} for n, m in registry.items()]
target = os.path.join(ROOT, "bridge", "tools-snapshot.json")
with open(target, "w", encoding="utf-8") as stream:
    json.dump({"tools": tools}, stream, ensure_ascii=False, indent=1)
    stream.write("\n")
print("Wrote %d tools to %s" % (len(tools), target))
