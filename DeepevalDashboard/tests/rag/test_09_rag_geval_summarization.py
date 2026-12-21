import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.geval]


def test_rag_geval_summarization(rag_target, judge):
    assert_metric_passes("rag_geval_summarization", judge, target="rag", limit=2)
