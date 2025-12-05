# agent.py
import yaml
from smolagents import ToolCallingAgent, ToolCollection, LiteLLMModel
from mcp import StdioServerParameters

# ---------------------------------------------------------
# Load configuration
# ---------------------------------------------------------
CONFIG_PATH = "config/config.yaml"

with open(CONFIG_PATH, "r") as f:
    CONFIG = yaml.safe_load(f)

llm_cfg = CONFIG["llm"]
provider   = llm_cfg["provider"]
model_id   = llm_cfg["model_id"]
api_key    = llm_cfg.get("api_key")
temperature = llm_cfg.get("temperature", 0.2)
max_tokens  = llm_cfg.get("max_tokens", 2048)


# ---------------------------------------------------------
# Select LLM provider dynamically
# ---------------------------------------------------------
def load_llm_model():

    # ---- 1. OLLAMA (local) ----
    if provider.lower() == "ollama":
        return LiteLLMModel(
            model_id=f"ollama_chat/{model_id}",
            num_ctx=max_tokens,
            temperature=temperature
        )

    # ---- 2. OPENAI API ----
    if provider.lower() == "openai":
        return LiteLLMModel(
            model_id=f"openai/{model_id}",
            api_key=api_key,
            num_ctx=max_tokens,
            temperature=temperature
        )

    # ---- 3. GOOGLE GEMINI API ----
    if provider.lower() == "gemini":
        return LiteLLMModel(
            model_id=f"gemini/{model_id}",
            api_key=api_key,
            num_ctx=max_tokens,
            temperature=temperature
        )

    raise ValueError(f"❌ Unknown LLM provider in config: {provider}")


# Load LLM based on config
model = load_llm_model()


# ---------------------------------------------------------
# Start MCP server + attach tools
# ---------------------------------------------------------
server_parameters = StdioServerParameters(
    command="uv",
    args=["run", "server.py"]
)

with ToolCollection.from_mcp(server_parameters, trust_remote_code=True) as tool_collection:
    agent = ToolCallingAgent(
        tools=tool_collection.tools,
        model=model
    )
    print("🚀 Agent Ready! Running query...")
    print(agent.run("Give me the price of Data Science with Python Course"))
