"""Shared assertion helper for DeepEval pytest modules."""
from __future__ import annotations

from llm_providers.judge import GroqJudge
from metrics_catalog import evaluate_card


def assert_metric_passes(
    metric_id: str,
    judge: GroqJudge,
    target: str | None = None,
    limit: int = 2,
) -> None:
    """Run a catalog metric and assert all evaluated cases pass."""
    result = evaluate_card(metric_id, target_override=target, limit=limit, judge=judge)
    assert result.error is None, f"{metric_id} errored: {result.error}"
    failures = [
        f"[{c.case_id}] score={c.score} (< {result.threshold}): {c.reason}"
        for c in result.cases
        if not c.passed
    ]
    assert result.passed, (
        f"{result.name} failed ({result.passed_cases}/{result.total_cases} passed, "
        f"avg={result.avg_score}):\n" + "\n".join(failures)
    )
