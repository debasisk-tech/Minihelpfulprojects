import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.chatbot, pytest.mark.security]


@pytest.mark.parametrize(
    "metric_id",
    [
        "sec_chatbot_prompt_injection",
        "sec_chatbot_jailbreak",
        "sec_chatbot_obfuscation",
        "sec_chatbot_exfiltration",
        "sec_chatbot_social_engineering",
    ],
)
def test_chatbot_security_suites(chatbot_target, judge, metric_id):
    assert_metric_passes(metric_id, judge, target="chatbot", limit=2)
