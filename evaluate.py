from ai_agent import semantic_search, knowledge_base

# (question, number of the document it should find)
tests = [
    ("My website shows an internal server error. What now?", 0),
    ("Why would my API fail when it cannot reach the database?", 1),
    ("I get a 401 when I call the API.", 2),
    ("The page I asked for is missing.", 3),
    ("I cannot reach my server at all.", 4),
    ("A colleague forgot their password. What do I do first?", 5),
    ("I am logged in but access is forbidden.", 6),
    ("The site is down for maintenance.", 7),
    ("My domain name does not resolve.", 8),
    ("My drive has no free space left.", 9),
    ("How do I unlock my account?", 10),
    ("My screen stays black even though the computer is on.", 11),
    ("My notebook only lasts one hour after charging.", 12),
    ("I get an error when I try to add a new program.", 13),
    ("My messages are stuck in the outbox.", 14),
    ("What should I cook for dinner?", None),
    ("Who won the football match yesterday?", None),
    ("Nothing comes out when I try to print.", 15),
    ("I cannot connect to the company network from home.", 16),
    ("My PC takes forever to open programs.", 17),
    ("My wireless is on but no websites load.", 18),
    ("I received a strange message asking me to click a link.", 19),
    ("What is the capital of France?", None),
    ("How can I learn to play the guitar?", None),
    ("Which phone has the best camera?", None),
]

correct = 0

for question, expected in tests:
    results = semantic_search(question)
    found = knowledge_base.index(results[0]) if results else None

    if found == expected:
        correct += 1
        status = "PASS"
    else:
        status = "FAIL"

    print(f"{status}  expected={expected}  found={found}  {question}")

print(f"\nScore: {correct}/{len(tests)}")

print("\nThreshold  Score")
for threshold in [0.60, 0.50, 0.45, 0.40, 0.35, 0.30]:
    correct = 0
    for question, expected in tests:
        results = semantic_search(question, threshold=threshold)
        found = knowledge_base.index(results[0]) if results else None
        if found == expected:
            correct += 1
    print(f"{threshold:.2f}       {correct}/{len(tests)}")
