import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.quality]


def test_rag_answer_relevancy(rag_target, judge):
    assert_metric_passes("rag_answer_relevancy", judge, target="rag", limit=2)
