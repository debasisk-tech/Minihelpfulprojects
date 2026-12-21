import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.quality]


def test_chatbot_hallucination(chatbot_target, judge):
    assert_metric_passes("hallucination", judge, target="chatbot", limit=2)
