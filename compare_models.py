import time

from ai_agent import (
    semantic_search,
    build_prompt,
    generate_local_response,
    generate_ai_response
)
question = "Why is my API returning HTTP 401?"

# Retrieve documentation once
documents = semantic_search(question)

# Build one shared prompt
prompt = build_prompt(question, documents)

# Test Qwen
print("\n--- QWEN (LOCAL) ---")

start = time.perf_counter()
qwen_answer = generate_local_response(prompt)
qwen_time = time.perf_counter() - start

print(qwen_answer)
print(f"Response time: {qwen_time:.2f} seconds")

# Test Groq
print("\n--- GROQ (CLOUD) ---")

start = time.perf_counter()
groq_answer, _ = generate_ai_response(prompt)
groq_time = time.perf_counter() - start

print(groq_answer)
print(f"Response time: {groq_time:.2f} seconds")
