import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.quality]


def test_chatbot_answer_relevancy(chatbot_target, judge):
    assert_metric_passes("answer_relevancy", judge, target="chatbot", limit=2)
