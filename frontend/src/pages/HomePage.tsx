import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import TickerInput from '../components/TickerInput';
import Disclaimer from '../components/Disclaimer';
import { startScout, listJobs } from '../services/api';
import type { JobListItem } from '../types';

export default function HomePage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [jobs, setJobs] = useState<JobListItem[]>([]);

  useEffect(() => {
    listJobs().then(setJobs).catch(() => {});
  }, []);

  const handleSubmit = async (ticker: string, includeResearch: boolean) => {
    setLoading(true);
    setError('');
    try {
      const result = await startScout(ticker, includeResearch);
      navigate(`/job/${result.job_id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to start scout');
    } finally {
      setLoading(false);
    }
  };

  const statusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'text-[#00c853]';
      case 'failed': return 'text-[#ff1744]';
      case 'running': return 'text-[#2979ff]';
      default: return 'text-[#8b8fa3]';
    }
  };

  return (
    <div className="min-h-screen bg-[#0f1117]">
      <div className="max-w-4xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold mb-2">Stock Market Opportunity Scout</h1>
          <p className="text-[#8b8fa3]">
            AI-powered multi-timeframe chart analysis with expert validation
          </p>
        </div>

        {/* Scout input */}
        <div className="bg-[#1a1d29] border border-[#2d3148] rounded-lg p-6 mb-6">
          <TickerInput onSubmit={handleSubmit} loading={loading} />
          {error && (
            <div className="mt-3 text-sm text-[#ff1744] bg-[#ff1744]/10 p-3 rounded">
              {error}
            </div>
          )}
        </div>

        {/* Disclaimer */}
        <div className="mb-6">
          <Disclaimer />
        </div>

        {/* Job history */}
        {jobs.length > 0 && (
          <div className="bg-[#1a1d29] border border-[#2d3148] rounded-lg p-6">
            <h2 className="text-lg font-semibold mb-4">Recent Jobs</h2>
            <div className="space-y-2">
              {jobs.slice(0, 10).map((job) => (
                <div
                  key={job.job_id}
                  onClick={() => {
                    if (job.status === 'completed') {
                      navigate(`/results/${job.job_id}`);
                    } else {
                      navigate(`/job/${job.job_id}`);
                    }
                  }}
                  className="flex items-center justify-between p-3 bg-[#1e2130] rounded cursor-pointer
                             hover:border-[#2979ff] border border-transparent transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-lg">{job.ticker}</span>
                    <span className={`text-sm font-semibold ${statusColor(job.status)}`}>
                      {job.status.toUpperCase()}
                    </span>
                  </div>
                  <div className="flex items-center gap-4">
                    {job.status === 'running' && (
                      <div className="w-24 h-2 bg-[#2d3148] rounded-full overflow-hidden">
                        <div className="h-full bg-[#2979ff] rounded-full" style={{ width: `${job.percent}%` }} />
                      </div>
                    )}
                    <span className="text-xs text-[#8b8fa3]">
                      {new Date(job.created_at).toLocaleString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
