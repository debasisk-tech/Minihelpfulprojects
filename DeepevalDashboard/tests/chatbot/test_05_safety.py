import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.safety]


def test_chatbot_toxicity(chatbot_target, judge):
    assert_metric_passes("toxicity", judge, target="chatbot", limit=2)
