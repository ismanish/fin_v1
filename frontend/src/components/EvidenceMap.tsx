import type { EvidenceMapEntry } from '../types';

interface Props {
  evidenceMap: EvidenceMapEntry[];
}

export default function EvidenceMap({ evidenceMap }: Props) {
  if (!evidenceMap || evidenceMap.length === 0) return null;

  return (
    <div className="bg-[#1e2130] border border-[#2d3148] rounded-lg p-6">
      <h3 className="text-lg font-semibold mb-4">Evidence Map</h3>
      <div className="space-y-4">
        {evidenceMap.map((entry, i) => (
          <div key={i} className="bg-[#0f1117] p-4 rounded">
            <div className="font-semibold text-[#2979ff] mb-2">{entry.claim}</div>
            {entry.sources.length > 0 && (
              <div className="flex flex-wrap gap-1 mb-2">
                {entry.sources.map((s, j) => (
                  <span key={j} className="px-2 py-0.5 bg-[#2979ff]/10 text-[#2979ff] rounded text-xs">
                    {s}
                  </span>
                ))}
              </div>
            )}
            {entry.evidence && entry.evidence.length > 0 && (
              <ul className="space-y-1">
                {entry.evidence.map((ev, j) => (
                  <li key={j} className="text-sm text-[#8b8fa3]">
                    <span className="text-[#ffd600]">[{ev.source}]</span> {ev.observation}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
