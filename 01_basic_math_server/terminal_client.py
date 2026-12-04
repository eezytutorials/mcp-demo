"""
Interactive stdio client for the basic math MCP server.

Part 1, slide 7 types these words. Each command becomes one JSON-RPC line.

    python3 terminal_client.py
    >>> initialize
    >>> list
    >>> call add a=2 b=3
    >>> call calculate_fibonacci n=3
    >>> exit
"""

import json
import os
import shlex
import subprocess
import sys

SERVER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py")

proc = subprocess.Popen(
    [sys.executable, SERVER_PATH],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1,
)

req_id = 1


def send_rpc(method, params=None, is_notification=False):
    global req_id
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    if not is_notification:
        msg["id"] = req_id
        req_id += 1
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    if not is_notification:
        line = proc.stdout.readline()
        return json.loads(line) if line else {}
    return None


print("Type: initialize | list | call <tool> key=val ... | exit")

try:
    while True:
        try:
            cmd = input("\n>>> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not cmd:
            continue
        if cmd in ("exit", "quit"):
            break

        parts = shlex.split(cmd)
        action = parts[0]

        if action == "initialize":
            res = send_rpc("initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "simple-cli", "version": "1.0"},
            })
            send_rpc("notifications/initialized", is_notification=True)
            name = res.get("result", {}).get("serverInfo", {}).get("name", "unknown")
            print(f"<<< name {name}")

        elif action == "list":
            res = send_rpc("tools/list", {})
            tools = [t["name"] for t in res.get("result", {}).get("tools", [])]
            print(f"<<< tools: {', '.join(tools)}")

        elif action == "call" and len(parts) >= 2:
            tool_name = parts[1]
            args = {}
            for kv in parts[2:]:
                if "=" not in kv:
                    print(f"Skip {kv}: expected key=value")
                    continue
                k, v = kv.split("=", 1)
                try:
                    v = json.loads(v)
                except json.JSONDecodeError:
                    pass
                args[k] = v
            res = send_rpc("tools/call", {"name": tool_name, "arguments": args})
            content = res.get("result", {}).get("content", [])
            for item in content:
                if "text" in item:
                    print(f"<<< text: {item['text']}")
            if "error" in res:
                print(f"<<< error: {res['error']}")
        else:
            print("Usage: initialize | list | call add a=2 b=3")
finally:
    proc.terminate()
