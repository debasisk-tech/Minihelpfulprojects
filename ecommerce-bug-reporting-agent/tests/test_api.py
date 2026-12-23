"""Unit tests for FastAPI backend routes."""
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from src.api.main import app
from src.rag.semantic_search import BugSearchMatch


def test_health_endpoint():
    mock_searcher = MagicMock()
    mock_searcher.vector_store.count.return_value = 300
    with patch("src.api.routes.get_searcher", return_value=mock_searcher):
        client = TestClient(app)
        resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["indexed_bugs"] == 300


def test_search_bugs_returns_matches_and_recommend_new_ticket_flag():
    mock_searcher = MagicMock()
    mock_searcher.search.return_value = [
        BugSearchMatch(
            issue_key="MYNTRASYN-1",
            summary="Login redirect",
            status="Done",
            priority="High",
            similarity_score=0.65,
            is_resolved=True,
            root_cause_analysis="Stale cache",
            resolution_details="Invalidate cache",
        )
    ]
    with patch("src.api.routes.get_searcher", return_value=mock_searcher):
        client = TestClient(app)
        resp = client.post("/api/bugs/search", json={"description": "login redirect loop", "min_similarity": 0.35})
    assert resp.status_code == 200
    data = resp.json()
    assert data["relevant_found"] is True
    assert data["recommend_new_ticket"] is False
    assert len(data["matches"]) == 1

    # Low similarity triggers recommend_new_ticket=True
    mock_searcher.search.return_value = [
        BugSearchMatch(
            issue_key="MYNTRASYN-2",
            summary="Unrelated",
            status="To Do",
            priority="Low",
            similarity_score=0.12,
            is_resolved=False,
        )
    ]
    with patch("src.api.routes.get_searcher", return_value=mock_searcher):
        client = TestClient(app)
        resp2 = client.post("/api/bugs/search", json={"description": "completely new issue", "min_similarity": 0.35})
    assert resp2.status_code == 200
    assert resp2.json()["recommend_new_ticket"] is True


def test_optional_backend_api_key_middleware(monkeypatch):
    monkeypatch.setenv("BACKEND_API_KEY", "secret-portfolio-key")
    client = TestClient(app)

    # /health stays open
    mock_searcher = MagicMock()
    mock_searcher.vector_store.count.return_value = 300
    with patch("src.api.routes.get_searcher", return_value=mock_searcher):
        assert client.get("/health").status_code == 200

    # Protected route rejects missing/wrong key
    assert client.post("/api/bugs/search", json={"description": "login error"}).status_code == 401
    with patch("src.api.routes.get_searcher", return_value=mock_searcher):
        mock_searcher.search.return_value = []
        ok = client.post(
            "/api/bugs/search",
            json={"description": "login error"},
            headers={"X-API-Key": "secret-portfolio-key"},
        )
    assert ok.status_code == 200
