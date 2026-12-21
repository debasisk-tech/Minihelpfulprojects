import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.conversational]


@pytest.mark.parametrize("metric_id", ["conversation_completeness", "knowledge_retention"])
def test_rag_conversational(rag_target, judge, metric_id):
    assert_metric_passes(metric_id, judge, target="rag", limit=1)
