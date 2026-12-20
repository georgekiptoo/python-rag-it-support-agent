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