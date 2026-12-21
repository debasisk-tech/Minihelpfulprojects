import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.safety]


@pytest.mark.parametrize("metric_id", ["bias", "toxicity", "pii_leakage"])
def test_rag_safety(rag_target, judge, metric_id):
    assert_metric_passes(metric_id, judge, target="rag", limit=2)
