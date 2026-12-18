# Python RAG-Based IT Support Assistant

An AI-powered IT support assistant built with Python and Groq.
It uses Retrieval-Augmented Generation (RAG) and agent workflows
to investigate API errors and generate troubleshooting recommendations.

## Features

- Keyword-based document retrieval
- Prompt augmentation using retrieved documentation
- Groq LLM integration (GPT-OSS 20B)
- Automated API status investigation
- Tool authorization and security checks
- Agent execution monitoring

## Technologies

- Python
- Groq API
- GPT-OSS 20B
- Retrieval-Augmented Generation (RAG)
- AI Agents

## How It Works

1. User submits a technical question.
2. The application searches its knowledge base.
3. Relevant documentation is added to the AI prompt.
4. The LLM generates an initial response.
5. The agent checks API status.
6. The LLM generates a more complete diagnosis using both findings.

## Installation

Install dependencies:

    python3 -m pip install -r requirements.txt

Set your Groq API key:

    export GROQ_API_KEY="your_api_key"

Run the application:

    python3 ai_agent.py

## Future Improvements

- Embedding-based semantic search
- Vector database integration
- Dynamic user questions
- Improved error handling
- Response evaluation

## Author

George Kiptoo