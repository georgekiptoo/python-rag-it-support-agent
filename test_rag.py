from ai_agent import semantic_search


def test_http_401_search():
    results = semantic_search("Why am I getting HTTP 401?")
    assert "authentication problem" in results[0].lower()


def test_http_404_search():
    results = semantic_search("What does HTTP 404 mean?")
    assert "could not be found" in results[0].lower()


def test_http_500_search():
    results = semantic_search("Why is my API returning HTTP 500?")
    assert "internal server error" in results[0].lower()

def test_unrelated_question_returns_no_results():
    results = semantic_search("How do I bake a chocolate cake?")
    assert results == []

def test_no_documents_gives_fixed_answer(monkeypatch):
    import ai_agent

    def fake_model(prompt):
        return "Here is a dinner recipe.", [{"tool": "search_documentation", "result": []}]

    monkeypatch.setattr(ai_agent, "MODEL_PROVIDER", "cloud")
    monkeypatch.setattr(ai_agent, "select_model", fake_model)

    response = ai_agent.run_support_agent("What should I cook for dinner?")

    assert response["answer"].startswith("I couldn't find this")

def test_keyword_search_ignores_common_words():
    from ai_agent import keyword_search

    assert keyword_search("What is the capital of France?") == []


def test_answer_includes_sources(monkeypatch):
    import ai_agent

    document = "HTTP 503 means the service is temporarily unavailable."

    def fake_model(prompt):
        return "Check the server load.", [
            {"tool": "search_documentation", "result": [document]},
        ]

    monkeypatch.setattr(ai_agent, "MODEL_PROVIDER", "cloud")
    monkeypatch.setattr(ai_agent, "select_model", fake_model)

    response = ai_agent.run_support_agent("What should I check for HTTP 503?")

    assert response["sources"] == [document]
