import type { VisionAnalysis } from '../types';

interface Props {
  screenshots: Record<string, string>;
  visionAnalyses: VisionAnalysis[];
}

const TF_ORDER = ['1D', '1W', '1M', '1Y'];

export default function ChartGallery({ screenshots, visionAnalyses }: Props) {
  const analysisMap: Record<string, VisionAnalysis> = {};
  visionAnalyses.forEach((va) => {
    analysisMap[va.timeframe] = va;
  });

  const timeframes = TF_ORDER.filter((tf) => screenshots[tf]);

  return (
    <div>
      <h2 className="text-xl font-bold mb-4">Chart Analysis</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {timeframes.map((tf) => {
          const analysis = analysisMap[tf];
          const trendColor =
            analysis?.trend.direction === 'BULLISH' ? 'text-[#00c853]' :
            analysis?.trend.direction === 'BEARISH' ? 'text-[#ff1744]' :
            'text-[#ffd600]';

          return (
            <div key={tf} className="bg-[#1e2130] border border-[#2d3148] rounded-lg overflow-hidden">
              {/* Chart image */}
              <div className="relative">
                <img
                  src={screenshots[tf]}
                  alt={`${tf} chart`}
                  className="w-full h-auto"
                  loading="lazy"
                />
                <div className="absolute top-2 left-2 bg-black/70 px-3 py-1 rounded text-sm font-bold">
                  {tf}
                </div>
              </div>

              {/* Analysis summary */}
              {analysis && (
                <div className="p-4 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className={`font-bold ${trendColor}`}>
                      {analysis.trend.direction} ({analysis.trend.strength})
                    </span>
                    <span className="text-sm text-[#8b8fa3]">
                      Confidence: {Math.round(analysis.confidence * 100)}%
                    </span>
                  </div>

                  {/* Indicators */}
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <div className="bg-[#0f1117] p-2 rounded">
                      <div className="text-[#8b8fa3]">EMA</div>
                      <div className={analysis.indicators.ema_alignment === 'BULLISH' ? 'text-[#00c853]' : analysis.indicators.ema_alignment === 'BEARISH' ? 'text-[#ff1744]' : 'text-[#ffd600]'}>
                        {analysis.indicators.ema_alignment}
                      </div>
                    </div>
                    <div className="bg-[#0f1117] p-2 rounded">
                      <div className="text-[#8b8fa3]">RSI</div>
                      <div className={analysis.indicators.rsi.condition === 'OVERBOUGHT' ? 'text-[#ff1744]' : analysis.indicators.rsi.condition === 'OVERSOLD' ? 'text-[#00c853]' : 'text-white'}>
                        {analysis.indicators.rsi.value} ({analysis.indicators.rsi.condition})
                      </div>
                    </div>
                    <div className="bg-[#0f1117] p-2 rounded">
                      <div className="text-[#8b8fa3]">MACD</div>
                      <div className={analysis.indicators.macd.histogram === 'POSITIVE' ? 'text-[#00c853]' : 'text-[#ff1744]'}>
                        {analysis.indicators.macd.histogram}
                      </div>
                    </div>
                  </div>

                  {/* Key levels */}
                  {(analysis.key_levels.support.length > 0 || analysis.key_levels.resistance.length > 0) && (
                    <div className="flex gap-4 text-xs">
                      {analysis.key_levels.support.length > 0 && (
                        <div>
                          <span className="text-[#00c853]">Support: </span>
                          <span className="text-[#8b8fa3]">{analysis.key_levels.support.slice(0, 2).join(', ')}</span>
                        </div>
                      )}
                      {analysis.key_levels.resistance.length > 0 && (
                        <div>
                          <span className="text-[#ff1744]">Resistance: </span>
                          <span className="text-[#8b8fa3]">{analysis.key_levels.resistance.slice(0, 2).join(', ')}</span>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Patterns */}
                  {analysis.patterns.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {analysis.patterns.map((p, i) => (
                        <span key={i} className="px-2 py-0.5 bg-[#2979ff]/20 text-[#2979ff] rounded text-xs">
                          {p}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
