export default function Disclaimer() {
  return (
    <div className="bg-[#ffd600]/10 border border-[#ffd600]/30 rounded-lg p-4">
      <div className="flex items-start gap-2">
        <span className="text-[#ffd600] text-lg font-bold shrink-0">!</span>
        <div className="text-sm text-[#8b8fa3]">
          <p className="font-semibold text-[#ffd600] mb-1">DISCLAIMER</p>
          <p>
            This application is for <strong>EDUCATIONAL</strong> and <strong>INFORMATIONAL</strong> purposes only.
            It does NOT constitute financial, investment, or trading advice.
          </p>
          <ul className="mt-2 space-y-1 list-disc list-inside">
            <li>Past performance does not guarantee future results</li>
            <li>AI analysis may contain errors or inaccuracies</li>
            <li>Always do your own research (DYOR)</li>
            <li>Consult a licensed financial advisor</li>
            <li>Trading involves substantial risk of loss</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
