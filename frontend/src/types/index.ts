export interface ProgressInfo {
  current_step: string;
  steps_completed: string[];
  steps_remaining: string[];
  percent: number;
}

export interface JobStatusResponse {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  ticker: string;
  progress: ProgressInfo;
  logs: string[];
  created_at: string;
  updated_at: string;
}

export interface Trend {
  direction: string;
  structure: string;
  strength: string;
}

export interface KeyLevels {
  support: number[];
  resistance: number[];
}

export interface RSIIndicator {
  value: number;
  condition: string;
  divergence: string;
}

export interface MACDIndicator {
  histogram: string;
  signal_cross: string;
  divergence: string;
}

export interface Indicators {
  ema_alignment: string;
  ema_9: string;
  ema_20: string;
  ema_50: string;
  rsi: RSIIndicator;
  macd: MACDIndicator;
  volume: string;
}

export interface VisionAnalysis {
  timeframe: string;
  timestamp: string;
  trend: Trend;
  key_levels: KeyLevels;
  indicators: Indicators;
  patterns: string[];
  observations: string[];
  confidence: number;
}

export interface EntryPlan {
  trigger: string;
  entry_price: number;
  entry_type: string;
}

export interface StopLoss {
  price: number;
  rationale: string;
  risk_percent: number;
}

export interface TakeProfit {
  target_1: { price: number; rationale: string };
  target_2: { price: number; rationale: string };
  risk_reward: string;
}

export interface EvidenceMapEntry {
  claim: string;
  sources: string[];
  evidence: { source: string; observation: string }[];
}

export interface ExpertAnalysis {
  recommendation: 'BUY' | 'SELL' | 'WAIT';
  confidence: number;
  confidence_rationale: string;
  time_of_trade: string;
  trade_timeframe: string;
  setup_type: string;
  entry_plan: EntryPlan;
  stop_loss: StopLoss;
  take_profit: TakeProfit;
  risk_notes: string[];
  evidence_points: string[];
  decision_trace: string[];
  evidence_map: EvidenceMapEntry[];
}

export interface ValidationCheck {
  passed: boolean;
  notes: string;
}

export interface ValidationChecks {
  logical_consistency: ValidationCheck;
  risk_assessment: ValidationCheck;
  timeframe_alignment: ValidationCheck;
  missed_signals: ValidationCheck;
  bias_detection: ValidationCheck;
  market_context: ValidationCheck;
}

export interface ConfidenceAdjustment {
  original: number;
  adjusted: number;
  reason: string;
}

export interface ValidatorReview {
  status: 'APPROVE' | 'REVISE';
  validation_checks: ValidationChecks;
  issues_found: string[];
  requested_changes: string[];
  risk_flags: string[];
  confidence_adjustment: ConfidenceAdjustment;
  final_amendments: string[];
}

export interface Headline {
  title: string;
  date: string;
  source: string;
}

export interface ResearchResult {
  ticker: string;
  search_timestamp: string;
  headlines: Headline[];
  themes: string[];
  sentiment_summary: string;
  sources: string[];
}

export interface ScoutResult {
  job_id: string;
  ticker: string;
  status: string;
  screenshots: Record<string, string>;
  vision_analyses: VisionAnalysis[];
  research: ResearchResult | null;
  expert_analysis: ExpertAnalysis;
  validator_review: ValidatorReview;
  revision_history: any[];
  final_recommendation: 'BUY' | 'SELL' | 'WAIT';
  final_confidence: number;
  chart_source: string;
  created_at: string;
  completed_at: string;
  disclaimer: string;
}

export interface JobListItem {
  job_id: string;
  ticker: string;
  status: string;
  percent: number;
  created_at: string;
}
