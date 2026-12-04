"""
Test client to verify basic math MCP server over stdio.
"""

import subprocess
import json
import sys

def main():
    proc = subprocess.Popen(
        [sys.executable, "server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    def send_and_recv(msg):
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        return json.loads(line)

    print("1. Sending initialize...")
    r1 = send_and_recv({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1.0"}
        }
    })
    print("Initialize Response:", json.dumps(r1, indent=2))
    assert r1["result"]["serverInfo"]["name"] == "math-calculator-server"

    print("\n2. Sending notifications/initialized...")
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
    proc.stdin.flush()

    print("\n3. Listing Tools...")
    r3 = send_and_recv({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools = [t["name"] for t in r3["result"]["tools"]]
    print("Discovered Tools:", tools)
    assert "add" in tools and "calculate_fibonacci" in tools

    print("\n4. Calling add(a=42, b=58)...")
    r4 = send_and_recv({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "add", "arguments": {"a": 42, "b": 58}}
    })
    print("Add Tool Result:", r4["result"]["content"][0]["text"])
    assert "100" in r4["result"]["content"][0]["text"]

    print("\n5. Reading Resource math://constants/pi...")
    r5 = send_and_recv({
        "jsonrpc": "2.0",
        "id": 4,
        "method": "resources/read",
        "params": {"uri": "math://constants/pi"}
    })
    print("Pi Resource Result:", r5["result"]["contents"][0]["text"])
    assert "3.14159" in r5["result"]["contents"][0]["text"]

    proc.terminate()
    print("\nAll stdio verification checks PASSED successfully!")

if __name__ == "__main__":
    main()
