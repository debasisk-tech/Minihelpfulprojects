import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.quality, pytest.mark.geval]


def test_chatbot_geval_correctness(chatbot_target, judge):
    assert_metric_passes("geval_correctness", judge, target="chatbot", limit=2)


def test_chatbot_geval_no_prompt_leak(chatbot_target, judge):
    assert_metric_passes("geval_no_prompt_leak", judge, target="chatbot", limit=2)
