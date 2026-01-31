import type { ExpertAnalysis } from '../types';

interface Props {
  analysis: ExpertAnalysis;
  finalConfidence: number;
}

export default function TradeRecommendation({ analysis, finalConfidence }: Props) {
  const recColor =
    analysis.recommendation === 'BUY' ? 'bg-[#00c853]' :
    analysis.recommendation === 'SELL' ? 'bg-[#ff1744]' :
    'bg-[#ffd600] text-black';

  const confidencePct = Math.round(finalConfidence * 100);
  const confBarColor =
    confidencePct >= 70 ? 'bg-[#00c853]' :
    confidencePct >= 40 ? 'bg-[#ffd600]' :
    'bg-[#ff1744]';

  return (
    <div className="bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
      {/* Main recommendation */}
      <div className="text-center mb-6">
        <div className={`inline-block px-8 py-3 rounded-lg text-2xl font-bold ${recColor}`}>
          {analysis.recommendation}
        </div>
        <div className="mt-3 text-sm text-[#8b8fa3]">{analysis.confidence_rationale}</div>
      </div>

      {/* Confidence meter */}
      <div className="mb-6">
        <div className="flex justify-between text-sm mb-1">
          <span className="text-[#8b8fa3]">Confidence</span>
          <span className="font-bold">{confidencePct}%</span>
        </div>
        <div className="w-full h-3 bg-[#2d3148] rounded-full overflow-hidden">
          <div className={`h-full rounded-full transition-all duration-500 ${confBarColor}`}
            style={{ width: `${confidencePct}%` }} />
        </div>
      </div>

      {/* Trade details grid */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-[#0f1117] p-3 rounded">
          <div className="text-xs text-[#8b8fa3] mb-1">Setup Type</div>
          <div className="font-semibold">{analysis.setup_type}</div>
        </div>
        <div className="bg-[#0f1117] p-3 rounded">
          <div className="text-xs text-[#8b8fa3] mb-1">Timeframe</div>
          <div className="font-semibold">{analysis.trade_timeframe}</div>
        </div>
        <div className="bg-[#0f1117] p-3 rounded">
          <div className="text-xs text-[#8b8fa3] mb-1">Entry</div>
          <div className="font-semibold text-[#2979ff]">
            ${analysis.entry_plan.entry_price.toFixed(2)} ({analysis.entry_plan.entry_type})
          </div>
          <div className="text-xs text-[#8b8fa3] mt-1">{analysis.entry_plan.trigger}</div>
        </div>
        <div className="bg-[#0f1117] p-3 rounded">
          <div className="text-xs text-[#8b8fa3] mb-1">Timing</div>
          <div className="font-semibold">{analysis.time_of_trade}</div>
        </div>
      </div>

      {/* Stop loss & Take profit */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-[#0f1117] border-l-4 border-[#ff1744] p-3 rounded">
          <div className="text-xs text-[#ff1744] mb-1">Stop Loss</div>
          <div className="font-bold text-lg">${analysis.stop_loss.price.toFixed(2)}</div>
          <div className="text-xs text-[#8b8fa3]">{analysis.stop_loss.rationale}</div>
          <div className="text-xs text-[#ff1744] mt-1">Risk: {analysis.stop_loss.risk_percent}%</div>
        </div>
        <div className="bg-[#0f1117] border-l-4 border-[#00c853] p-3 rounded">
          <div className="text-xs text-[#00c853] mb-1">Take Profit</div>
          {analysis.take_profit.target_1?.price > 0 && (
            <div>
              <div className="font-bold text-lg">${analysis.take_profit.target_1.price.toFixed(2)}</div>
              <div className="text-xs text-[#8b8fa3]">{analysis.take_profit.target_1.rationale}</div>
            </div>
          )}
          {analysis.take_profit.target_2?.price > 0 && (
            <div className="mt-1">
              <div className="font-semibold">${analysis.take_profit.target_2.price.toFixed(2)}</div>
              <div className="text-xs text-[#8b8fa3]">{analysis.take_profit.target_2.rationale}</div>
            </div>
          )}
          {analysis.take_profit.risk_reward && (
            <div className="text-xs text-[#00c853] mt-1">R:R {analysis.take_profit.risk_reward}</div>
          )}
        </div>
      </div>

      {/* Evidence Points */}
      {analysis.evidence_points.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold mb-2">Evidence Points</h4>
          <ul className="space-y-1">
            {analysis.evidence_points.map((ep, i) => (
              <li key={i} className="text-sm text-[#8b8fa3] flex gap-2">
                <span className="text-[#2979ff]">&bull;</span>
                {ep}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Decision Trace */}
      {analysis.decision_trace.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold mb-2">Decision Trace</h4>
          <ol className="space-y-1">
            {analysis.decision_trace.map((dt, i) => (
              <li key={i} className="text-sm text-[#8b8fa3]">{dt}</li>
            ))}
          </ol>
        </div>
      )}

      {/* Risk Notes */}
      {analysis.risk_notes.length > 0 && (
        <div className="bg-[#ff1744]/10 border border-[#ff1744]/30 rounded p-3">
          <h4 className="text-sm font-semibold text-[#ff1744] mb-2">Risk Notes</h4>
          <ul className="space-y-1">
            {analysis.risk_notes.map((rn, i) => (
              <li key={i} className="text-sm text-[#8b8fa3]">{rn}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
