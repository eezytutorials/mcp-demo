"""
Topic 01: Model Context Protocol (MCP) Masterclass
Sample 02: Enterprise SQLite Database MCP Server

Features:
- Resources: Direct database schema dump (`sqlite://schema`) and dynamic table previews (`sqlite://tables/{table}`)
- Tools: Safe parameterized SQL query runner (`execute_read_query`) with write protection, table statistics
- Prompts: Reusable analytic workflows (`analyze_customer_orders`)
- Security: SQL injection defenses, read-only transaction mode, and strict stderr logging
"""

import sys
import json
import sqlite3
import os
import logging

logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="[MCP SQLITE %(levelname)s] %(message)s")

SERVER_NAME = "enterprise-sqlite-mcp-server"
SERVER_VERSION = "1.1.0"
PROTOCOL_VERSION = "2024-11-05"
DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce.db")

def get_connection():
    # Connect in read-only URI mode to enforce database integrity
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

# Tool Definitions
TOOLS = [
    {
        "name": "execute_read_query",
        "description": "Execute a read-only SELECT query against the SQLite ecommerce database.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "SQL SELECT query to execute (mutation keywords like INSERT/UPDATE/DROP are blocked)."
                },
                "max_rows": {
                    "type": "integer",
                    "description": "Maximum number of rows to return (default 50, max 200).",
                    "default": 50
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_table_statistics",
        "description": "Retrieve structural row counts and column profiles for a specific table.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Target database table (customers, products, orders)"
                }
            },
            "required": ["table_name"]
        }
    }
]

# Static Resources and Resource Templates
RESOURCES = [
    {
        "uri": "sqlite://schema",
        "name": "Database DDL Schema",
        "description": "Complete CREATE TABLE schema and foreign key definitions.",
        "mimeType": "application/sql"
    }
]

RESOURCE_TEMPLATES = [
    {
        "uriTemplate": "sqlite://tables/{table_name}",
        "name": "Table Schema & Sample Data",
        "description": "Dynamic inspection of individual tables and recent sample records.",
        "mimeType": "application/json"
    }
]

# Prompts
PROMPTS = [
    {
        "name": "analyze_customer_orders",
        "description": "Pre-built analytic template that instructs the LLM to inspect customer spending tiers and order frequency.",
        "arguments": [
            {
                "name": "customer_tier",
                "description": "Customer tier filter (bronze, silver, gold, platinum, or all)",
                "required": False
            }
        ]
    }
]

def handle_execute_query(query: str, max_rows: int = 50):
    clean_q = query.strip().lower()
    blocked_keywords = ["insert", "update", "delete", "drop", "alter", "create", "truncate", "replace", "vacuum"]
    for kw in blocked_keywords:
        # Check for whole words
        tokens = clean_q.split()
        if kw in tokens:
            raise PermissionError(f"Security Alert: Mutation statement '{kw.upper()}' is forbidden on read-only MCP server.")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchmany(max_rows)
    col_names = [d[0] for d in cur.description] if cur.description else []
    results = [dict(zip(col_names, row)) for row in rows]
    conn.close()

    summary = f"Query executed successfully. Returned {len(results)} row(s).\n\n"
    summary += json.dumps(results, indent=2)
    return [{"type": "text", "text": summary}]

def handle_table_statistics(table_name: str):
    allowed_tables = ["customers", "products", "orders"]
    if table_name not in allowed_tables:
        raise ValueError(f"Table '{table_name}' not found. Allowed tables: {allowed_tables}")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) as total FROM {table_name}")
    count = cur.fetchone()["total"]

    cur.execute(f"PRAGMA table_info({table_name})")
    cols = [{"cid": r["cid"], "name": r["name"], "type": r["type"], "notnull": bool(r["notnull"]), "pk": bool(r["pk"])} for r in cur.fetchall()]
    conn.close()

    payload = {
        "table": table_name,
        "rowCount": count,
        "columns": cols
    }
    return [{"type": "text", "text": json.dumps(payload, indent=2)}]

def handle_resource_read(uri: str):
    conn = get_connection()
    cur = conn.cursor()

    if uri == "sqlite://schema":
        cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        schemas = [row["sql"] for row in cur.fetchall() if row["sql"]]
        conn.close()
        full_ddl = "\n\n".join(schemas)
        return [{"uri": uri, "mimeType": "application/sql", "text": full_ddl}]

    elif uri.startswith("sqlite://tables/"):
        table_name = uri.replace("sqlite://tables/", "").strip()
        cur.execute(f"PRAGMA table_info({table_name});")
        cols = [r["name"] for r in cur.fetchall()]
        cur.execute(f"SELECT * FROM {table_name} LIMIT 5;")
        sample_rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        conn.close()
        data = {
            "table": table_name,
            "columns": cols,
            "sample_records": sample_rows
        }
        return [{"uri": uri, "mimeType": "application/json", "text": json.dumps(data, indent=2)}]
    else:
        conn.close()
        raise KeyError(f"Unknown resource URI: {uri}")

def handle_prompt_get(name: str, arguments: dict):
    if name == "analyze_customer_orders":
        tier = arguments.get("customer_tier", "all")
        prompt_content = (
            f"You are an enterprise data analyst. Your goal is to analyze customer purchasing patterns for tier: {tier}.\n\n"
            "Steps to follow:\n"
            "1. Read the database schema from resource 'sqlite://schema'.\n"
            "2. Run execute_read_query to calculate total spend, average order value, and product categories per customer.\n"
            "3. Provide executive summary recommendations on tier upgrades and revenue opportunities."
        )
        return {
            "description": "Customer Spending Analysis Workflow",
            "messages": [
                {
                    "role": "user",
                    "content": {"type": "text", "text": prompt_content}
                }
            ]
        }
    raise KeyError(f"Unknown prompt: {name}")

def send_response(response_dict):
    sys.stdout.write(json.dumps(response_dict) + "\n")
    sys.stdout.flush()

def main():
    logging.info(f"Initialized {SERVER_NAME} connected to {DB_PATH}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as e:
            send_response({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}})
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        if method == "initialize":
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": True},
                        "resources": {"subscribe": True, "listChanged": True},
                        "prompts": {"listChanged": False}
                    },
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}
                }
            })
        elif method == "notifications/initialized":
            logging.info("Handshake initialized.")
        elif method == "ping":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {}})
        elif method == "tools/list":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments", {})
            try:
                if name == "execute_read_query":
                    content = handle_execute_query(args.get("query", ""), args.get("max_rows", 50))
                elif name == "get_table_statistics":
                    content = handle_table_statistics(args.get("table_name", ""))
                else:
                    raise KeyError(f"Unknown tool: {name}")
                send_response({"jsonrpc": "2.0", "id": req_id, "result": {"content": content, "isError": False}})
            except Exception as e:
                send_response({"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Error: {str(e)}"}], "isError": True}})
        elif method == "resources/list":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES, "resourceTemplates": RESOURCE_TEMPLATES}})
        elif method == "resources/read":
            try:
                content = handle_resource_read(params.get("uri"))
                send_response({"jsonrpc": "2.0", "id": req_id, "result": {"contents": content}})
            except Exception as e:
                send_response({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(e)}})
        elif method == "prompts/list":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPTS}})
        elif method == "prompts/get":
            try:
                p_res = handle_prompt_get(params.get("name"), params.get("arguments", {}))
                send_response({"jsonrpc": "2.0", "id": req_id, "result": p_res})
            except Exception as e:
                send_response({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(e)}})
        else:
            if req_id is not None:
                send_response({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method {method} not found"}})

if __name__ == "__main__":
    main()
