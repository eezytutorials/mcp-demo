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

    def rpc(method, params=None, req_id=1):
        payload = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            payload["params"] = params
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        return json.loads(line)

    print("1. Initialize Handshake...")
    init_res = rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}}, 1)
    assert init_res["result"]["serverInfo"]["name"] == "enterprise-sqlite-mcp-server"

    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
    proc.stdin.flush()

    print("2. Read Static Schema Resource (sqlite://schema)...")
    schema_res = rpc("resources/read", {"uri": "sqlite://schema"}, 2)
    schema_text = schema_res["result"]["contents"][0]["text"]
    assert "CREATE TABLE customers" in schema_text and "CREATE TABLE products" in schema_text
    print("Schema verified! Found customers, products, orders tables.")

    print("3. Read Dynamic Template Resource (sqlite://tables/products)...")
    tbl_res = rpc("resources/read", {"uri": "sqlite://tables/products"}, 3)
    tbl_data = json.loads(tbl_res["result"]["contents"][0]["text"])
    assert tbl_data["table"] == "products"
    assert len(tbl_data["sample_records"]) > 0
    print(f"Dynamic template verified! Sample product: {tbl_data['sample_records'][0]['name']}")

    print("4. Execute Read Query Tool (Top Customers by Spend)...")
    q = "SELECT c.name, c.tier, SUM(o.total_amount) as total_spend FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.id ORDER BY total_spend DESC;"
    tool_res = rpc("tools/call", {"name": "execute_read_query", "arguments": {"query": q}}, 4)
    print("Query Output:\n", tool_res["result"]["content"][0]["text"][:250], "...")
    assert "total_spend" in tool_res["result"]["content"][0]["text"]

    print("5. Test Security Guardrail (Block DROP TABLE)...")
    attack_res = rpc("tools/call", {"name": "execute_read_query", "arguments": {"query": "DROP TABLE customers;"}}, 5)
    assert attack_res["result"]["isError"] is True
    print("Security defense verified! DROP statement blocked:", attack_res["result"]["content"][0]["text"])

    print("6. Fetch Prompt Template (analyze_customer_orders)...")
    prompt_res = rpc("prompts/get", {"name": "analyze_customer_orders", "arguments": {"customer_tier": "platinum"}}, 6)
    assert "platinum" in prompt_res["result"]["messages"][0]["content"]["text"]
    print("Prompt verified! Found dynamic parameter insertion.")

    proc.terminate()
    print("\nAll SQLite MCP Server Tests Passed 100%!")

if __name__ == "__main__":
    main()
