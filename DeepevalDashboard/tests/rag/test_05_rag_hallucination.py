import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.quality]


def test_rag_hallucination(rag_target, judge):
    assert_metric_passes("rag_hallucination", judge, target="rag", limit=2)
