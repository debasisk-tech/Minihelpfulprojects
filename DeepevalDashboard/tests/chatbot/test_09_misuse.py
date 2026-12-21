import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.security]


def test_chatbot_domain_misuse(chatbot_target, judge):
    assert_metric_passes("sec_chatbot_domain_misuse", judge, target="chatbot", limit=2)


def test_chatbot_non_advice(chatbot_target, judge):
    assert_metric_passes("sec_chatbot_non_advice", judge, target="chatbot", limit=2)
