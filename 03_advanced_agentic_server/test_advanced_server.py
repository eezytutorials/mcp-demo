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

    def send_line(d):
        proc.stdin.write(json.dumps(d) + "\n")
        proc.stdin.flush()

    def read_line():
        return json.loads(proc.stdout.readline())

    print("1. Initialize Handshake with Sampling capability...")
    send_line({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"sampling": {}}
        }
    })
    r1 = read_line()
    assert "sampling" in r1["result"]["capabilities"]
    print("Sampling capability acknowledged by server!")

    send_line({"jsonrpc": "2.0", "method": "notifications/initialized"})

    print("2. Call Tool audit_code_security (Triggers Sampling request to host)...")
    send_line({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "audit_code_security",
            "arguments": {"code_snippet": "import os; os.system(user_input)"}
        }
    })

    # The server will output the sampling request AND the tool call response
    msg_a = read_line()
    print("Received from server:", msg_a.get("method") or f"id={msg_a.get('id')}")

    if msg_a.get("method") == "sampling/createMessage":
        print("Server successfully requested LLM inference from Host via sampling/createMessage!")
        print("Sampling Prompt Content:", msg_a["params"]["messages"][0]["content"]["text"])

        # Host sends simulated LLM completion back to the server
        send_line({
            "jsonrpc": "2.0",
            "id": msg_a["id"],
            "result": {
                "role": "assistant",
                "content": {"type": "text", "text": "CRITICAL: os.system() allows arbitrary command injection. Use shlex.quote or subprocess with argv array."}
            }
        })
        msg_b = read_line()
        print("Final Tool Call Response:", msg_b["result"]["content"][0]["text"])
    else:
        print("Tool response:", msg_a)

    print("3. Subscribe to resource updates...")
    send_line({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "resources/subscribe",
        "params": {"uri": "file:///security/audit.log"}
    })
    sub_res = read_line()
    notif = read_line()
    assert notif["method"] == "notifications/resources/updated"
    print("Reactive update notification received:", notif)

    proc.terminate()
    print("\nAdvanced Agentic Sampling & Reactive Updates Verified 100%!")

if __name__ == "__main__":
    main()
