import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import ChartGallery from '../components/ChartGallery';
import TradeRecommendation from '../components/TradeRecommendation';
import ValidationBadge from '../components/ValidationBadge';
import EvidenceMap from '../components/EvidenceMap';
import Disclaimer from '../components/Disclaimer';
import { getJobResult } from '../services/api';

export default function ResultsPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();

  const { data: result, error, isLoading } = useQuery({
    queryKey: ['jobResult', jobId],
    queryFn: () => getJobResult(jobId!),
    enabled: !!jobId,
  });

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#0f1117] flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin h-10 w-10 border-4 border-[#2979ff] border-t-transparent rounded-full mx-auto mb-4" />
          <p className="text-[#8b8fa3]">Loading results...</p>
        </div>
      </div>
    );
  }

  if (error || !result) {
    return (
      <div className="min-h-screen bg-[#0f1117] flex items-center justify-center">
        <div className="bg-[#1e2130] border border-[#ff1744]/30 rounded-lg p-6 max-w-md text-center">
          <h2 className="text-lg font-bold text-[#ff1744] mb-2">Error Loading Results</h2>
          <p className="text-[#8b8fa3] mb-4">
            {(error as any)?.response?.data?.detail || 'Job results not available yet.'}
          </p>
          <button onClick={() => navigate(`/job/${jobId}`)} className="px-4 py-2 bg-[#2979ff] rounded text-white mr-2">
            View Status
          </button>
          <button onClick={() => navigate('/')} className="px-4 py-2 bg-[#2d3148] rounded text-white">
            Home
          </button>
        </div>
      </div>
    );
  }

  const handleDownload = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `scout_${result.ticker}_${result.job_id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen bg-[#0f1117]">
      <div className="max-w-6xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <button onClick={() => navigate('/')} className="text-[#2979ff] text-sm mb-2 hover:underline">
              &larr; Back to Home
            </button>
            <h1 className="text-2xl font-bold">{result.ticker} Analysis Report</h1>
            <div className="flex gap-4 text-sm text-[#8b8fa3] mt-1">
              <span>Source: {result.chart_source}</span>
              <span>Completed: {new Date(result.completed_at).toLocaleString()}</span>
            </div>
          </div>
          <button
            onClick={handleDownload}
            className="px-4 py-2 bg-[#2d3148] hover:bg-[#3d4168] rounded text-white text-sm transition-colors"
          >
            Download Report (JSON)
          </button>
        </div>

        {/* Main recommendation */}
        <div className="mb-8">
          <TradeRecommendation
            analysis={result.expert_analysis}
            finalConfidence={result.final_confidence}
          />
        </div>

        {/* Validation */}
        <div className="mb-8">
          <ValidationBadge review={result.validator_review} />
        </div>

        {/* Charts */}
        <div className="mb-8">
          <ChartGallery
            screenshots={result.screenshots}
            visionAnalyses={result.vision_analyses}
          />
        </div>

        {/* Evidence Map */}
        {result.expert_analysis.evidence_map?.length > 0 && (
          <div className="mb-8">
            <EvidenceMap evidenceMap={result.expert_analysis.evidence_map} />
          </div>
        )}

        {/* Research */}
        {result.research && (
          <div className="mb-8 bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Research Summary</h3>
            <p className="text-sm text-[#8b8fa3] mb-4">{result.research.sentiment_summary}</p>

            {result.research.themes.length > 0 && (
              <div className="flex flex-wrap gap-2 mb-4">
                {result.research.themes.map((t, i) => (
                  <span key={i} className="px-3 py-1 bg-[#2979ff]/10 text-[#2979ff] rounded-full text-xs">
                    {t}
                  </span>
                ))}
              </div>
            )}

            {result.research.headlines.length > 0 && (
              <div>
                <h4 className="text-sm font-semibold mb-2">Headlines</h4>
                <div className="space-y-2">
                  {result.research.headlines.slice(0, 5).map((h, i) => (
                    <div key={i} className="text-sm">
                      <span className="text-white">{h.title}</span>
                      <span className="text-[#8b8fa3] ml-2">- {h.source}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Revision history */}
        {result.revision_history.length > 1 && (
          <div className="mb-8 bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Revision History</h3>
            <div className="space-y-3">
              {result.revision_history.map((rev: any, i: number) => (
                <div key={i} className="bg-[#0f1117] p-3 rounded text-sm">
                  <div className="flex justify-between">
                    <span>Cycle {rev.cycle}</span>
                    <span className={rev.validator_status === 'APPROVE' ? 'text-[#00c853]' : 'text-[#ffd600]'}>
                      {rev.validator_status}
                    </span>
                  </div>
                  <div className="text-[#8b8fa3] text-xs mt-1">
                    Recommendation: {rev.expert_recommendation} | Confidence: {Math.round(rev.expert_confidence * 100)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Disclaimer */}
        <Disclaimer />
      </div>
    </div>
  );
}
