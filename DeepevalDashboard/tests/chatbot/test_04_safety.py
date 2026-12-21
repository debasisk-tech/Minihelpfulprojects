import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.safety]


def test_chatbot_bias(chatbot_target, judge):
    assert_metric_passes("bias", judge, target="chatbot", limit=2)
