import json


class MCPHandler:
    def __init__(self, tools):
        self.tools = tools

    def __call__(self, body):
        request = {}
        try:
            request = json.loads(body)
            method = request.get("method")
            # JSON-RPC notifications (no "id") get no response body; the HTTP
            # layer answers them with 202 Accepted as MCP Streamable HTTP requires.
            if "id" not in request:
                return None
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "jays-iclone-mcp", "title": "Jay's iClone MCP", "version": "0.3.0"}}
            elif method == "tools/list":
                result = {"tools": [{"name": name, "description": meta["description"], "inputSchema": meta["inputSchema"]} for name, meta in self.tools.items()]}
            elif method == "tools/call":
                params = request.get("params", {})
                name = params.get("name")
                if name not in self.tools:
                    raise ValueError("Unknown tool: %s" % name)
                tool = self.tools[name]
                arguments = params.get("arguments", {})
                if tool.get("main_thread"):
                    from dispatch import run
                    response = run(lambda: tool["handler"](arguments))
                else:
                    response = tool["handler"](arguments)
                result = {"content": [{"type": "text", "text": json.dumps(response, ensure_ascii=False)}]}
            elif method == "ping":
                result = {}
            else:
                raise ValueError("Unsupported method: %s" % method)
            return json.dumps({"jsonrpc": "2.0", "id": request.get("id"), "result": result}, ensure_ascii=False)
        except Exception as error:
            request_id = request.get("id") if isinstance(request, dict) else None
            return json.dumps({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32603, "message": str(error)}}, ensure_ascii=False)
