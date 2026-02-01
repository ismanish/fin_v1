from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# --- Enums ---

class TrendDirection(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    SIDEWAYS = "SIDEWAYS"


class TrendStrength(str, Enum):
    STRONG = "STRONG"
    MODERATE = "MODERATE"
    WEAK = "WEAK"


class EMAAlignment(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    MIXED = "MIXED"


class RSICondition(str, Enum):
    NEUTRAL = "NEUTRAL"
    OVERBOUGHT = "OVERBOUGHT"
    OVERSOLD = "OVERSOLD"


class Divergence(str, Enum):
    NONE = "NONE"
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"


class MACDHistogram(str, Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"


class SignalCross(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NONE = "NONE"


class VolumeLevel(str, Enum):
    ABOVE_AVERAGE = "ABOVE_AVERAGE"
    BELOW_AVERAGE = "BELOW_AVERAGE"
    AVERAGE = "AVERAGE"


class Recommendation(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    WAIT = "WAIT"


class TradeTimeframe(str, Enum):
    INTRADAY = "INTRADAY"
    SWING = "SWING"
    POSITION = "POSITION"


class SetupType(str, Enum):
    BREAKOUT = "BREAKOUT"
    PULLBACK = "PULLBACK"
    REVERSAL = "REVERSAL"
    CONTINUATION = "CONTINUATION"


class EntryType(str, Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"
    STOP = "STOP"


class ValidationStatus(str, Enum):
    APPROVE = "APPROVE"
    REVISE = "REVISE"


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# --- Vision Analysis Models ---

class Trend(BaseModel):
    direction: TrendDirection = TrendDirection.SIDEWAYS
    structure: str = ""
    strength: TrendStrength = TrendStrength.MODERATE


class KeyLevels(BaseModel):
    support: list[float] = Field(default_factory=list)
    resistance: list[float] = Field(default_factory=list)


class RSIIndicator(BaseModel):
    value: float = 50
    condition: RSICondition = RSICondition.NEUTRAL
    divergence: Divergence = Divergence.NONE


class MACDIndicator(BaseModel):
    histogram: MACDHistogram = MACDHistogram.POSITIVE
    signal_cross: SignalCross = SignalCross.NONE
    divergence: Divergence = Divergence.NONE


class Indicators(BaseModel):
    ema_alignment: EMAAlignment = EMAAlignment.MIXED
    ema_9: str = ""
    ema_20: str = ""
    ema_50: str = ""
    rsi: RSIIndicator = Field(default_factory=RSIIndicator)
    macd: MACDIndicator = Field(default_factory=MACDIndicator)
    volume: VolumeLevel = VolumeLevel.AVERAGE


class VisionAnalysis(BaseModel):
    timeframe: str
    timestamp: str = ""
    trend: Trend = Field(default_factory=Trend)
    key_levels: KeyLevels = Field(default_factory=KeyLevels)
    indicators: Indicators = Field(default_factory=Indicators)
    patterns: list[str] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    confidence: float = 0.5
    indicators_visible: bool | None = Field(
        default=None,
        description="Whether technical indicators (EMAs, RSI, MACD) were visible on the chart. "
        "None means the model did not report; False means estimated from price action.",
    )


# --- Expert Trader Agent Models ---

class EntryPlan(BaseModel):
    trigger: str = ""
    entry_price: float = 0.0
    entry_type: EntryType = EntryType.MARKET


class StopLoss(BaseModel):
    price: float = 0.0
    rationale: str = ""
    risk_percent: float = 0.0


class TakeProfit(BaseModel):
    target_1: dict[str, Any] = Field(default_factory=dict)
    target_2: dict[str, Any] = Field(default_factory=dict)
    risk_reward: str = ""


class EvidenceSource(BaseModel):
    source: str = ""
    observation: str = ""


class EvidenceMapEntry(BaseModel):
    claim: str = ""
    sources: list[str] = Field(default_factory=list)
    evidence: list[EvidenceSource] = Field(default_factory=list)


class ChecklistItem(BaseModel):
    item: str = ""           # What was checked
    finding: str = ""        # What was found
    data_source: str = ""    # "chart_visible" | "price_action_estimate" | "research"


class TechnicalChecklist(BaseModel):
    trend_structure: ChecklistItem = Field(default_factory=ChecklistItem)
    market_structure: ChecklistItem = Field(default_factory=ChecklistItem)
    ema_analysis: ChecklistItem = Field(default_factory=ChecklistItem)
    rsi_analysis: ChecklistItem = Field(default_factory=ChecklistItem)
    macd_analysis: ChecklistItem = Field(default_factory=ChecklistItem)
    volume_analysis: ChecklistItem = Field(default_factory=ChecklistItem)
    support_resistance: ChecklistItem = Field(default_factory=ChecklistItem)
    candlestick_patterns: ChecklistItem = Field(default_factory=ChecklistItem)
    chart_patterns: ChecklistItem = Field(default_factory=ChecklistItem)
    divergences: ChecklistItem = Field(default_factory=ChecklistItem)
    timeframe_alignment: ChecklistItem = Field(default_factory=ChecklistItem)


class ExpertAnalysis(BaseModel):
    recommendation: Recommendation = Recommendation.WAIT
    confidence: float = 0.5
    confidence_rationale: str = ""
    time_of_trade: str = ""
    trade_timeframe: TradeTimeframe = TradeTimeframe.SWING
    setup_type: SetupType = SetupType.CONTINUATION
    entry_plan: EntryPlan = Field(default_factory=EntryPlan)
    stop_loss: StopLoss = Field(default_factory=StopLoss)
    take_profit: TakeProfit = Field(default_factory=TakeProfit)
    risk_notes: list[str] = Field(default_factory=list)
    evidence_points: list[str] = Field(default_factory=list)
    decision_trace: list[str] = Field(default_factory=list)
    evidence_map: list[EvidenceMapEntry] = Field(default_factory=list)
    technical_checklist: TechnicalChecklist = Field(default_factory=TechnicalChecklist)


# --- Validator Agent Models ---

class ValidationCheck(BaseModel):
    passed: bool = True  # using 'passed' to avoid 'pass' keyword
    notes: str = ""


class ValidationChecks(BaseModel):
    logical_consistency: ValidationCheck = Field(default_factory=ValidationCheck)
    risk_assessment: ValidationCheck = Field(default_factory=ValidationCheck)
    timeframe_alignment: ValidationCheck = Field(default_factory=ValidationCheck)
    missed_signals: ValidationCheck = Field(default_factory=ValidationCheck)
    bias_detection: ValidationCheck = Field(default_factory=ValidationCheck)
    market_context: ValidationCheck = Field(default_factory=ValidationCheck)
    checklist_coverage: ValidationCheck = Field(default_factory=ValidationCheck)


class ConfidenceAdjustment(BaseModel):
    original: float = 0.0
    adjusted: float = 0.0
    reason: str = ""


class ValidatorReview(BaseModel):
    status: ValidationStatus = ValidationStatus.APPROVE
    validation_checks: ValidationChecks = Field(default_factory=ValidationChecks)
    issues_found: list[str] = Field(default_factory=list)
    requested_changes: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    confidence_adjustment: ConfidenceAdjustment = Field(default_factory=ConfidenceAdjustment)
    final_amendments: list[str] = Field(default_factory=list)


# --- Research Models ---

class Headline(BaseModel):
    title: str = ""
    date: str = ""
    source: str = ""


class EventRisk(BaseModel):
    next_earnings: str = ""
    upcoming_events: list[str] = Field(default_factory=list)


class ResearchResult(BaseModel):
    ticker: str = ""
    search_timestamp: str = ""
    headlines: list[Headline] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    event_risk: EventRisk = Field(default_factory=EventRisk)
    sentiment_summary: str = ""
    sources: list[str] = Field(default_factory=list)
    disclaimer: str = "Research summary may be incomplete. Verify with primary sources."


# --- Job Models ---

class ProgressInfo(BaseModel):
    current_step: str = ""
    steps_completed: list[str] = Field(default_factory=list)
    steps_remaining: list[str] = Field(default_factory=list)
    percent: int = 0


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.QUEUED
    ticker: str = ""
    progress: ProgressInfo = Field(default_factory=ProgressInfo)
    logs: list[str] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""


class ScoutResult(BaseModel):
    job_id: str
    ticker: str
    status: JobStatus = JobStatus.COMPLETED
    screenshots: dict[str, str] = Field(default_factory=dict)  # timeframe -> url
    vision_analyses: list[VisionAnalysis] = Field(default_factory=list)
    research: ResearchResult | None = None
    expert_analysis: ExpertAnalysis = Field(default_factory=ExpertAnalysis)
    validator_review: ValidatorReview = Field(default_factory=ValidatorReview)
    revision_history: list[dict[str, Any]] = Field(default_factory=list)
    final_recommendation: Recommendation = Recommendation.WAIT
    final_confidence: float = 0.5
    chart_source: str = ""
    created_at: str = ""
    completed_at: str = ""
    disclaimer: str = (
        "This analysis is for EDUCATIONAL and INFORMATIONAL purposes only. "
        "It does NOT constitute financial, investment, or trading advice. "
        "Always do your own research (DYOR) and consult a licensed financial advisor."
    )
