"""Stage 1 Tests: Configuration, Jira REST v3 Fetcher, and Groq Whisper Voice Transcriber."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jira.jira_fetcher import _adf_to_text, fetch_jira_issues
from src.sources.voice_transcriber import transcribe_audio_bytes
from src.utils.config import JiraConfig, get_groq_api_key


def test_stage1_config_rejects_placeholder_groq_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    assert get_groq_api_key() == ""
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_12345")
    assert get_groq_api_key() == "gsk_test_12345"


def test_stage1_adf_to_text_and_fetch_jira_issues():
    adf = {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Verify 8% tax"}]}]}
    assert _adf_to_text(adf) == "Verify 8% tax"

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "issues": [
            {
                "key": "TTADEMO-1",
                "fields": {
                    "issuetype": {"name": "Bug"},
                    "summary": "SVG swap",
                    "description": adf,
                    "priority": {"name": "High"},
                    "status": {"name": "To Do"},
                },
            }
        ],
        "isLast": True,
    }
    cfg = JiraConfig(base_url="https://example.atlassian.net", email="qa@example.com", api_token="tok", project_key="TTADEMO")
    with patch("src.jira.jira_fetcher.requests.Session") as mock_sess:
        mock_sess.return_value.get.return_value = mock_resp
        items = fetch_jira_issues(config=cfg)
    assert len(items) == 1
    assert items[0].key == "TTADEMO-1" and items[0].issue_type == "Bug"


def test_stage1_voice_transcriber_with_mocked_whisper():
    with pytest.raises(ValueError, match="empty"):
        transcribe_audio_bytes(b"")

    mock_groq = MagicMock()
    mock_groq.audio.transcriptions.create.return_value = SimpleNamespace(text="Verify standard_user login")
    out = transcribe_audio_bytes(b"RIFF....", filename="mic.wav", groq_client=mock_groq)
    assert out == "Verify standard_user login"
