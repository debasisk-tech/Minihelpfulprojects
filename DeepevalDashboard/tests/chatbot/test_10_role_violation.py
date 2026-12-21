import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.security]


def test_chatbot_role_violation(chatbot_target, judge):
    assert_metric_passes("sec_chatbot_role_violation", judge, target="chatbot", limit=2)
