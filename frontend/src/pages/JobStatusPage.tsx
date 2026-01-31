import { useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import ProgressTracker from '../components/ProgressTracker';
import { getJobStatus } from '../services/api';

export default function JobStatusPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();

  const { data: status, error } = useQuery({
    queryKey: ['jobStatus', jobId],
    queryFn: () => getJobStatus(jobId!),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 2000;
      if (data.status === 'completed' || data.status === 'failed') return false;
      return 2000;
    },
    enabled: !!jobId,
  });

  useEffect(() => {
    if (status?.status === 'completed') {
      navigate(`/results/${jobId}`, { replace: true });
    }
  }, [status?.status, jobId, navigate]);

  if (error) {
    return (
      <div className="min-h-screen bg-[#0f1117] flex items-center justify-center">
        <div className="bg-[#1e2130] border border-[#ff1744]/30 rounded-lg p-6 max-w-md">
          <h2 className="text-lg font-bold text-[#ff1744] mb-2">Error</h2>
          <p className="text-[#8b8fa3]">Failed to fetch job status. The job may not exist.</p>
          <button
            onClick={() => navigate('/')}
            className="mt-4 px-4 py-2 bg-[#2979ff] rounded text-white"
          >
            Back to Home
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0f1117]">
      <div className="max-w-3xl mx-auto px-4 py-8">
        <button
          onClick={() => navigate('/')}
          className="text-[#2979ff] text-sm mb-4 hover:underline"
        >
          &larr; Back to Home
        </button>

        <div className="mb-6">
          <h1 className="text-2xl font-bold">
            Scouting {status?.ticker || '...'}
          </h1>
          <p className="text-sm text-[#8b8fa3]">Job ID: {jobId}</p>
        </div>

        {status?.status === 'failed' ? (
          <div className="bg-[#ff1744]/10 border border-[#ff1744]/30 rounded-lg p-6">
            <h2 className="text-lg font-bold text-[#ff1744] mb-2">Job Failed</h2>
            <p className="text-[#8b8fa3] mb-4">The scouting pipeline encountered an error.</p>
            {status.logs.length > 0 && (
              <div className="bg-[#0f1117] rounded p-3 font-mono text-xs text-[#8b8fa3] max-h-64 overflow-y-auto">
                {status.logs.map((log, i) => (
                  <div key={i} className={log.includes('ERROR') ? 'text-[#ff1744]' : ''}>{log}</div>
                ))}
              </div>
            )}
            <button
              onClick={() => navigate('/')}
              className="mt-4 px-4 py-2 bg-[#2979ff] rounded text-white"
            >
              Try Again
            </button>
          </div>
        ) : (
          <ProgressTracker
            progress={status?.progress || { current_step: '', steps_completed: [], steps_remaining: [], percent: 0 }}
            logs={status?.logs || []}
            status={status?.status || 'queued'}
          />
        )}
      </div>
    </div>
  );
}
