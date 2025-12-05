# server.py
import os
import pickle
import json
import yaml
import sqlite3
import chromadb

from mcp.server.fastmcp import FastMCP


# -----------------------------------------------------------
# Load project configuration
# -----------------------------------------------------------
CONFIG_PATH = "config/config.yaml"

with open(CONFIG_PATH, "r") as cfg:
    CONFIG = yaml.safe_load(cfg)

PROJECT_NAME = CONFIG["project"]["name"]


# -----------------------------------------------------------
# Create MCP server with project name from config
# -----------------------------------------------------------
mcp = FastMCP(PROJECT_NAME)


TOOLS_FOLDER = "tools"
KNOWLEDGE_FOLDER = "knowledge_base"

# Global knowledge store
KNOWLEDGE_BASE = {}


# -----------------------------------------------------------
# 1️⃣ Auto-load knowledge assets
# -----------------------------------------------------------
def load_knowledge_base():
    global KNOWLEDGE_BASE

    for item in os.listdir(KNOWLEDGE_FOLDER):
        path = os.path.join(KNOWLEDGE_FOLDER, item)

        # 📌 Load ChromaDB
        if os.path.isdir(path) and item.lower() == "chroma":
            chroma_client = chromadb.PersistentClient(path=path)
            KNOWLEDGE_BASE["chroma_client"] = chroma_client

            try:
                KNOWLEDGE_BASE["collections"] = chroma_client.list_collections()
            except:
                KNOWLEDGE_BASE["collections"] = []

            print(f"[Knowledge Base] Loaded ChromaDB from: {path}")
            continue

        # 📌 Load SQLite
        if item.endswith(".db"):
            KNOWLEDGE_BASE[item] = sqlite3.connect(path)
            print(f"[Knowledge Base] Loaded SQLite DB: {item}")
            continue

        # 📌 Load JSON
        if item.endswith(".json"):
            with open(path, "r") as f:
                KNOWLEDGE_BASE[item] = json.load(f)
            print(f"[Knowledge Base] Loaded JSON: {item}")
            continue

        # 📌 Load YAML/YML
        if item.endswith(".yaml") or item.endswith(".yml"):
            with open(path, "r") as f:
                KNOWLEDGE_BASE[item] = yaml.safe_load(f)
            print(f"[Knowledge Base] Loaded YAML: {item}")
            continue

        # 📌 Load Pickles (models, embeddings, indexes)
        if item.endswith(".pkl"):
            with open(path, "rb") as f:
                KNOWLEDGE_BASE[item] = pickle.load(f)
            print(f"[Knowledge Base] Loaded PKL file: {item}")
            continue

        print(f"[Knowledge Base] Skipped unrecognized file: {item}")


# -----------------------------------------------------------
# 2️⃣ Auto-load MCP tools from tools/*.pkl
# -----------------------------------------------------------
def load_tools():
    for file in os.listdir(TOOLS_FOLDER):
        if not file.endswith(".pkl"):
            continue

        tool_path = os.path.join(TOOLS_FOLDER, file)

        with open(tool_path, "rb") as f:
            saved_obj = pickle.load(f)

        tool_type = saved_obj.get("type")
        func = saved_obj.get("func")
        route = saved_obj.get("route")
        name = saved_obj.get("name")

        if func is None or tool_type is None:
            print(f"[Tools] Skipping invalid tool file: {file}")
            continue

        # Inject knowledge base into tool
        try:
            func.KNOWLEDGE_BASE = KNOWLEDGE_BASE
        except:
            pass

        # Register tool
        if tool_type == "tool":
            mcp.tool(name=name)(func)

        elif tool_type == "prompt":
            mcp.prompt(name=name)(func)

        elif tool_type == "resource":
            if route is None:
                print(f"[Tools] Resource {name} missing route → skipped")
                continue
            mcp.resource(route)(func)

        print(f"[Tools] Loaded {tool_type}: {name}")


# -----------------------------------------------------------
# Boot sequence
# -----------------------------------------------------------
print(f"🚀 Starting MCP Server: {PROJECT_NAME}")
load_knowledge_base()
load_tools()

# -----------------------------------------------------------
# Run server
# -----------------------------------------------------------
if __name__ == "__main__":
    mcp.run(transport="stdio")
