import React from 'react';
import { Lightbulb, Activity, Database, Crosshair, Layers, BookOpen, Search, AlertCircle, FileSearch, ArrowRight } from 'lucide-react';
import type { DeepResearchGapDetails } from '../../types/researchGap';
import { GroundingMetricsPanel } from './GroundingMetricsPanel';

interface DeepGapDetailsPanelProps {
  details: DeepResearchGapDetails;
}

const SectionWrapper = ({ icon: Icon, title, children }: { icon: any, title: string, children: React.ReactNode }) => (
  <div className="space-y-2">
    <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
      <Icon className="h-3.5 w-3.5 text-amber-400" />
      {title}
    </h5>
    <div className="glass-panel p-4 rounded-xl text-sm text-slate-200 leading-relaxed bg-slate-900/40">
      {children}
    </div>
  </div>
);

export const DeepGapDetailsPanel: React.FC<DeepGapDetailsPanelProps> = ({ details }) => {
  return (
    <div className="space-y-6 animate-fade-in-up mt-6 border-t border-slate-800/50 pt-6">
      
      {details.grounding_metrics && (
        <GroundingMetricsPanel metrics={details.grounding_metrics} />
      )}

      {/* Evidence Trace Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <SectionWrapper icon={BookOpen} title="Problem Statement">
          {details.problem_statement}
        </SectionWrapper>
        <SectionWrapper icon={Search} title="Existing Literature Shows">
          {details.existing_literature_shows}
        </SectionWrapper>
      </div>

      <div className="glass-panel p-4 rounded-xl bg-indigo-900/10 border-indigo-500/20">
        <h5 className="text-xs font-semibold uppercase tracking-wider text-indigo-400 flex items-center gap-1.5 mb-3">
          <Layers className="h-4 w-4" />
          Cross-Paper Synthesis & Missing Area
        </h5>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 relative">
          <div className="text-sm text-slate-300 pr-4">
            <span className="font-semibold text-slate-400 block mb-1">Synthesis:</span>
            {details.cross_paper_synthesis}
          </div>
          <div className="hidden md:block absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 text-slate-700">
            <ArrowRight className="h-5 w-5" />
          </div>
          <div className="text-sm text-slate-300 pl-0 md:pl-4 border-t border-slate-700 md:border-t-0 md:border-l md:border-slate-700 pt-4 md:pt-0">
             <span className="font-semibold text-amber-400 block mb-1">What is Missing:</span>
            {details.what_is_missing}
          </div>
        </div>
      </div>

      <SectionWrapper icon={AlertCircle} title="Why This Matters">
        {details.why_this_matters}
      </SectionWrapper>

      {/* Proposal */}
      <div className="glass-panel p-5 rounded-xl border-amber-500/30 bg-amber-950/10 shadow-[0_0_15px_rgba(245,158,11,0.05)] space-y-5">
        <div>
           <h5 className="text-[13px] font-bold uppercase tracking-wider text-amber-400 flex items-center gap-2 mb-2">
            <Lightbulb className="h-4 w-4" />
            Proposed Research Direction
          </h5>
          <p className="text-sm text-amber-100/90 leading-relaxed">{details.proposed_direction}</p>
        </div>
        
        {details.step_by_step_plan.length > 0 && (
          <div className="space-y-2 mt-4 pt-4 border-t border-amber-500/20">
             <h6 className="text-xs font-semibold uppercase tracking-wider text-amber-500/70">Step-by-Step Plan</h6>
             <ul className="space-y-2">
                {details.step_by_step_plan.map((step, idx) => (
                  <li key={idx} className="flex gap-2 text-sm text-slate-300 items-start">
                    <span className="flex-shrink-0 h-5 w-5 rounded-full bg-amber-500/10 text-amber-400 flex items-center justify-center text-[10px] font-bold mt-0.5">
                      {idx + 1}
                    </span>
                    <span className="pt-0.5">{step}</span>
                  </li>
                ))}
             </ul>
          </div>
        )}
      </div>

      {/* Suggested Requirements */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {details.suggested_methodology && (
          <div className="glass-panel p-4 rounded-xl text-sm">
            <h6 className="text-xs font-semibold text-slate-400 flex items-center gap-1.5 mb-2"><Crosshair className="h-3 w-3 text-cyan-400"/> Methodology</h6>
            <span className="text-slate-300">{details.suggested_methodology}</span>
          </div>
        )}
        {details.suggested_datasets.length > 0 && (
          <div className="glass-panel p-4 rounded-xl text-sm">
            <h6 className="text-xs font-semibold text-slate-400 flex items-center gap-1.5 mb-2"><Database className="h-3 w-3 text-emerald-400"/> Datasets</h6>
            <ul className="list-disc pl-4 text-slate-300 space-y-1">
              {details.suggested_datasets.map((d, i) => <li key={i}>{d}</li>)}
            </ul>
          </div>
        )}
        {details.evaluation_metrics.length > 0 && (
          <div className="glass-panel p-4 rounded-xl text-sm">
            <h6 className="text-xs font-semibold text-slate-400 flex items-center gap-1.5 mb-2"><Activity className="h-3 w-3 text-rose-400"/> Metrics</h6>
            <ul className="list-disc pl-4 text-slate-300 space-y-1">
              {details.evaluation_metrics.map((m, i) => <li key={i}>{m}</li>)}
            </ul>
          </div>
        )}
      </div>

       {details.uncertainty_notes && (
          <div className="text-xs text-slate-400 italic bg-slate-900/30 p-3 rounded-lg border border-slate-700/50 flex items-start gap-2">
            <FileSearch className="h-4 w-4 text-slate-500 flex-shrink-0" />
            <span><strong className="text-slate-300">Uncertainty / Caveat:</strong> {details.uncertainty_notes}</span>
          </div>
        )}
    </div>
  );
};
