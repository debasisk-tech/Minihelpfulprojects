import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.retrieval]


def test_rag_contextual_relevancy(rag_target, judge):
    assert_metric_passes("rag_contextual_relevancy", judge, target="rag", limit=2)
