"""Unit tests for the AI Bug Triaging Engine across Categories A, B, and C."""
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from src.agent.bug_triage_agent import BugTriageAgent
from src.agent.issue_classifier import TriageCategory
from src.api.main import app
from src.rag.semantic_search import BugSearchMatch, SemanticBugSearch


def _mock_groq(extract_json: str, explanation: str):
    client = MagicMock()
    r1 = MagicMock()
    r1.choices = [MagicMock(message=MagicMock(content=extract_json))]
    r2 = MagicMock()
    r2.choices = [MagicMock(message=MagicMock(content=explanation))]
    client.chat.completions.create.side_effect = [r1, r2]
    return client


def _mock_searcher(matches: list[BugSearchMatch]) -> MagicMock:
    mock_searcher = MagicMock(spec=SemanticBugSearch)

    def _search(query: str, scope: str = "all", top_k: int = 5):
        if scope == "resolved":
            return [m for m in matches if m.is_resolved][:top_k]
        if scope == "unresolved":
            return [m for m in matches if not m.is_resolved][:top_k]
        return matches[:top_k]

    mock_searcher.search.side_effect = _search
    return mock_searcher


def test_triage_category_a_existing_resolved_bug():
    mock_searcher = _mock_searcher([
        BugSearchMatch(
            issue_key="MYNTRASYN-73",
            summary="Login redirect loop after sign-in",
            status="Done",
            priority="High",
            similarity_score=0.72,
            is_resolved=True,
            root_cause_analysis="Expired token in auth cache",
            resolution_details="Invalidate cache and retry refresh",
            workaround="Clear browser cache",
        ),
        BugSearchMatch(
            issue_key="MYNTRASYN-25",
            summary="Login redirect case 25",
            status="Done",
            priority="High",
            similarity_score=0.68,
            is_resolved=True,
            root_cause_analysis="Expired token in auth cache",
            resolution_details="Invalidate cache",
        ),
    ])
    groq = _mock_groq(
        '{"functional_area":"Login & Authentication","problem_category":"Session","expected_behavior":"Stay signed in","actual_behavior":"Redirected","keywords":["login","redirect"],"possible_severity":"High"}',
        "Your issue matches resolved ticket MYNTRASYN-73 (also related to MYNTRASYN-25).",
    )

    res = BugTriageAgent(searcher=mock_searcher, groq_client=groq).triage("Redirected to login after sign in")
    assert res.category == TriageCategory.EXISTING_RESOLVED_BUG
    assert res.recommendation.primary_issue_key == "MYNTRASYN-73"
    assert res.recommendation.root_cause_analysis == "Expired token in auth cache"
    assert res.recommendation.resolution_details == "Invalidate cache and retry refresh"
    assert "MYNTRASYN-73" in res.recommendation.referenced_tickets
    assert "MYNTRASYN-25" in res.recommendation.referenced_tickets
    assert res.recommendation.offer_new_bug_report is False


def test_triage_category_b_existing_unresolved_bug_never_invents_rca():
    mock_searcher = _mock_searcher([
        BugSearchMatch(
            issue_key="MYNTRASYN-236",
            summary="Wishlist items reappear after refresh",
            status="To Do",
            priority="Low",
            similarity_score=0.64,
            is_resolved=False,
            root_cause_analysis=None,
            resolution_details=None,
            workaround="Capture HAR logs",
        )
    ])
    groq = _mock_groq(
        '{"functional_area":"Wishlist","problem_category":"State Sync","expected_behavior":"Stay removed","actual_behavior":"Reappears","keywords":["wishlist","refresh"],"possible_severity":"Medium"}',
        "This issue is already reported under MYNTRASYN-236 (To Do) and is under investigation.",
    )

    res = BugTriageAgent(searcher=mock_searcher, groq_client=groq).triage("Wishlist items reappear")
    assert res.category == TriageCategory.EXISTING_UNRESOLVED_BUG
    assert res.recommendation.primary_issue_key == "MYNTRASYN-236"
    assert res.recommendation.current_status == "To Do"
    assert res.recommendation.root_cause_analysis is None
    assert res.recommendation.resolution_details is None
    assert res.recommendation.offer_new_bug_report is False


def test_triage_category_c_new_or_unmatched_bug():
    mock_searcher = _mock_searcher([
        BugSearchMatch(
            issue_key="MYNTRASYN-99",
            summary="Unrelated UI alignment",
            status="Done",
            priority="Low",
            similarity_score=0.18,
            is_resolved=True,
        )
    ])
    groq = _mock_groq(
        '{"functional_area":"AR Try-On","problem_category":"Camera Crash","expected_behavior":"Open camera","actual_behavior":"App freezes","keywords":["AR","camera"],"possible_severity":"High"}',
        "Unused",
    )

    res = BugTriageAgent(searcher=mock_searcher, groq_client=groq).triage(
        "AR virtual try-on freezes camera on iOS 19",
        resolved_threshold=0.45,
        unresolved_threshold=0.45,
    )
    assert res.category == TriageCategory.NEW_OR_UNMATCHED_BUG
    assert res.recommendation.primary_issue_key is None
    assert res.recommendation.offer_new_bug_report is True


def test_api_triage_endpoint_returns_structured_json():
    mock_agent = MagicMock(spec=BugTriageAgent)
    mock_agent.triage.return_value = BugTriageAgent(
        searcher=MagicMock(search=MagicMock(return_value=[])),
        groq_client=None,
    ).triage("Brand new AR bug")

    with patch("src.api.routes.get_triage_agent", return_value=mock_agent):
        client = TestClient(app)
        resp = client.post("/api/bugs/triage", json={"description": "Brand new AR bug"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == TriageCategory.NEW_OR_UNMATCHED_BUG.value
    assert data["recommendation"]["offer_new_bug_report"] is True


def test_triage_downgrades_unrelated_vector_hit_via_llm():
    mock_searcher = _mock_searcher([
        BugSearchMatch(
            issue_key="MYNTRASYN-81",
            summary="Order-details caching issue",
            status="Done",
            priority="Medium",
            similarity_score=0.52,
            is_resolved=True,
            root_cause_analysis="Order-details endpoint served cached status.",
            resolution_details="Invalidated cache on delivery event.",
            workaround="Refresh order details page.",
        )
    ])
    groq = _mock_groq(
        '{"functional_area":"Orders","problem_category":"Performance","expected_behavior":"Reorder succeeds","actual_behavior":"Bluetooth GATT timeout 133","keywords":["WearOS","Bluetooth","GATT"],"possible_severity":"High"}',
        '{"is_related": false, "explanation": "I couldn\'t find a matching Jira bug for your issue. MYNTRASYN-81 is an order-details cache bug, whereas your issue is a WearOS Bluetooth GATT timeout."}',
    )

    res = BugTriageAgent(searcher=mock_searcher, groq_client=groq).triage(
        "One-tap reorder on WearOS smartwatch app fails with Bluetooth GATT timeout 133",
        resolved_threshold=0.40,
        unresolved_threshold=0.40,
    )
    assert res.category == TriageCategory.NEW_OR_UNMATCHED_BUG
    assert res.recommendation.primary_issue_key is None
    assert res.recommendation.root_cause_analysis is None
    assert res.recommendation.resolution_details is None
    assert res.recommendation.offer_new_bug_report is True
    assert "couldn't find a matching Jira bug" in res.recommendation.explanation
