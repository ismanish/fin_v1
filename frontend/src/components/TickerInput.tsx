import { useState } from 'react';

interface Props {
  onSubmit: (ticker: string, includeResearch: boolean) => void;
  loading: boolean;
}

export default function TickerInput({ onSubmit, loading }: Props) {
  const [ticker, setTicker] = useState('');
  const [includeResearch, setIncludeResearch] = useState(true);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (ticker.trim()) {
      onSubmit(ticker.trim().toUpperCase(), includeResearch);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div className="flex gap-3">
        <input
          type="text"
          value={ticker}
          onChange={(e) => setTicker(e.target.value.toUpperCase())}
          placeholder="Enter ticker (e.g., AAPL)"
          maxLength={10}
          className="flex-1 px-4 py-3 bg-[#1e2130] border border-[#2d3148] rounded-lg text-white text-lg
                     placeholder:text-[#8b8fa3] focus:outline-none focus:border-[#2979ff] transition-colors"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !ticker.trim()}
          className="px-8 py-3 bg-[#2979ff] hover:bg-[#1565c0] disabled:bg-[#2d3148] disabled:cursor-not-allowed
                     text-white font-semibold rounded-lg transition-colors text-lg"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Scouting...
            </span>
          ) : (
            'Run Scout'
          )}
        </button>
      </div>
      <label className="flex items-center gap-2 text-sm text-[#8b8fa3] cursor-pointer">
        <input
          type="checkbox"
          checked={includeResearch}
          onChange={(e) => setIncludeResearch(e.target.checked)}
          className="w-4 h-4 accent-[#2979ff]"
        />
        Include web research (news, analyst ratings)
      </label>
    </form>
  );
}
