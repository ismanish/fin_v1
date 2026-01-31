"""Tests for vision analysis schema validation."""

import pytest
from app.models.schemas import (
    VisionAnalysis, Trend, KeyLevels, Indicators, RSIIndicator, MACDIndicator,
    TrendDirection, TrendStrength, EMAAlignment, RSICondition, Divergence,
    MACDHistogram, SignalCross, VolumeLevel,
)


def test_vision_json_schema_valid():
    """Verify vision output matches expected schema."""
    data = {
        "timeframe": "1D",
        "timestamp": "2024-01-15T10:30:00Z",
        "trend": {
            "direction": "BULLISH",
            "structure": "Higher highs/higher lows",
            "strength": "STRONG",
        },
        "key_levels": {
            "support": [185.50, 182.00],
            "resistance": [190.00, 195.50],
        },
        "indicators": {
            "ema_alignment": "BULLISH",
            "ema_9": "above price",
            "ema_20": "above price",
            "ema_50": "below price",
            "rsi": {"value": 65, "condition": "NEUTRAL", "divergence": "NONE"},
            "macd": {"histogram": "POSITIVE", "signal_cross": "BULLISH", "divergence": "NONE"},
            "volume": "ABOVE_AVERAGE",
        },
        "patterns": ["bull flag", "breakout attempt"],
        "observations": ["Price testing resistance at 190", "Volume increasing"],
        "confidence": 0.75,
    }

    analysis = VisionAnalysis(**data)
    assert analysis.timeframe == "1D"
    assert analysis.trend.direction == TrendDirection.BULLISH
    assert analysis.trend.strength == TrendStrength.STRONG
    assert len(analysis.key_levels.support) == 2
    assert len(analysis.key_levels.resistance) == 2
    assert analysis.indicators.ema_alignment == EMAAlignment.BULLISH
    assert analysis.indicators.rsi.value == 65
    assert analysis.indicators.rsi.condition == RSICondition.NEUTRAL
    assert analysis.indicators.macd.histogram == MACDHistogram.POSITIVE
    assert analysis.indicators.macd.signal_cross == SignalCross.BULLISH
    assert analysis.indicators.volume == VolumeLevel.ABOVE_AVERAGE
    assert len(analysis.patterns) == 2
    assert analysis.confidence == 0.75


def test_vision_parser_handles_missing_fields():
    """Graceful handling of incomplete vision response."""
    # Minimal data - only required field is timeframe
    analysis = VisionAnalysis(timeframe="1W")
    assert analysis.timeframe == "1W"
    assert analysis.trend.direction == TrendDirection.SIDEWAYS
    assert analysis.trend.strength == TrendStrength.MODERATE
    assert analysis.confidence == 0.5
    assert len(analysis.patterns) == 0
    assert len(analysis.observations) == 0


def test_vision_analysis_serialization():
    """Verify VisionAnalysis can round-trip through dict."""
    analysis = VisionAnalysis(
        timeframe="1M",
        timestamp="2024-01-15T10:30:00Z",
        confidence=0.8,
        patterns=["double bottom"],
    )
    data = analysis.model_dump()
    restored = VisionAnalysis(**data)
    assert restored.timeframe == "1M"
    assert restored.confidence == 0.8
    assert restored.patterns == ["double bottom"]


def test_vision_all_enum_values():
    """Verify all enum values are valid."""
    for direction in TrendDirection:
        analysis = VisionAnalysis(
            timeframe="1D",
            trend=Trend(direction=direction),
        )
        assert analysis.trend.direction == direction

    for condition in RSICondition:
        analysis = VisionAnalysis(
            timeframe="1D",
            indicators=Indicators(rsi=RSIIndicator(condition=condition)),
        )
        assert analysis.indicators.rsi.condition == condition
