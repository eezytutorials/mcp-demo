"""
Topic 01: Model Context Protocol (MCP) Masterclass
Client Example: Reusable Python MCP Stdio Client

This client can connect to ANY MCP server running over stdio, perform the protocol handshake,
discover available tools, call tools, and retrieve resources.
"""

import subprocess
import json
import sys
import os

class MCPClient:
    def __init__(self, command: list):
        self.command = command
        self.proc = None
        self.req_id = 0

    def start(self):
        self.proc = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

    def _rpc(self, method: str, params: dict = None):
        self.req_id += 1
        payload = {"jsonrpc": "2.0", "id": self.req_id, "method": method}
        if params is not None:
            payload["params"] = params
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read()
            raise RuntimeError(f"Server closed connection unexpectedly. Stderr: {err}")
        return json.loads(line)

    def initialize(self):
        res = self._rpc("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "csetamila-mcp-client", "version": "1.0.0"}
        })
        # Send initialized notification
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.proc.stdin.flush()
        return res.get("result", {})

    def list_tools(self):
        return self._rpc("tools/list", {}).get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict):
        return self._rpc("tools/call", {"name": name, "arguments": arguments}).get("result", {})

    def list_resources(self):
        return self._rpc("resources/list", {}).get("result", {}).get("resources", [])

    def read_resource(self, uri: str):
        return self._rpc("resources/read", {"uri": uri}).get("result", {}).get("contents", [])

    def close(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait()

if __name__ == "__main__":
    server_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "../02_sqlite_resource_server/server.py"))
    print(f"Connecting to MCP server: {server_script} ...")
    client = MCPClient([sys.executable, server_script])
    client.start()

    init_info = client.initialize()
    print("Server Connected:", init_info.get("serverInfo", {}).get("name"))

    tools = client.list_tools()
    print("\nDiscovered Tools:")
    for t in tools:
        print(f"  • {t['name']}: {t['description']}")

    print("\nCalling execute_read_query for product inventory:")
    res = client.call_tool("execute_read_query", {
        "query": "SELECT sku, name, price, stock_quantity FROM products WHERE price > 100 ORDER BY price DESC;"
    })
    print(res["content"][0]["text"])

    client.close()
    print("\nClient session cleanly terminated.")
