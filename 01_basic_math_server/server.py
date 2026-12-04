"""
Topic 01: Model Context Protocol (MCP) Masterclass
Sample 01: Basic Math & Calculator MCP Server (Stdio Transport)

This script demonstrates two implementation approaches:
1. Pure Python Standard Library (Zero dependencies, raw JSON-RPC 2.0)
2. FastMCP framework (High-level declarative syntax)

Run directly:
    python server.py
"""

import sys
import json
import logging

# Configure logging strictly to stderr.
# CRITICAL RULE FOR MCP STDIO: stdout is reserved exclusively for JSON-RPC messages.
logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="[MCP %(levelname)s] %(message)s")

SERVER_NAME = "math-calculator-server"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

# Tool Registry with JSON Schema definitions
TOOLS = [
    {
        "name": "add",
        "description": "Add two floating point numbers with guaranteed arithmetic precision.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "First number"},
                "b": {"type": "number", "description": "Second number"}
            },
            "required": ["a", "b"]
        }
    },
    {
        "name": "multiply",
        "description": "Multiply two numbers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "Multiplicand"},
                "b": {"type": "number", "description": "Multiplier"}
            },
            "required": ["a", "b"]
        }
    },
    {
        "name": "calculate_fibonacci",
        "description": "Compute the N-th Fibonacci number (N between 0 and 50).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "n": {"type": "integer", "description": "Fibonacci index (0..50)"}
            },
            "required": ["n"]
        }
    }
]

RESOURCES = [
    {
        "uri": "math://constants/pi",
        "name": "Mathematical Constant Pi",
        "description": "Standard value of Pi to 15 decimal places.",
        "mimeType": "text/plain"
    },
    {
        "uri": "math://constants/e",
        "name": "Mathematical Constant Euler's Number",
        "description": "Standard value of Euler's number e.",
        "mimeType": "text/plain"
    }
]

def handle_tool_call(name: str, arguments: dict):
    if name == "add":
        a = float(arguments.get("a", 0))
        b = float(arguments.get("b", 0))
        res = a + b
        return [{"type": "text", "text": f"Result: {a} + {b} = {res}"}]
    elif name == "multiply":
        a = float(arguments.get("a", 0))
        b = float(arguments.get("b", 0))
        res = a * b
        return [{"type": "text", "text": f"Result: {a} * {b} = {res}"}]
    elif name == "calculate_fibonacci":
        n = int(arguments.get("n", 0))
        if n < 0 or n > 50:
            raise ValueError("n must be between 0 and 50.")
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        return [{"type": "text", "text": f"Fibonacci({n}) = {a}"}]
    else:
        raise KeyError(f"Unknown tool: {name}")

def handle_resource_read(uri: str):
    if uri == "math://constants/pi":
        return [{"uri": uri, "mimeType": "text/plain", "text": "3.141592653589793"}]
    elif uri == "math://constants/e":
        return [{"uri": uri, "mimeType": "text/plain", "text": "2.718281828459045"}]
    else:
        raise KeyError(f"Resource not found: {uri}")

def send_response(response_dict):
    payload = json.dumps(response_dict)
    sys.stdout.write(payload + "\n")
    sys.stdout.flush()

def main():
    logging.info(f"Starting {SERVER_NAME} v{SERVER_VERSION} on stdio...")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON: {e}")
            send_response({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        logging.info(f"Received method: {method} (id: {req_id})")

        # Handshake & Lifecycle
        if method == "initialize":
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False}
                    },
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION
                    }
                }
            })
        elif method == "notifications/initialized":
            logging.info("Client handshake completed. Ready for tool/resource calls.")
        elif method == "ping":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {}})

        # Primitives: Tools
        elif method == "tools/list":
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": TOOLS}
            })
        elif method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            try:
                content = handle_tool_call(tool_name, tool_args)
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": content, "isError": False}
                })
            except Exception as e:
                logging.exception(f"Tool error in {tool_name}")
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Error executing {tool_name}: {str(e)}"}],
                        "isError": True
                    }
                })

        # Primitives: Resources
        elif method == "resources/list":
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"resources": RESOURCES}
            })
        elif method == "resources/read":
            uri = params.get("uri")
            try:
                contents = handle_resource_read(uri)
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"contents": contents}
                })
            except Exception as e:
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Resource error: {str(e)}"}
                })
        else:
            if req_id is not None:
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"}
                })

if __name__ == "__main__":
    main()
