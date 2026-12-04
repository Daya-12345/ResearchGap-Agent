import React, { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import type { ResearchGapRead } from '../../types';
import { CategoryBadge } from './CategoryBadge';
import { ImpactScoreIndicator } from './ImpactScoreIndicator';
import { EvidencePanel } from './EvidencePanel';
import { SuggestedDirections } from './SuggestedDirections';
import { DeepGapDetailsPanel } from './DeepGapDetailsPanel';

interface GapCardProps {
  gap: ResearchGapRead;
  index: number;
}

export const GapCard: React.FC<GapCardProps> = ({ gap, index }) => {
  const [isExpanded, setIsExpanded] = useState<boolean>(false);

  const evidenceCount = gap.supporting_evidence?.length ?? 0;
  const directionsCount = gap.suggested_directions?.length ?? 0;

  return (
    <div className="glass-card rounded-xl overflow-hidden transition-all duration-300 hover-glow-amber animate-fade-in-up"
      style={{ animationDelay: `${index * 0.05}s` }}
    >
      {/* Card Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full p-5 flex items-start sm:items-center justify-between gap-4 text-left hover:bg-slate-800/20 transition-all duration-200"
      >
        <div className="flex items-start gap-3 min-w-0 flex-1">
          {/* Gap Index Number */}
          <div className="flex-shrink-0 h-8 w-8 rounded-lg bg-amber-500/10 border border-amber-500/20 flex items-center justify-center shadow-[0_0_8px_rgba(245,158,11,0.1)]">
            <span className="text-xs font-bold text-amber-400">{index + 1}</span>
          </div>

          <div className="min-w-0 flex-1 space-y-2">
            <h4 className="font-semibold text-white text-sm tracking-tight leading-snug font-heading">
              {gap.title}
            </h4>
            <div className="flex items-center gap-2 flex-wrap">
              <CategoryBadge category={gap.category} />
              <span className="text-[10px] text-slate-500">
                {evidenceCount} evidence · {directionsCount} direction{directionsCount !== 1 ? 's' : ''}
              </span>
            </div>
          </div>
        </div>

        {/* Right Side: Calculated Evidence Grounding Score + Expand Toggle */}
        <div className="flex items-center gap-3 flex-shrink-0">
          <ImpactScoreIndicator 
            score={
              gap.gap_details?.grounding_metrics?.grounding_score !== undefined &&
              gap.gap_details?.grounding_metrics?.grounding_score !== null
                ? gap.gap_details.grounding_metrics.grounding_score
                : gap.impact_score
            } 
          />
          <div className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800/60 rounded-lg transition-all duration-200">
            {isExpanded ? (
              <ChevronUp className="h-4 w-4" />
            ) : (
              <ChevronDown className="h-4 w-4" />
            )}
          </div>
        </div>
      </button>

      {/* Expanded Detail View */}
      {isExpanded && (
        <div className="border-t border-slate-800/50 bg-slate-950/30 p-6 space-y-6 animate-expand-down">
          {/* Description */}
          <div className="space-y-2">
            <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Gap Summary
            </h5>
            <div className="glass-panel p-4 rounded-xl text-sm text-slate-200 leading-relaxed hover:bg-slate-900/60 transition-colors duration-200">
              {gap.description || 'No detailed description available.'}
            </div>
          </div>

          {/* Supporting Evidence */}
          <EvidencePanel evidence={gap.supporting_evidence || []} />

          {/* Legacy Suggested Directions (only show if deep details are absent to avoid duplication) */}
          {!gap.gap_details && (
            <SuggestedDirections directions={gap.suggested_directions || []} />
          )}

          {/* Deep Phase 15B Details */}
          {gap.gap_details && (
            <DeepGapDetailsPanel details={gap.gap_details} />
          )}
        </div>
      )}
    </div>
  );
};
