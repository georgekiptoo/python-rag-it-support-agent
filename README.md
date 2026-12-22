# Python RAG-Based IT Support Assistant

An AI-powered IT support assistant built with Python and Groq.
It uses Retrieval-Augmented Generation (RAG) and agent workflows
to investigate API errors and generate troubleshooting recommendations.

## Features

- Semantic search with Sentence Transformers (top-k results, similarity threshold)
- Keyword search as a fallback tool
- LLM tool calling with Groq (GPT-OSS 20B), limited to 5 steps
- Groq API status check
- Tool allow-list and input validation
- Tool call monitoring and response time metrics
- Optional local model (Qwen 2.5 through Ollama)

## Technologies

- Python
- Groq API (GPT-OSS 20B)
- Sentence Transformers (all-MiniLM-L6-v2)
- Ollama (Qwen 2.5, optional)
- pytest

## How It Works

1. The user enters an IT support question.
2. The model decides which tool to use: documentation search, keyword search or API status.
3. The application checks that the tool is allowed and runs it.
4. The result goes back to the model, which can request another tool.
5. The model writes a report: confirmed facts, unknowns and recommended checks.

## Installation

Install dependencies:

    python3 -m pip install -r requirements.txt

Set your Groq API key:

    export GROQ_API_KEY="your_api_key"

Run the application:

    python3 ai_agent.py

Run the tests:

    python3 -m pytest

To use the local model, install Ollama, run `ollama pull qwen2.5:1.5b`,
and set `MODEL_PROVIDER = "local"` in `ai_agent.py`.

## Future Improvements

- Vector database integration
- Larger knowledge base
- Improved error handling
- Response evaluation

## Author

George Kiptoo