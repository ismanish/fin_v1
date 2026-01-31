import type { ProgressInfo } from '../types';

interface Props {
  progress: ProgressInfo;
  logs: string[];
  status: string;
}

const STEP_LABELS: Record<string, string> = {
  chart_capture: 'Chart Capture',
  vision_analysis: 'Vision Analysis',
  research: 'Research',
  expert_analysis: 'Expert Analysis',
  validation: 'Validation',
};

export default function ProgressTracker({ progress, logs }: Props) {
  const allSteps = ['chart_capture', 'vision_analysis', 'research', 'expert_analysis', 'validation'];

  return (
    <div className="bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-semibold">Pipeline Progress</h3>
        <span className="text-sm text-[#8b8fa3]">{progress.percent}%</span>
      </div>

      {/* Progress bar */}
      <div className="w-full h-2 bg-[#2d3148] rounded-full mb-6 overflow-hidden">
        <div
          className="h-full bg-[#2979ff] rounded-full transition-all duration-500"
          style={{ width: `${progress.percent}%` }}
        />
      </div>

      {/* Steps */}
      <div className="space-y-3 mb-6">
        {allSteps.map((step) => {
          const isCompleted = progress.steps_completed.includes(step);
          const isCurrent = progress.current_step === step;
          const isPending = !isCompleted && !isCurrent;

          return (
            <div key={step} className="flex items-center gap-3">
              <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold
                ${isCompleted ? 'bg-[#00c853] text-white' : ''}
                ${isCurrent ? 'bg-[#2979ff] text-white animate-pulse' : ''}
                ${isPending ? 'bg-[#2d3148] text-[#8b8fa3]' : ''}
              `}>
                {isCompleted ? '\u2713' : isCurrent ? '\u25B6' : '\u25CB'}
              </div>
              <span className={`text-sm ${isCompleted ? 'text-[#00c853]' : isCurrent ? 'text-white' : 'text-[#8b8fa3]'}`}>
                {STEP_LABELS[step] || step}
              </span>
            </div>
          );
        })}
      </div>

      {/* Log feed */}
      <div className="mt-4">
        <h4 className="text-sm text-[#8b8fa3] mb-2">Live Logs</h4>
        <div className="bg-[#0f1117] rounded p-3 max-h-48 overflow-y-auto font-mono text-xs text-[#8b8fa3] space-y-1">
          {logs.length === 0 ? (
            <p>Waiting for logs...</p>
          ) : (
            logs.slice(-20).map((log, i) => (
              <div key={i} className={log.includes('ERROR') ? 'text-[#ff1744]' : ''}>
                {log}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
