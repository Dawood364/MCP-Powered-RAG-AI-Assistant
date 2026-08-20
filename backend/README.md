# MCP Server Backend

This project contains a starter FastAPI backend scaffold for an MCP-based application.

## Structure

- app/main.py: FastAPI entry point
- app/api/: API routes and dependencies
- app/core/: core configuration and security helpers
- app/agent/: agent orchestration modules
- app/mcp/: MCP client and registry modules
- app/servers/: server-specific placeholders
- app/services/, app/models/, app/schemas/: business logic and data models
- app/tests/: test placeholders

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
how to run 
python -m uvicorn app.main:app --reload     