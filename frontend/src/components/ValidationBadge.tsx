import type { ValidatorReview } from '../types';

interface Props {
  review: ValidatorReview;
}

export default function ValidationBadge({ review }: Props) {
  const isApproved = review.status === 'APPROVE';

  const checks = [
    { label: 'Logical Consistency', check: review.validation_checks.logical_consistency },
    { label: 'Risk Assessment', check: review.validation_checks.risk_assessment },
    { label: 'Timeframe Alignment', check: review.validation_checks.timeframe_alignment },
    { label: 'Missed Signals', check: review.validation_checks.missed_signals },
    { label: 'Bias Detection', check: review.validation_checks.bias_detection },
    { label: 'Market Context', check: review.validation_checks.market_context },
  ];

  return (
    <div className="bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
      <div className="flex items-center gap-3 mb-4">
        <h3 className="text-lg font-semibold">Validation Review</h3>
        <span className={`px-3 py-1 rounded-full text-sm font-bold ${
          isApproved ? 'bg-[#00c853]/20 text-[#00c853]' : 'bg-[#ffd600]/20 text-[#ffd600]'
        }`}>
          {isApproved ? 'APPROVED' : 'REVISE'}
        </span>
      </div>

      {/* Validation checks */}
      <div className="grid grid-cols-2 gap-2 mb-4">
        {checks.map(({ label, check }) => (
          <div key={label} className="flex items-center gap-2 text-sm">
            <span className={check.passed ? 'text-[#00c853]' : 'text-[#ff1744]'}>
              {check.passed ? '\u2713' : '\u2717'}
            </span>
            <span className="text-[#8b8fa3]">{label}</span>
          </div>
        ))}
      </div>

      {/* Confidence adjustment */}
      {review.confidence_adjustment.adjusted > 0 && (
        <div className="bg-[#0f1117] p-3 rounded mb-4">
          <div className="text-xs text-[#8b8fa3] mb-1">Confidence Adjustment</div>
          <div className="flex items-center gap-2">
            <span>{Math.round(review.confidence_adjustment.original * 100)}%</span>
            <span className="text-[#8b8fa3]">&rarr;</span>
            <span className="font-bold">{Math.round(review.confidence_adjustment.adjusted * 100)}%</span>
          </div>
          <div className="text-xs text-[#8b8fa3] mt-1">{review.confidence_adjustment.reason}</div>
        </div>
      )}

      {/* Issues */}
      {review.issues_found.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold text-[#ffd600] mb-2">Issues Found</h4>
          <ul className="space-y-1">
            {review.issues_found.map((issue, i) => (
              <li key={i} className="text-sm text-[#8b8fa3]">{issue}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Risk flags */}
      {review.risk_flags.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold text-[#ff1744] mb-2">Risk Flags</h4>
          <ul className="space-y-1">
            {review.risk_flags.map((flag, i) => (
              <li key={i} className="text-sm text-[#8b8fa3]">{flag}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Amendments */}
      {review.final_amendments.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold mb-2">Final Amendments</h4>
          <ul className="space-y-1">
            {review.final_amendments.map((a, i) => (
              <li key={i} className="text-sm text-[#8b8fa3]">{a}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
