import React from 'react';
import { FileText, Tag } from 'lucide-react';
import type { EvidenceItem } from '../../types';

interface EvidencePanelProps {
  evidence: EvidenceItem[];
}

const EVIDENCE_TYPE_CONFIG: Record<string, { bg: string; text: string; border: string }> = {
  LIMITATION: {
    bg: 'bg-amber-500/10',
    text: 'text-amber-400',
    border: 'border-amber-500/20',
  },
  FUTURE_WORK: {
    bg: 'bg-violet-500/10',
    text: 'text-violet-400',
    border: 'border-violet-500/20',
  },
  METHOD_DATASET_MISSING: {
    bg: 'bg-rose-500/10',
    text: 'text-rose-400',
    border: 'border-rose-500/20',
  },
  SEMANTIC_SNIPPET: {
    bg: 'bg-indigo-500/10',
    text: 'text-indigo-400',
    border: 'border-indigo-500/20',
  },
};

const DEFAULT_EVIDENCE_STYLE = {
  bg: 'bg-slate-500/10',
  text: 'text-slate-400',
  border: 'border-slate-500/20',
};

export const EvidencePanel: React.FC<EvidencePanelProps> = ({ evidence }) => {
  if (!evidence || evidence.length === 0) {
    return (
      <div className="text-xs text-slate-500 italic p-3 glass-panel rounded-lg">
        No supporting evidence available for this gap.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
        <FileText className="h-3.5 w-3.5 text-amber-400" />
        Supporting Evidence ({evidence.length})
      </h5>
      <div className="space-y-2">
        {evidence.map((item, idx) => {
          const typeConfig = EVIDENCE_TYPE_CONFIG[item.evidence_type] || DEFAULT_EVIDENCE_STYLE;

          return (
            <div
              key={`${item.paper_id}-${idx}`}
              className="glass-panel rounded-lg p-3 space-y-2 hover:bg-slate-900/60 transition-colors duration-200"
            >
              {/* Paper title and evidence type */}
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className="text-xs font-medium text-slate-300 flex items-center gap-1.5 min-w-0">
                  <FileText className="h-3 w-3 text-slate-500 flex-shrink-0" />
                  <span className="truncate" title={item.paper_title}>
                    {item.paper_title}
                  </span>
                  {item.section_location && (
                    <span className="ml-2 text-[10px] bg-slate-800/80 text-slate-400 px-1.5 py-0.5 rounded shadow-sm">
                      Section: {item.section_location}
                    </span>
                  )}
                </span>
                <span
                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wide border ${typeConfig.bg} ${typeConfig.text} ${typeConfig.border}`}
                >
                  <Tag className="h-2.5 w-2.5" />
                  {item.evidence_type.replace(/_/g, ' ')}
                </span>
              </div>
              {/* Text snippet */}
              <blockquote className="text-xs text-slate-400 leading-relaxed pl-3 border-l-2 border-indigo-500/30 italic">
                "{item.text_snippet || 'No snippet available.'}"
              </blockquote>
              {item.explanation && (
                <div className="text-[11px] text-slate-500 mt-1 pl-3">
                  <span className="font-semibold text-slate-400">Synthesis Note:</span> {item.explanation}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
