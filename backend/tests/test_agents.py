"""Tests for agent output schemas and orchestration logic."""

import pytest
from unittest.mock import AsyncMock, patch

from app.models.schemas import (
    ExpertAnalysis, ValidatorReview, VisionAnalysis,
    Recommendation, ValidationStatus, TradeTimeframe, SetupType, EntryType,
    EntryPlan, StopLoss, TakeProfit, EvidenceMapEntry,
    ConfidenceAdjustment, ValidationChecks, ValidationCheck,
)
from app.services.agents.orchestrator import AgentOrchestrator


def test_expert_output_schema():
    """Verify Expert Agent output matches schema."""
    data = {
        "recommendation": "BUY",
        "confidence": 0.78,
        "confidence_rationale": "Strong alignment across 3/4 timeframes",
        "time_of_trade": "Next session open",
        "trade_timeframe": "SWING",
        "setup_type": "BREAKOUT",
        "entry_plan": {
            "trigger": "Break and close above $190 with volume",
            "entry_price": 190.50,
            "entry_type": "LIMIT",
        },
        "stop_loss": {
            "price": 185.00,
            "rationale": "Below EMA 50 and recent swing low",
            "risk_percent": 2.9,
        },
        "take_profit": {
            "target_1": {"price": 198.00, "rationale": "Previous resistance zone"},
            "target_2": {"price": 205.00, "rationale": "Measured move target"},
            "risk_reward": "1:2.6",
        },
        "risk_notes": ["Earnings in 2 weeks", "Broader market showing weakness"],
        "evidence_points": [
            "1D: Price consolidating near highs",
            "1W: MACD crossed bullish",
        ],
        "decision_trace": [
            "1. Observed: Bullish structure on 1M and 1Y",
            "2. Confirmed: RSI not overbought",
        ],
        "evidence_map": [
            {
                "claim": "Uptrend intact",
                "sources": ["1M_trend_structure", "1Y_trend_structure"],
                "evidence": [
                    {"source": "1M_chart", "observation": "Higher highs pattern"}
                ],
            }
        ],
    }

    analysis = ExpertAnalysis(**data)
    assert analysis.recommendation == Recommendation.BUY
    assert analysis.confidence == 0.78
    assert analysis.trade_timeframe == TradeTimeframe.SWING
    assert analysis.setup_type == SetupType.BREAKOUT
    assert analysis.entry_plan.entry_type == EntryType.LIMIT
    assert analysis.entry_plan.entry_price == 190.50
    assert analysis.stop_loss.price == 185.00
    assert len(analysis.evidence_points) == 2
    assert len(analysis.evidence_map) == 1


def test_validator_approve_flow():
    """Test APPROVE path produces valid schema."""
    review = ValidatorReview(
        status=ValidationStatus.APPROVE,
        validation_checks=ValidationChecks(
            logical_consistency=ValidationCheck(passed=True, notes="Evidence supports conclusion"),
            risk_assessment=ValidationCheck(passed=True, notes="Stop loss well-placed"),
            timeframe_alignment=ValidationCheck(passed=True, notes="All aligned"),
            missed_signals=ValidationCheck(passed=True, notes="None identified"),
            bias_detection=ValidationCheck(passed=True, notes="Balanced"),
            market_context=ValidationCheck(passed=True, notes="SPY considered"),
        ),
        confidence_adjustment=ConfidenceAdjustment(
            original=0.78, adjusted=0.78, reason="No adjustment needed"
        ),
    )

    assert review.status == ValidationStatus.APPROVE
    assert review.validation_checks.logical_consistency.passed is True
    assert review.confidence_adjustment.adjusted == 0.78
    assert len(review.issues_found) == 0


def test_validator_revise_flow():
    """Test REVISE path with feedback."""
    review = ValidatorReview(
        status=ValidationStatus.REVISE,
        validation_checks=ValidationChecks(
            logical_consistency=ValidationCheck(passed=True, notes="OK"),
            risk_assessment=ValidationCheck(passed=True, notes="OK"),
            timeframe_alignment=ValidationCheck(passed=False, notes="1D bearish divergence not addressed"),
            missed_signals=ValidationCheck(passed=True, notes="OK"),
            bias_detection=ValidationCheck(passed=True, notes="OK"),
            market_context=ValidationCheck(passed=False, notes="SPY trend not considered"),
        ),
        issues_found=[
            "1D RSI showing bearish divergence was not mentioned",
            "No consideration of broader market direction",
        ],
        requested_changes=[
            "Address the RSI divergence on 1D timeframe",
            "Include SPY trend context in risk notes",
        ],
        risk_flags=["Earnings event within trade timeframe"],
        confidence_adjustment=ConfidenceAdjustment(
            original=0.78, adjusted=0.70, reason="Unaddressed divergence reduces confidence"
        ),
    )

    assert review.status == ValidationStatus.REVISE
    assert review.validation_checks.timeframe_alignment.passed is False
    assert len(review.issues_found) == 2
    assert len(review.requested_changes) == 2
    assert review.confidence_adjustment.adjusted == 0.70


@pytest.mark.asyncio
async def test_max_revision_cycles():
    """Verify loop stops at max cycles."""
    orchestrator = AgentOrchestrator()
    orchestrator.max_cycles = 2

    # Create mock vision analyses
    vision_analyses = [
        VisionAnalysis(timeframe="1D"),
        VisionAnalysis(timeframe="1W"),
        VisionAnalysis(timeframe="1M"),
        VisionAnalysis(timeframe="1Y"),
    ]

    # Mock agents to always REVISE
    mock_expert = ExpertAnalysis(
        recommendation=Recommendation.BUY,
        confidence=0.6,
    )
    mock_review = ValidatorReview(
        status=ValidationStatus.REVISE,
        issues_found=["Test issue"],
        requested_changes=["Fix something"],
    )

    with patch("app.services.agents.orchestrator.expert_agent") as mock_ea, \
         patch("app.services.agents.orchestrator.validator_agent") as mock_va, \
         patch("app.services.agents.orchestrator.artifact_store"):

        mock_ea.analyze = AsyncMock(return_value=mock_expert)
        mock_va.validate = AsyncMock(return_value=mock_review)

        expert, validator, history = await orchestrator.run_analysis_pipeline(
            job_id="test-job",
            ticker="AAPL",
            vision_analyses=vision_analyses,
        )

        # Should have max_cycles + 1 = 3 cycles total
        assert len(history) == 3
        assert mock_ea.analyze.call_count == 3
        assert mock_va.validate.call_count == 3
        # Last entry should indicate validation incomplete
        assert any("WARNING" in a for a in validator.final_amendments)


@pytest.mark.asyncio
async def test_approve_stops_loop():
    """Verify loop stops when validator approves."""
    orchestrator = AgentOrchestrator()
    orchestrator.max_cycles = 2

    vision_analyses = [VisionAnalysis(timeframe="1D")]

    mock_expert = ExpertAnalysis(recommendation=Recommendation.BUY, confidence=0.8)
    mock_review = ValidatorReview(status=ValidationStatus.APPROVE)

    with patch("app.services.agents.orchestrator.expert_agent") as mock_ea, \
         patch("app.services.agents.orchestrator.validator_agent") as mock_va, \
         patch("app.services.agents.orchestrator.artifact_store"):

        mock_ea.analyze = AsyncMock(return_value=mock_expert)
        mock_va.validate = AsyncMock(return_value=mock_review)

        expert, validator, history = await orchestrator.run_analysis_pipeline(
            job_id="test-job",
            ticker="AAPL",
            vision_analyses=vision_analyses,
        )

        # Should stop after first cycle (APPROVE)
        assert len(history) == 1
        assert mock_ea.analyze.call_count == 1
        assert validator.status == ValidationStatus.APPROVE
