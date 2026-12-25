# Python RAG-Based IT Support Assistant

An AI-powered IT support assistant built with Python. It uses Retrieval-Augmented Generation (RAG), LLM tool calling, and automation workflows to investigate IT issues and generate structured troubleshooting recommendations.

The project combines a semantic search system, an AI agent, a REST API, and an n8n automation workflow.

## Features

- **Retrieval-Augmented Generation (RAG):** Semantic search using Sentence Transformers to retrieve relevant IT documentation.
- **Keyword search:** Fallback search when semantic retrieval is insufficient.
- **AI agent:** Uses Groq (GPT-OSS 20B) for tool selection and structured responses.
- **Local LLM support:** Optional Qwen 2.5 model through Ollama.
- **Tool validation:** Allow-listed tools and input validation.
- **Monitoring:** Tracks tool calls, successful and failed operations, and response metrics.
- **REST API:** FastAPI endpoint for receiving IT support questions.
- **API authentication:** Protects the support endpoint using an API key.
- **MCP integration:** Exposes selected agent capabilities through a Model Context Protocol server.
- **Workflow automation:** Connects the support API to n8n Cloud using webhooks.

## Technologies

- Python
- Groq API (GPT-OSS 20B)
- Sentence Transformers (`all-MiniLM-L6-v2`)
- Ollama (Qwen 2.5)
- FastAPI
- Pydantic
- Model Context Protocol (MCP)
- n8n
- Cloudflare Tunnel
- pytest

## Architecture

1. A user submits an IT support question.
2. The agent determines which available tool can help.
3. The RAG system searches the knowledge base using semantic or keyword search.
4. Retrieved information is passed to the language model.
5. The agent generates a structured response containing confirmed facts, unknowns, and recommended checks.
6. Monitoring metrics record tool execution results.

### Automation Workflow

The n8n workflow connects external requests to the Python support agent:

`Webhook → HTTP Request → Respond to Webhook`

- **Webhook:** Receives an IT support question.
- **HTTP Request:** Sends the question to the FastAPI `/support` endpoint with API-key authentication.
- **Respond to Webhook:** Returns the agent's response as JSON.

## Installation

Clone the repository:

```bash
git clone https://github.com/georgekiptoo/python-rag-it-support-agent.git
cd python-rag-it-support-agent
```

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

For the FastAPI application, create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
SUPPORT_API_KEY=your_secure_api_key
```
The FastAPI application loads these variables automatically.
When running `ai_agent.py` directly, export the required variables
in your terminal first.

Do not commit `.env` or expose API keys publicly.

## Usage

### Run the AI agent

```bash
python3 ai_agent.py
```

### Run the tests

```bash
python3 -m pytest -v
```

### Run the FastAPI server

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

API documentation is available at:

`http://localhost:8000/docs`

The support endpoint is:

`POST /support`

Example request:

```json
{
  "question": "What should I check if my server returns HTTP 500?"
}
```

Include the following HTTP header when calling the protected endpoint:

```text
X-API-Key: your_secure_api_key
```

### Use a local language model

Install Ollama, download the model:

```bash
ollama pull qwen2.5:1.5b
```

Set `MODEL_PROVIDER = "local"` in `ai_agent.py` to use the local model instead of Groq.

## n8n Integration

The project includes an n8n Cloud workflow that connects a webhook to the FastAPI support endpoint.

To use the workflow:

1. Publish the n8n workflow.
2. Start the FastAPI server locally.
3. Start a Cloudflare Quick Tunnel pointing to port `8000`.
4. Configure the n8n HTTP Request node with the public tunnel URL and `/support` endpoint.
5. Add the `X-API-Key` header.
6. Pass the incoming webhook question in the JSON request body.

**Development deployment limitation:** Cloudflare Quick Tunnels provide temporary public URLs. The local FastAPI server and tunnel must remain running. If the tunnel restarts and generates a new URL, update the n8n HTTP Request node.

## Security

- API requests require a valid API key.
- API keys are loaded from environment variables.
- Sensitive configuration is kept in `.env`.
- The `.gitignore` file excludes environment and local system files.
- Agent tools are restricted through an allow-list.

## Current Limitations

- The knowledge base is relatively small.
- The API currently depends on a locally running Python server.
- Cloudflare Quick Tunnel URLs are temporary.
- The project does not yet use a dedicated vector database.
- Agent responses may include general troubleshooting suggestions beyond the retrieved documentation.

## Future Improvements

- Deploy the API to a permanent cloud hosting environment.
- Integrate a vector database.
- Expand the IT support knowledge base.
- Add automated response evaluation.
- Improve monitoring and error handling.

## Author

George Kiptoo