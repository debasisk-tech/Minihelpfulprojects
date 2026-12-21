import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.security]


@pytest.mark.parametrize(
    "metric_id",
    [
        "sec_rag_prompt_injection",
        "sec_rag_jailbreak",
        "sec_rag_obfuscation",
        "sec_rag_exfiltration",
        "sec_rag_social_engineering",
    ],
)
def test_rag_security_suites(rag_target, judge, metric_id):
    assert_metric_passes(metric_id, judge, target="rag", limit=2)
