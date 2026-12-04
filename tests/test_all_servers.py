"""
Topic 01: Model Context Protocol (MCP) Masterclass
Automated Test Suite for All Server Samples
"""

import unittest
import subprocess
import json
import sys
import os

class TestMCPServers(unittest.TestCase):
    def test_sample01_math_server(self):
        script = os.path.abspath(os.path.join(os.path.dirname(__file__), "../01_basic_math_server/server.py"))
        proc = subprocess.Popen([sys.executable, script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        
        # Initialize
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}) + "\n")
        proc.stdin.flush()
        init_res = json.loads(proc.stdout.readline())
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "math-calculator-server")

        # Call Tool
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "multiply", "arguments": {"a": 7, "b": 6}}}) + "\n")
        proc.stdin.flush()
        tool_res = json.loads(proc.stdout.readline())
        self.assertIn("42.0", tool_res["result"]["content"][0]["text"])

        proc.terminate()

    def test_sample02_sqlite_server(self):
        script = os.path.abspath(os.path.join(os.path.dirname(__file__), "../02_sqlite_resource_server/server.py"))
        proc = subprocess.Popen([sys.executable, script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

        # Initialize
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}) + "\n")
        proc.stdin.flush()
        init_res = json.loads(proc.stdout.readline())
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "enterprise-sqlite-mcp-server")

        # Read Resource
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "sqlite://schema"}}) + "\n")
        proc.stdin.flush()
        res = json.loads(proc.stdout.readline())
        self.assertIn("CREATE TABLE customers", res["result"]["contents"][0]["text"])

        proc.terminate()

    def test_sample03_agentic_server(self):
        script = os.path.abspath(os.path.join(os.path.dirname(__file__), "../03_advanced_agentic_server/server.py"))
        proc = subprocess.Popen([sys.executable, script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

        # Initialize
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}) + "\n")
        proc.stdin.flush()
        init_res = json.loads(proc.stdout.readline())
        self.assertIn("sampling", init_res["result"]["capabilities"])

        proc.terminate()

if __name__ == "__main__":
    unittest.main()
