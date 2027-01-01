# Python RAG-Based IT Support Assistant

[![Tests](https://github.com/georgekiptoo/python-rag-it-support-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/georgekiptoo/python-rag-it-support-agent/actions/workflows/tests.yml)

An AI-powered IT support assistant built with Python. It searches a small set of IT documents, lets an AI agent choose which tools to use, and returns a troubleshooting report with the sources it found. It can be used from the terminal, through a REST API, or through an n8n workflow.

## Why This Project

Support staff lose time searching documents for the same problems. This assistant searches IT documentation and suggests what to check next, keeping confirmed facts separate from unknowns.

## How It Works

```mermaid
flowchart LR
    U[User question] --> N[n8n webhook]
    N --> A[FastAPI /support]
    A --> G[AI agent with Groq]
    G <--> T[Search and status tools]
    G --> C{Anything found?}
    C -- Yes --> R[Report with sources]
    C -- No --> F[Fixed reply]
```

1. A user asks an IT support question.
2. The agent chooses a tool.
3. Semantic search looks for matching documents. Keyword search is the backup.
4. The model writes a report with confirmed facts, unknowns and recommended checks.
5. If the searches and the GitHub status check return nothing, the code replaces the report with a fixed reply.

## Demo

Real response from the agent.

**Question:** What should I check if my server returns HTTP 503?

**Investigation Report – HTTP 503 Response**

| Section | Content |
|---------|---------|
| **Confirmed facts** | • The HTTP 503 status code indicates that the service is *temporarily unavailable*. <br>• Common reasons cited in documentation are *maintenance* or *overload* of the server. |
| **Unknowns** | • The specific cause of the 503 on the user’s server (e.g., resource limits, application errors, infrastructure issues). <br>• Whether the server is currently undergoing planned maintenance or experiencing an unplanned outage. <br>• The exact configuration or environment of the server (e.g., load balancer, reverse proxy, application server). |
| **Recommended checks** | 1. **Verify maintenance windows** – Confirm if any scheduled downtime or deployments are in progress. <br>2. **Inspect server load and resource usage** – Check CPU, memory, disk I/O, and network metrics for signs of overload. <br>3. **Review application and system logs** – Look for errors, timeouts, or crashes that could trigger a 503. <br>4. **Check reverse-proxy or load-balancer health checks** – Ensure backend instances are healthy and correctly registered. <br>5. **Validate configuration of any rate-limiting or throttling mechanisms** – Ensure they are not mistakenly rejecting requests. <br>6. **Confirm DNS and network connectivity** – Rule out routing or DNS resolution issues that might cause the server to appear unavailable. <br>7. **Test the service from multiple client locations** – Determine if the issue is global or isolated to a specific region. |

*All facts presented above are directly supported by the documentation search result. The recommended checks are suggestions based on common troubleshooting steps for HTTP 503 responses.*

**Sources:** HTTP 503 means the service is temporarily unavailable, often because of maintenance or overload.

**Tool used:** `search_documentation` (1 call, 1 successful)

An unrelated question, such as *Which phone has the best camera?*, gets this reply:

> I couldn't find this in the IT support documentation. Please ask an IT-related question or add more details.

## Features

- **Semantic search:** Sentence Transformers finds relevant documents among 20 IT topics.
- **Keyword search:** Backup search when semantic search finds nothing.
- **AI agent:** Groq (GPT-OSS 20B) chooses tools and writes the report.
- **Agent tools:** Documentation search, keyword search, Groq API status and GitHub status.
- **No-answer reply:** A fixed message when nothing is found.
- **Sources:** Each response lists the documents the search found.
- **Tool safety:** Allow-listed tools and input validation.
- **REST API:** FastAPI endpoint protected by an API key.
- **Error handling:** Clear messages for the Groq limit and other Groq errors.
- **Monitoring:** Counts tool calls, successes and failures.
- **MCP integration:** A Model Context Protocol server with documentation search and a GitHub status check.
- **Workflow automation:** An n8n Cloud workflow that calls the API.
- **Local model (optional):** Qwen 2.5 through Ollama. In this mode there is no fixed reply and the sources list is empty.

## Technologies

Python, Groq API, Sentence Transformers (`all-MiniLM-L6-v2`), FastAPI, Pydantic, Model Context Protocol, pytest, GitHub Actions, Docker, n8n, Cloudflare Tunnel, Ollama.

## Automated Tests

GitHub Actions runs the tests on every pull request and every push to `main`.

| Area tested | Test file | What it checks |
|---|---|---|
| Search, fixed reply and sources (7 tests) | `test_rag.py` | Finds the right document for HTTP 401, 404 and 500, returns nothing for unrelated questions, gives the fixed reply when nothing is found, and lists sources |
| API (4 tests) | `test_api.py` | A wrong API key returns `401`, an empty or spaces-only question returns `422`, and the Groq limit returns `429` |

## Search Evaluation

`evaluate.py` checks whether the semantic search finds the right document for 20 IT questions and returns nothing for 5 unrelated ones.

| Similarity threshold | Score |
|---|---|
| 0.60 | 12/25 |
| 0.50 (current) | 19/25 |
| 0.40 | 23/25 |

The threshold is kept at 0.50 as the stricter setting, although 0.40 scored higher on these questions. The test set is small and was also used to choose the threshold, so a separate test set is still needed.

Run it with `python3 evaluate.py`.

## Installation

Tested with Python 3.14.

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

## n8n Workflow

`Webhook → If → HTTP Request → Respond to Webhook`

![n8n workflow with an empty-question check](docs/n8n-workflow.png)

| Node | What it does | Main settings |
|---|---|---|
| Webhook | Receives the question | `POST`, path `it-support`, respond using the Respond to Webhook node, Header Auth (`X-Webhook-Key`) |
| If | Stops empty questions | If `{{ $json.body.question }}` is empty, respond `400` with `{"error": "Question is required"}` |
| HTTP Request | Calls the API | `POST https://YOUR-CLOUDFLARE-URL/support`, header `X-API-Key: YOUR_SUPPORT_API_KEY` |
| Respond to Webhook | Returns the result | Respond with JSON `{{ $json }}` |

The HTTP Request body is JSON, set in **Expression** mode:

```text
{{ JSON.stringify({ question: $json.body.question }) }}
```

The response contains `question`, `answer`, `sources`, `tool_results`, `observations` and `metrics`.

### Run it

Start the API, then start a tunnel in a second terminal:

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

```bash
cloudflared tunnel --url http://localhost:8000
```

Put the tunnel URL, followed by `/support`, in the HTTP Request node and publish the workflow. Test it with:

```bash
curl -X POST "https://YOUR-N8N-DOMAIN/webhook/it-support" \
-H "Content-Type: application/json" \
-H "X-Webhook-Key: YOUR_WEBHOOK_PASSWORD" \
-d '{"question":"What should I check if my server returns HTTP 500?"}'
```

## Security

- The `/support` endpoint requires a valid API key.
- Keys are loaded from environment variables, and `.env` is excluded from Git and Docker.
- The agent can only call allow-listed tools.
- The n8n webhook requires a password in the `X-Webhook-Key` header.

## Current Limitations

- The knowledge base is small (20 short documents).
- Keyword search matches single words, so an unrelated question can still match by chance.
- The model's recommended checks can go beyond the documents.
- The API and tunnel run on a local machine, and Quick Tunnel URLs change after a restart.
- There is no vector database.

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

- Deploy the API to permanent cloud hosting.
- Save questions and answers in a database.
- Add a vector database and more documents.
- Evaluate the answers, not only the search.

## Author

George Kiptoo
