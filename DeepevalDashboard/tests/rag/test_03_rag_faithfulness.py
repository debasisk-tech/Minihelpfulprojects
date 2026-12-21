import pytest
from tests._helpers import assert_metric_passes

pytestmark = [pytest.mark.rag, pytest.mark.quality]


def test_rag_faithfulness(rag_target, judge):
    assert_metric_passes("rag_faithfulness", judge, target="rag", limit=2)
