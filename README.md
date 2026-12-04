# CSE Tamila Masterclass Series — Topic 01: Model Context Protocol (MCP)

> **Complete Foundational to Advanced Engineering Guide, Specification & Production Codebase**  
> *Course Track: AI Engineering & System Architecture Masterclass*
> 
*MCP in Tamil - https://youtu.be/D6HVxl4zjd8*

---

## 📌 Executive Overview

The **Model Context Protocol (MCP)** is an open protocol open-sourced by Anthropic that standardizes how Large Language Model (LLM) applications connect to external tools, enterprise context, and execution runtimes.

Prior to MCP, connecting $M$ frontier models (Claude, ChatGPT, Gemini, local models) to $N$ enterprise systems (PostgreSQL, Slack, GitHub, Jira) required $M \times N$ fragile, proprietary integration layers. MCP reduces this complexity to **$M + N$**, functioning as the **universal USB-C standard for AI applications**.

---

## 🏗 System Architecture & Topologies

```
+-------------------------------------------------------------------------+
|                              MCP HOST                                   |
|   (Claude Desktop, Cursor IDE, OpenMausBot, Autonomous Agent Runtime)   |
|                                                                         |
|   +-------------------+                     +-----------------------+   |
|   |   MCP Client A    |                     |     MCP Client B      |   |
|   +---------+---------+                     +-----------+-----------+   |
+-------------|-------------------------------------------|---------------+
              | Local IPC (Stdio)                         | Remote SSE / HTTP
              v                                           v
+-----------------------------+             +-----------------------------+
|      MCP Server Alpha       |             |       MCP Server Beta       |
|    (Local Math & Tools)     |             |    (Enterprise Database)    |
|                             |             |                             |
|  • Resources (Files/Logs)   |             |  • Resources (SQL Schemas)  |
|  • Tools (add, calculate)   |             |  • Tools (execute_query)    |
|  • Prompts (Templates)      |             |  • Dynamic Subscriptions    |
+-----------------------------+             +-----------------------------+
```

### The 3 Core Roles:
1. **Host Application**: The user-facing program (e.g. Claude Desktop, Cursor, OpenMausBot) that controls authentication, manages LLM conversational history, and enforces user approval gates.
2. **MCP Client**: An in-process protocol adapter maintained by the Host that negotiates capabilities 1-to-1 with an MCP Server.
3. **MCP Server**: An isolated, lightweight process exposing domain-specific data (**Resources**) and capabilities (**Tools**).

### Communication Transports:
- **Stdio (`standard input / output`)**: Ultra-low latency (< 1ms IPC), zero network configuration, ideal for local desktop tools and developer utilities. Subprocess isolation guarantees host stability.
- **SSE (`Server-Sent Events`) / Streamable HTTP**: Asynchronous bidirectional web transport for remote servers, cloud infrastructure, and distributed multi-tenant environments.

---

## 🧩 The Three Core Primitives

| Primitive | Nature | Analogy | Description |
| :--- | :--- | :--- | :--- |
| **Resources** | Passive (Read-Only) | `HTTP GET` | Application-controlled documents, file dumps, and live database schemas identified by URI schemes (e.g. `sqlite://schema`, `file:///logs/app.log`). |
| **Tools** | Active (Executable) | `HTTP POST` | Model-controlled callable functions with strict JSON Schema input validation and human confirmation gates. |
| **Prompts** | Guided Workflows | `GET /templates` | Server-defined prompt shortcuts that package context, system instructions, and dynamic arguments for standard tasks. |

---

## 🔄 The Protocol Handshake & JSON-RPC 2.0 Lifecycle

All communication uses standard **JSON-RPC 2.0**:

1. **Client Handshake Request (`initialize`)**:
   ```json
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "initialize",
     "params": {
       "protocolVersion": "2024-11-05",
       "capabilities": { "roots": { "listChanged": true } },
       "clientInfo": { "name": "claude-client", "version": "1.0.0" }
     }
   }
   ```
2. **Server Handshake Response**:
   ```json
   {
     "jsonrpc": "2.0",
     "id": 1,
     "result": {
       "protocolVersion": "2024-11-05",
       "capabilities": {
         "tools": { "listChanged": true },
         "resources": { "subscribe": true }
       },
       "serverInfo": { "name": "sqlite-mcp-server", "version": "1.1.0" }
     }
   }
   ```
3. **Initialized Notification**:
   ```json
   {
     "jsonrpc": "2.0",
     "method": "notifications/initialized"
   }
   ```
4. **Tool Discovery & Invocation**:
   - `tools/list`: Server returns array of tools and schemas.
   - `tools/call`: Host requests execution with validated parameters.

---

## 📂 Repository Structure & Hands-on Samples

```
mcp_masterclass_codebase/
├── 01_basic_math_server/          # Beginner: Pure Python Stdio Server
│   ├── server.py                  # Math tools, constants resources
│   ├── terminal_client.py         # Type initialize, list, and call
│   ├── test_stdio.py              # Subprocess protocol verification
│   └── requirements.txt
├── 02_sqlite_resource_server/      # Intermediate: Enterprise Database
│   ├── server.py                  # Read-only SQL queries, dynamic schema URIs
│   ├── seed_data.py               # E-commerce SQLite seeder
│   └── test_sqlite_server.py      # Automated security & query test
├── 03_advanced_agentic_server/     # Advanced: Agentic Sampling & Reactive Updates
│   ├── server.py                  # Reverse sampling/createMessage & subscriptions
│   └── test_advanced_server.py    # Host LLM simulation test
├── client_examples/
│   └── generic_stdio_client.py    # Small client that waits for each line
├── config_examples/
│   ├── claude_desktop_config.json # Production config for Claude Desktop
│   └── cursor_mcp_config.json     # Configuration for Cursor IDE
└── tests/
    └── test_all_servers.py        # Master test suite (Runs in 0.1s)
```

---

## 🚀 Quickstart Guide

### 1. Test Sample 01 (Basic Math Server)
```bash
cd 01_basic_math_server
python3 test_stdio.py
python3 terminal_client.py
```

### 2. Test Sample 02 (SQLite Database Server)
```bash
cd ../02_sqlite_resource_server
python3 seed_data.py
python3 test_sqlite_server.py
```

### 3. Test Sample 03 (Advanced Agentic Sampling)
```bash
cd ../03_advanced_agentic_server
python3 test_advanced_server.py
```

### 4. Run the Master Test Suite
```bash
cd ../tests
python3 test_all_servers.py
```

---

## ⚙️ Client Integration (Claude Desktop & Cursor)

To connect the SQLite server to **Claude Desktop**, add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "csetamila-sqlite": {
      "command": "python3",
      "args": [
        "/Users/rajkumar/.openmausbot/workspaces/60d0a078-842c-4727-ae29-d391194b02f9/mcp_masterclass_codebase/02_sqlite_resource_server/server.py"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

---

## 🔒 Enterprise Security & Cardinal Rules

1. **Rule #1 of Stdio MCP**: **NEVER write `print()` to `stdout`!**
   - Any raw print output corrupts the JSON-RPC pipe and crashes the client.
   - Always route log statements to `stderr` (`logging.basicConfig(stream=sys.stderr)`).
2. **Credential Isolation**: Keep API keys and database credentials inside the server environment. The LLM never sees raw credentials.
3. **Filesystem Roots**: Always validate paths against authorized `roots/list` boundaries to prevent directory traversal.
4. **Human-in-the-Loop**: Require explicit confirmation for write operations (`isError` or approval gates).

---

## 🎓 Next in Series
- **Topic 02**: Large Language Models (LLM Architectures, Attention Mechanisms, KV-Caching & Quantization)
