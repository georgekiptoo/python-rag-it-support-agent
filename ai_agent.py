import os
import requests
import time
from groq import Groq
from sentence_transformers import SentenceTransformer
from sentence_transformers.util import cos_sim
from telemetry import measure_response_time, record_response_time, model_metrics



MODEL_PROVIDER = "cloud"

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
print("Embedding model loaded successfully!")

knowledge_base = [
    "HTTP 500 indicates an internal server error. Check application logs.",
    "Database connection errors can cause API requests to fail.",
    "HTTP 401 indicates an authentication problem. Check API credentials.",
    "HTTP 404 means the requested resource could not be found.",
    "If a server is unavailable, check its network connection and service status."
]

document_embeddings = embedding_model.encode(knowledge_base)

def semantic_search(question, top_k=3, threshold=0.60):

    question_embedding = embedding_model.encode(question)

    similarities = cos_sim(question_embedding, document_embeddings)



    top_results = similarities[0].topk(k=min(top_k, len(knowledge_base)))

    retrieved_documents = []

    for score, index in zip(top_results.values, top_results.indices):
        if score.item() >= threshold:
            retrieved_documents.append(knowledge_base[index.item()])

    return retrieved_documents



print("\nDocument embeddings generated!")
print("Shape:", document_embeddings.shape)


def search_documentation(question):
    print("Searching technical documentation...")

    results = []

    stop_words = {"why", "is", "my", "a", "the", "in", "on", "and", "api"}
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

def generate_ai_response(prompt):

    start_time = time.time()

    client = Groq(
        api_key=os.environ.get("GROQ_API_KEY")
    )

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )

    elapsed = measure_response_time(start_time)
    record_response_time("Groq", elapsed)
    print(f"Groq response time: {elapsed:.2f} seconds")

    return response.choices[0].message.content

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

    if "api_status" not in observations:
        return "check_api_status"

    return "finish"

if __name__ == "__main__":

    observations = {}

    question = input("\nEnter your IT support question: ")


    tools = {
        "search_documentation": semantic_search,
        "check_api_status": check_api_status
    }
    allowed_tools = [
        "search_documentation",
        "check_api_status"
    ]

    # Security test
    test_action = "delete_database"

    if test_action not in allowed_tools:
        print("\nSECURITY TEST: Unauthorized tool blocked!")

    # Initialize monitoring counters
    total_tool_calls = 0
    successful_calls = 0
    failed_calls = 0

    max_steps = 5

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
            if action == "search_documentation":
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

        elif action == "check_api_status":
            observations["api_status"] = result

    # Final findings
    print("\nFINAL FINDINGS")
    print(observations)

    # Monitoring report
    print("\n--- AGENT MONITORING REPORT ---")
    print("Total tool calls:", total_tool_calls)
    print("Successful calls:", successful_calls)
    print("Failed calls:", failed_calls)


    def generate_user_response(observations):

        prompt = build_prompt(question, observations["documentation"])
        prompt += f"\nAdditional findings:\n{observations['api_status']}"

        ai_answer = select_model(prompt)

        print("\n--- IT SUPPORT REPORT ---")

        print("\nProblem:")
        print(question)

        print("\nFindings:")
        print(observations["documentation"])
        print(observations["api_status"])

        print("\nAI-generated diagnosis and recommendations:")
        print(ai_answer)

        print("\nPerformance Metrics:")

        for provider, elapsed in model_metrics.items():
            print(f"{provider} response time: {elapsed:.2f} seconds")


    generate_user_response(observations)