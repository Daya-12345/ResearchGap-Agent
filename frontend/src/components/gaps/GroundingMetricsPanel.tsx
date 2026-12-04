import React from 'react';
import { ShieldCheck, Info } from 'lucide-react';
import type { GroundingMetrics } from '../../types/researchGap';

interface GroundingMetricsPanelProps {
  metrics: GroundingMetrics | null | undefined;
}

const MetricRow = ({ label, value, tooltip, isScore = false }: { label: string, value: string | number, tooltip: string, isScore?: boolean }) => (
  <div className="flex items-center justify-between py-1.5 border-b border-slate-700/50 last:border-0 group relative">
    <div className="flex items-center gap-1.5">
      <span className="text-xs text-slate-400">{label}</span>
      <div className="relative flex items-center justify-center">
        <Info className="h-3 w-3 text-slate-500 cursor-help" />
        <div className="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 hidden group-hover:block w-48 p-2 bg-slate-800 border border-slate-700 text-[10px] text-slate-300 rounded shadow-lg z-10 text-center">
          {tooltip}
          <div className="absolute left-1/2 -translate-x-1/2 top-full w-0 h-0 border-x-4 border-x-transparent border-t-4 border-t-slate-700"></div>
        </div>
      </div>
    </div>
    <span className={`text-xs font-semibold ${isScore ? 'text-amber-400' : 'text-slate-200'}`}>
      {value}
    </span>
  </div>
);

const formatPercent = (val: number) => `${Math.round(val * 100)}%`;

export const GroundingMetricsPanel: React.FC<GroundingMetricsPanelProps> = ({ metrics }) => {
  if (!metrics) return null;

  return (
    <div className="glass-panel p-4 rounded-xl border-indigo-500/30 bg-indigo-950/20 mt-6">
      <h5 className="text-xs font-semibold uppercase tracking-wider text-indigo-400 flex items-center gap-2 mb-3">
        <ShieldCheck className="h-4 w-4" />
        Evidence Grounding
      </h5>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-1">
        <MetricRow 
          label="Grounding Score" 
          value={formatPercent(metrics.grounding_score)} 
          tooltip="Combined score measuring how strongly this identified gap is supported by validated evidence from the analyzed papers." 
          isScore 
        />
        <MetricRow 
          label="Evidence Coverage" 
          value={formatPercent(metrics.evidence_coverage)} 
          tooltip="Proportion of the final gap's expected substantive claims that have supporting evidence." 
        />
        <MetricRow 
          label="Citation Support" 
          value={formatPercent(metrics.citation_support)} 
          tooltip="Percentage of returned evidence items actually supported by retrieved paper text (filtering out hallucinations)." 
        />
        <MetricRow 
          label="Retrieval Relevance" 
          value={formatPercent(metrics.retrieval_relevance)} 
          tooltip="Average semantic relevance score of the retrieved evidence chunks." 
        />
        <MetricRow 
          label="Cross-Paper Support" 
          value={formatPercent(metrics.cross_paper_support)} 
          tooltip="Measures whether the gap is supported by evidence from multiple distinct papers." 
        />
        <MetricRow 
          label="Potential Conflict Indicator" 
          value={metrics.contradiction_indicator || 'None'} 
          tooltip="Keyword-based heuristic that flags possible conflicting statements in the cross-paper synthesis. It does not establish a scientifically validated contradiction." 
        />
      </div>
    </div>
  );
};
