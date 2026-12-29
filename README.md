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
- Docker

## Architecture

1. A user submits an IT support question.
2. The agent determines which available tool can help.
3. The RAG system searches the knowledge base using semantic or keyword search.
4. Retrieved information is passed to the language model.
5. The agent generates a structured response containing confirmed facts, unknowns, and recommended checks.
6. Monitoring metrics record tool execution results.

## Automated Tests

| Area tested | Test file | What it checks |
|---|---|---|
| Document search (4 tests) | `test_rag.py` | Finds the right document for HTTP 401, 404 and 500, and returns nothing for an unrelated question |
| API key and input validation (3 tests) | `test_api.py` | A wrong API key returns `401`; an empty or spaces-only question returns `422` |

## Automation Workflow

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

## Run with Docker

Requirements: Docker Desktop, and a `.env` file with `GROQ_API_KEY` and `SUPPORT_API_KEY`.

Build the image:

```bash
docker build -t it-support-agent .
```

Start the container:

```bash
docker run -d --name it-support-container -p 8000:8000 --env-file .env it-support-agent
```

The embedding model loads at startup, so wait until the log shows `Application startup complete`:

```bash
docker logs -f it-support-container
```

For development with auto-reload:

```bash
docker run -d --name it-support-container -p 8000:8000 --env-file .env -v "$(pwd)":/app it-support-agent uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

Use only one of the two `docker run` commands. To switch, first run `docker rm -f it-support-container`.

Run the tests:

```bash
docker exec it-support-container python -m pytest -v
```

## n8n Integration

The project includes a published n8n Cloud workflow that connects external support requests to the Python FastAPI application.

### Workflow Architecture

The workflow contains three nodes:

`Webhook → HTTP Request → Respond to Webhook`

### 1. Webhook Node

Receives incoming IT support questions.

| Setting | Value |
|---|---|
| HTTP Method | `POST` |
| Path | `it-support` |
| Authentication | `None` |
| Respond | `Using Respond to Webhook Node` |

The production webhook URL follows this format:

```text
https://YOUR-N8N-DOMAIN/webhook/it-support
```

The test URL uses:

```text
https://YOUR-N8N-DOMAIN/webhook-test/it-support
```

Use the production URL when the workflow is published.

### 2. HTTP Request Node

Forwards the incoming question to the FastAPI application.

| Setting | Value |
|---|---|
| Method | `POST` |
| URL | `https://YOUR-CLOUDFLARE-URL/support` |
| Authentication | `None` |
| Send Headers | Enabled |
| Send Body | Enabled |
| Body Content Type | `JSON` |
| Specify Body | `Using JSON` |

**HTTP Header**

```text
X-API-Key: YOUR_SUPPORT_API_KEY
```

The API key must match the `SUPPORT_API_KEY` value configured in the Python application's `.env` file.

**JSON Request Body**

Set the JSON field to **Expression** mode and enter:

```text
{{ JSON.stringify({ question: $json.body.question }) }}
```

The expression retrieves the question from the incoming Webhook request and forwards it to FastAPI.

### 3. Respond to Webhook Node

Returns the Python agent's response to the original HTTP request.

| Setting | Value |
|---|---|
| Respond With | `JSON` |
| Response Body | `{{ $json }}` |

This returns the JSON output received from the HTTP Request node, including:

- `question`
- `answer`
- `tool_results`
- `observations`
- `metrics`

### Running the Integration Locally

The FastAPI application and Cloudflare tunnel must both be running.

**Start FastAPI:**

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

**Start Cloudflare Quick Tunnel in another terminal:**

```bash
cloudflared tunnel --url http://localhost:8000
```

Cloudflare generates a public HTTPS URL. Use that URL followed by `/support` in the n8n HTTP Request node.

### Testing the Production Webhook

After publishing the n8n workflow, test it with:

```bash
curl -X POST "https://YOUR-N8N-DOMAIN/webhook/it-support" \
-H "Content-Type: application/json" \
-d '{"question":"What should I check if my server returns HTTP 500?"}'
```

A successful request returns HTTP `200` with the agent's JSON response.

### Deployment Limitations

- FastAPI currently runs locally on the development machine.
- The machine must remain running with the FastAPI server and Cloudflare tunnel active.
- Cloudflare Quick Tunnel URLs are temporary and can change after restarting the tunnel.
- If the tunnel URL changes, update the HTTP Request node in n8n and publish the workflow again.
- The n8n production webhook URL remains available while the workflow is published.

A permanent cloud deployment would remove the dependency on a locally running machine and temporary tunnel URLs.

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
