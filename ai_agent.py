import os
import asyncio
from mcp_client import call_mcp_tool
import json
import requests
import time
from groq import Groq
from sentence_transformers import SentenceTransformer
from sentence_transformers.util import cos_sim
from telemetry import measure_response_time, record_response_time, model_metrics


tool_definitions = [
    {
        "type": "function",
        "function": {
            "name": "search_documentation",
            "description": "Search IT support documentation using semantic similarity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"}
                },
                "required": ["question"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "keyword_search",
            "description": "Search IT support documentation using keyword matching when semantic search finds no relevant documents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"}
                },
                "required": ["question"],
                "additionalProperties": False
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_api_status",
            "description": "Check whether the Groq API is operational and accessible.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        }
    },

        {
        "type": "function",
        "function": {
            "name": "fetch_external_post",
            "description": "Retrieve a sample post from an external API using its post ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "post_id": {"type": "integer"}
                },
                "required": ["post_id"],
                "additionalProperties": False
            }
        }
    }
]

MODEL_PROVIDER = "cloud"

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
print("Embedding model loaded successfully!")

knowledge_base = [
    "HTTP 500 indicates an internal server error. Check application logs.",
    "Database connection errors can cause API requests to fail.",
    "HTTP 401 indicates an authentication problem. Check API credentials.",
    "HTTP 404 means the requested resource could not be found.",
    "If a server is unavailable, check its network connection and service status.",
    "If a user forgets their password, verify their identity before resetting it.",
    "HTTP 403 means the server understood the request but refuses access. Check user permissions.",
    "HTTP 503 means the service is temporarily unavailable, often because of maintenance or overload.",
    "If a domain name does not resolve, check the DNS settings and test the name with nslookup.",
    "If a disk is full, check free space with df and find large folders with du."
]

document_embeddings = embedding_model.encode(knowledge_base)

def semantic_search(question, top_k=3, threshold=0.50):

    question_embedding = embedding_model.encode(question)

    similarities = cos_sim(question_embedding, document_embeddings)



    top_results = similarities[0].topk(k=min(top_k, len(knowledge_base)))

    retrieved_documents = []

    for score, index in zip(top_results.values, top_results.indices):
        if score.item() >= threshold:
            retrieved_documents.append(knowledge_base[index.item()])

    return retrieved_documents



print("\nDocument embeddings generated!")


def keyword_search(question):
    print("Searching technical documentation...")

    results = []

    stop_words = {"why", "what", "how", "is", "are", "do", "does", "can", "i", "my", "it", "its", "a", "an", "the", "of", "to", "in", "on", "with", "and", "or", "if", "be", "not", "but", "find", "check", "api"}
    question_words = {
        word.strip(".,?!:;").lower()
        for word in question.split()
    }

    question_words -= stop_words

    for document in knowledge_base:
        document_words = {
            word.strip(".,?!:;").lower()
            for word in document.split()
        }

        score = len(question_words & document_words)

        if score > 0:
            results.append((score, document))

    results.sort(key=lambda item: item[0], reverse=True)

    if not results:
        return []

    best_score = results[0][0]

    return [
     document
     for score, document in results
     if score == best_score
]


def build_prompt(question, retrieved_documents):

    context = "\n".join(retrieved_documents)

    prompt = f"""
You are an IT support assistant.

Use the following documentation to answer the question.

Documentation:
{context}

User question:
{question}

Your response must have three sections:

1. Confirmed facts:
   Include only information explicitly supported by the documentation.

2. Unknowns:
   Identify what the documentation cannot confirm.
   Do not assume that two issues have the same cause.

3. Recommended checks:
   Suggest practical troubleshooting steps.
   Clearly label these as recommendations, not confirmed causes.

Never present a possible explanation as an established fact.
"""

    return prompt

def build_agent_prompt(question):

    prompt = f"""
You are an IT support agent.

Investigate the user's question using the available tools.

1. Use search_documentation to find relevant technical documentation.
2. If semantic search finds no relevant documentation, use keyword_search.
3. Use check_api_status when checking Groq API availability is relevant.
4. Never invent investigation results.

User question:
{question}

After investigating, provide a report with three sections:

1. Confirmed facts
2. Unknowns
3. Recommended checks

Rules:
- Under Confirmed facts, include only information explicitly supported by the tool results.
- Do not add causes or details from your own knowledge there.
- Label Recommended checks as suggestions, not confirmed causes.
- Never present a possible explanation as an established fact.

"""

    return prompt

def generate_ai_response(prompt):

    global total_tool_calls, successful_calls, failed_calls

    start_time = time.time()

    client = Groq(
        api_key=os.environ.get("GROQ_API_KEY")
    )

    tool_results = []

    tool_cache = {}

    messages = [
        {"role": "user", "content": prompt}
    ]

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=messages,

        tools=tool_definitions,
        tool_choice="auto",
        temperature=0.3
    )

    elapsed = measure_response_time(start_time)
    record_response_time("Groq", elapsed)
    print(f"Groq response time: {elapsed:.2f} seconds")

    for step in range(5):

        message = response.choices[0].message

        if not message.tool_calls:
            return message.content, tool_results

        messages.append(message.model_dump(exclude_none=True))

        for tool_call in message.tool_calls:
            total_tool_calls += 1

            try:
                tool_name = tool_call.function.name
                cache_key = (tool_name, tool_call.function.arguments)

                if cache_key in tool_cache:
                    result = tool_cache[cache_key]
                    print("Reusing cached result:", tool_name)

                elif tool_name == "keyword_search" and any(r["tool"] == "search_documentation" and r["result"] for r in tool_results):
                    result = "Keyword fallback skipped: semantic search already found relevant documentation."

                else:
                    result = execute_tool_call(tool_call)
                    tool_cache[cache_key] = result

                tool_results.append({
                    "tool": tool_call.function.name,
                    "result": result
                })

                print("Tool called:", tool_call.function.name)
                print("Tool result:", result)
                successful_calls += 1

            except Exception:
                failed_calls += 1
                raise

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            tools=tool_definitions,
            tool_choice="auto",
            temperature=0.3
        )
        message = response.choices[0].message
    if not message.tool_calls:

        return message.content, tool_results

    raise RuntimeError("Agent reached the maximum of 5 tool-calling steps.")


def execute_tool_call(tool_call):


    tool_name = tool_call.function.name

    if tool_name not in allowed_tools:
        raise ValueError(f"Unauthorized tool: {tool_name}")

    if tool_name not in tools and tool_name != "fetch_external_post":
        raise ValueError(f"Unknown tool: {tool_name}")

    arguments = json.loads(tool_call.function.arguments)

    if tool_name == "fetch_external_post":
        post_id = arguments.get("post_id")

        if not isinstance(post_id, int) or isinstance(post_id, bool):
            raise ValueError("A valid integer post_id is required.")

        return asyncio.run(
            call_mcp_tool("fetch_external_post", {"post_id": post_id})
    )

    if tool_name in ["search_documentation", "keyword_search"]:
        question = arguments.get("question")

        if not isinstance(question, str) or not question.strip():
            raise ValueError("A valid question is required.")

        return tools[tool_name](question)

    if arguments:
        raise ValueError("This tool does not accept arguments.")

    return tools[tool_name]()

def generate_local_response(prompt):

    start_time = time.time()

    url = "http://localhost:11434/api/generate"

    data = {
        "model": "qwen2.5:1.5b",
        "prompt": prompt,
        "stream": False
    }

    response = requests.post(url, json=data)

    result = response.json()

    elapsed = measure_response_time(start_time)
    record_response_time("Qwen", elapsed)
    print(f"Qwen response time: {elapsed:.2f} seconds")

    return result["response"]

def select_model(prompt):
    if MODEL_PROVIDER == "local":
        return generate_local_response(prompt)
    elif MODEL_PROVIDER == "cloud":
        return generate_ai_response(prompt)
    else:
        raise ValueError("Invalid model provider")


def check_api_status():
    print("Checking Groq API status...")

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return "Groq API status: API key not configured."

    try:
        response = requests.get(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5
        )

        if response.status_code == 200:
            return "Groq API status: Operational."

        return f"Groq API status: Returned HTTP {response.status_code}."

    except requests.exceptions.RequestException as error:
        return f"Groq API status: Unavailable. Details: {error}"

    
def choose_next_action(observations):

    if "documentation" not in observations:
        return "search_documentation"

    if not observations["documentation"] and "keyword_results" not in observations:
        return "keyword_search"

    if MODEL_PROVIDER == "cloud" and "api_status" not in observations:
        return "check_api_status"

    return "finish"

# Shared agent configuration
tools = {
    "search_documentation": semantic_search,
    "keyword_search": keyword_search,
    "check_api_status": check_api_status,
    "fetch_external_post": None
}

allowed_tools = [
    "search_documentation",
    "keyword_search",
    "check_api_status",
    "fetch_external_post"
]

# Initialize monitoring counters
total_tool_calls = 0
successful_calls = 0
failed_calls = 0

def run_support_agent(question):
    global total_tool_calls, successful_calls, failed_calls

    # Reset monitoring counters for this request
    total_tool_calls = 0
    successful_calls = 0
    failed_calls = 0

    observations = {}
    tool_results = []

    if MODEL_PROVIDER == "cloud":
        prompt = build_agent_prompt(question)
        ai_answer, tool_results = select_model(prompt)
        if not any(item["result"] for item in tool_results if item["tool"] in ("search_documentation", "keyword_search")):
            ai_answer = (
                "I couldn't find this in the IT support documentation. "
                "Please ask an IT-related question or add more details."
            )

    elif MODEL_PROVIDER == "local":
        max_steps = 5

        for step in range(max_steps):
            action = choose_next_action(observations)

            if action == "finish":
                break

            if action not in allowed_tools:
                raise ValueError(f"Unauthorized tool: {action}")

            total_tool_calls += 1

            try:
                if action in ["search_documentation", "keyword_search"]:
                    result = tools[action](question)
                else:
                    result = tools[action]()

                successful_calls += 1

            except Exception:
                failed_calls += 1
                raise

            if action == "search_documentation":
                observations["documentation"] = result

            elif action == "keyword_search":
                observations["keyword_results"] = result

                if result:
                    observations["documentation"] = result

            elif action == "check_api_status":
                observations["api_status"] = result

        retrieved_documents = observations.get("documentation", [])
        api_status = observations.get(
            "api_status", "API status was not checked."
        )

        prompt = build_prompt(question, retrieved_documents)
        prompt += f"\nAdditional findings:\n{api_status}"

        ai_answer = select_model(prompt)

    return {
        "question": question,
        "answer": ai_answer,
        "tool_results": tool_results,
        "observations": observations,
        "metrics": {
            "total_tool_calls": total_tool_calls,
            "successful_calls": successful_calls,
            "failed_calls": failed_calls
        }
    }

if __name__ == "__main__":

    observations = {}

    question = input("\nEnter your IT support question: ")


    max_steps = 5 if MODEL_PROVIDER == "local" else 0

    # Agent execution loop
    for step in range(max_steps):

        action = choose_next_action(observations)

        if action == "finish":
            print("\nInvestigation complete!")
            break

        print("\nAgent action:", action)

        if action not in allowed_tools:
            print("SECURITY ALERT: Unauthorized tool blocked!")
            break

        total_tool_calls += 1

        try:
            if action in ["search_documentation", "keyword_search"]:
                result = tools[action](question)
            else:
                result = tools[action]()
            successful_calls += 1

        except Exception as error:
            failed_calls += 1
            print("Tool execution failed:", error)
            break

        if action == "search_documentation":
           observations["documentation"] = result

        elif action == "keyword_search":
            observations["keyword_results"] = result

            if result:
                observations["documentation"] = result

        elif action == "check_api_status":
            observations["api_status"] = result

    # Final findings
    print("\nFINAL FINDINGS")
    print(observations)

    def generate_user_response(observations):

        if MODEL_PROVIDER == "cloud":
            prompt = build_agent_prompt(question)
        else:
            prompt = build_prompt(question, observations["documentation"])
            prompt += f"\nAdditional findings:\n{observations['api_status']}"

        if MODEL_PROVIDER == "cloud":
            ai_answer, tool_results = select_model(prompt)
        else:
            ai_answer = select_model(prompt)
            tool_results = []

        print("\n--- IT SUPPORT REPORT ---")

        print("\nProblem:")
        print(question)

        if MODEL_PROVIDER == "cloud":
            for item in tool_results:
                print("\nTool:", item["tool"])
                print("Result:", item["result"])
        else:
            print(observations["documentation"])
            print(observations["api_status"])

        print("\nAI-generated diagnosis and recommendations:")
        print(ai_answer)

        print("\nPerformance Metrics:")

        for provider, elapsed in model_metrics.items():
            print(f"{provider} response time: {elapsed:.2f} seconds")


    generate_user_response(observations)

    # Monitoring report
    print("\n--- AGENT MONITORING REPORT ---")
    print("Total tool calls:", total_tool_calls)
    print("Successful calls:", successful_calls)
    print("Failed calls:", failed_calls)
