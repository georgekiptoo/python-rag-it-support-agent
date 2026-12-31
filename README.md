# Python RAG-Based IT Support Assistant

An AI-powered IT support assistant built with Python. It uses Retrieval-Augmented Generation (RAG), LLM tool calling, and automation workflows to investigate IT issues and generate structured troubleshooting recommendations.

The project combines a semantic search system, an AI agent, a REST API, and an n8n automation workflow.

## Why This Project

Support staff lose time searching documents for the same problems. This assistant searches IT documentation and suggests what to check next, keeping confirmed facts separate from unknowns.

## How It Fits Together

```mermaid
flowchart LR
    U[User question] --> N[n8n webhook]
    N --> A[FastAPI /support]
    A --> G[AI agent with Groq]
    G --> T[Documentation search tools]
    T --> G
    G --> R[Structured answer]
```

## Demo

Real response from the agent.

**Question:** What should I check if my server returns HTTP 503?

**Investigation Report – HTTP 503 Response**

| Section | Content |
|---------|---------|
| **Confirmed facts** | • “HTTP 503 means the service is temporarily unavailable, often because of maintenance or overload.” (Source: IT support documentation search) |
| **Unknowns** | • The specific cause of the 503 on the user’s server (e.g., resource exhaustion, scheduled maintenance, mis-configuration, upstream dependency failure). |
| **Recommended checks** | 1. **Review server logs** for error messages or stack traces that occurred just before the 503 responses. <br>2. **Check resource utilization** (CPU, memory, disk I/O, network) to see if the server is overloaded. <br>3. **Verify scheduled maintenance windows** or automated tasks that might temporarily disable the service. <br>4. **Inspect load-balancer or reverse-proxy health checks** to ensure backend instances are healthy. <br>5. **Confirm upstream dependencies** (databases, external APIs) are reachable and not returning errors. <br>6. **Examine configuration files** for any recent changes that could trigger a 503 (e.g., rate-limiting, timeout settings). <br>7. **Test the service manually** (curl, Postman) to reproduce the error and capture response headers for further clues. |

*All facts are directly supported by the documentation search. The recommended checks are suggestions based on common causes of HTTP 503 responses.*

**Tool used:** `search_documentation` (1 call, 1 successful)

## Features

- **Retrieval-Augmented Generation (RAG):** Semantic search using Sentence Transformers to retrieve relevant IT documentation.
- **Keyword search:** Fallback search when semantic retrieval is insufficient.
- **AI agent:** Uses Groq (GPT-OSS 20B) for tool selection and structured responses.
- **Local LLM support:** Optional Qwen 2.5 model through Ollama.
- **No-answer reply:** If the documentation search finds nothing, the agent returns a fixed message instead of the model's answer.
- **Sources:** Each response lists the documents the search found.
- **Tool validation:** Allow-listed tools and input validation.
- **Monitoring:** Tracks tool calls, successful and failed operations, and response metrics.
- **REST API:** FastAPI endpoint for receiving IT support questions.
- **API authentication:** Protects the support endpoint using an API key.
- **Error handling:** Returns a clear message when the Groq limit is reached or the service is unavailable.
- **MCP integration:** Exposes documentation search and a GitHub status check through a Model Context Protocol server.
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
| Document search and no-answer reply (7 tests) | `test_rag.py` | Finds the right document for HTTP 401, 404 and 500, returns nothing for an unrelated question, and gives a fixed reply when no document is found |
| API key and input validation (4 tests) | `test_api.py` | A wrong API key returns `401`; an empty or spaces-only question returns `422` |

## Search Evaluation

`evaluate.py` checks whether the semantic search finds the right document for 15 IT questions and returns nothing for 5 unrelated ones.

| Similarity threshold | Score |
|---|---|
| 0.60 | 11/20 |
| 0.50 (current) | 16/20 |
| 0.40 | 18/20 |

The threshold is kept at 0.50 as the stricter setting, although 0.40 scored higher on these questions. The test set is small and was also used to choose the threshold, so a separate test set is still needed.

Run it with `python3 evaluate.py`.

## Automation Workflow

The n8n workflow connects external requests to the Python support agent:

`Webhook → If → HTTP Request → Respond to Webhook`

![n8n workflow with an empty-question check](docs/n8n-workflow.png)

- **Webhook:** Receives an IT support question.
- **If:** Checks whether the question is empty. If it is, the workflow returns `400` with `Question is required`, without calling the API.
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
The FastAPI application and `ai_agent.py` load these variables automatically.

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

The workflow starts with a Webhook and checks the input before calling the API:

`Webhook → If → HTTP Request → Respond to Webhook`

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

### 2. If Node

Checks the question before the API is called.

| Setting | Value |
|---|---|
| Condition | `{{ $json.body.question }}` is equal to an empty value |
| True branch | Respond to Webhook node: JSON `{"error": "Question is required"}`, response code `400` |
| False branch | HTTP Request node |

### 3. HTTP Request Node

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

### 4. Respond to Webhook Node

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

## Problems and Solutions

| Problem I had | How I solved it |
|---|---|
| My agent answered questions that had nothing to do with IT, like cooking. | I made the code return a fixed reply when no documentation is found. |
| My backup search matched small words like "of", so it found the wrong documents. | I added more words to ignore and wrote a test for it. |
| A system status message could stop my fixed reply from showing. | Now only the document searches and the GitHub status check count. |
| I had the same agent code twice, for the terminal and for the API. | I made the terminal program use the same function as the API. |
| When Groq failed, I only saw a general error message. | The API now gives a clear message for rate limits and other Groq errors. |
| I could easily forget to run my tests. | I added GitHub Actions, which runs them on every pull request. |

## Future Improvements

- Deploy the API to a permanent cloud hosting environment.
- Integrate a vector database.
- Expand the IT support knowledge base.
- Extend the evaluation to check the answers, not only the search.
- Improve monitoring and error handling.

## Author

George Kiptoo
