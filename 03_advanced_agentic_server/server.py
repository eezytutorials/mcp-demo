"""
Topic 01: Model Context Protocol (MCP) Masterclass
Sample 03: Advanced Agentic MCP Server (Sampling & Reactive Updates)

Features:
- Sampling (`sampling/createMessage`): The server asks the host's model to analyze text.
- Updates (`notifications/resources/updated`): The server tells the host that data changed.
- Roots (`roots/list`) and progress (`notifications/progress`) are not handled. self.roots stays empty.
"""

import sys
import json
import logging
import os

logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="[MCP AGENTIC %(levelname)s] %(message)s")

SERVER_NAME = "agentic-sampling-mcp-server"
SERVER_VERSION = "2.0.0"
PROTOCOL_VERSION = "2024-11-05"

class AgenticServer:
    def __init__(self):
        self.subscribed_clients = set()
        self.roots = []
        self.next_req_id = 1000

    def send_rpc(self, payload):
        sys.stdout.write(json.dumps(payload) + "\n")
        sys.stdout.flush()

    def request_sampling(self, prompt_text: str, system_prompt: str = "You are a code security auditor."):
        """
        Request the host model to perform LLM inference via MCP Sampling!
        Notice: The server does NOT need its own OpenAI/Anthropic API key.
        """
        req_id = self.next_req_id
        self.next_req_id += 1
        sampling_msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "sampling/createMessage",
            "params": {
                "messages": [
                    {
                        "role": "user",
                        "content": {"type": "text", "text": prompt_text}
                    }
                ],
                "systemPrompt": system_prompt,
                "maxTokens": 500,
                "temperature": 0.2
            }
        }
        self.send_rpc(sampling_msg)
        return req_id

    def handle_audit_code(self, code_snippet: str, host_response_callback=None):
        """
        Tool that triggers an LLM sampling request back to the host!
        """
        prompt = f"Analyze this Python snippet for security vulnerabilities:\n\n```python\n{code_snippet}\n```"
        sampling_id = self.request_sampling(prompt)
        return [
            {
                "type": "text",
                "text": f"Dispatched sampling request id={sampling_id} to host LLM. Awaiting synthesis."
            }
        ]

def main():
    server = AgenticServer()
    logging.info(f"Started {SERVER_NAME} with Sampling capabilities.")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        # Check if this is a response from the host (e.g. response to sampling/createMessage)
        if "result" in req or "error" in req:
            logging.info(f"Host responded to server request id={req_id}: {req.get('result')}")
            continue

        if method == "initialize":
            server.send_rpc({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": True},
                        "resources": {"subscribe": True},
                        "sampling": {}
                    },
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}
                }
            })
        elif method == "notifications/initialized":
            logging.info("Handshake complete.")
        elif method == "tools/list":
            tools = [
                {
                    "name": "audit_code_security",
                    "description": "Trigger an agentic reasoning loop using Host LLM sampling to audit code security.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "code_snippet": {"type": "string", "description": "Python code to audit"}
                        },
                        "required": ["code_snippet"]
                    }
                }
            ]
            server.send_rpc({"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}})
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments", {})
            if name == "audit_code_security":
                content = server.handle_audit_code(args.get("code_snippet", ""))
                server.send_rpc({"jsonrpc": "2.0", "id": req_id, "result": {"content": content, "isError": False}})
        elif method == "resources/subscribe":
            uri = params.get("uri")
            server.subscribed_clients.add(uri)
            server.send_rpc({"jsonrpc": "2.0", "id": req_id, "result": {}})
            # Immediately notify of current state
            server.send_rpc({
                "jsonrpc": "2.0",
                "method": "notifications/resources/updated",
                "params": {"uri": uri}
            })

if __name__ == "__main__":
    main()
