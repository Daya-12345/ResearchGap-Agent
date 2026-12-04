import React from 'react';
import { Compass, Loader2, RotateCw, FileText, Clock, XCircle } from 'lucide-react';
import type { ResearchGapReportRead } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { formatDateTime } from '../../utils/date';

interface GapReportHeaderProps {
  report: ResearchGapReportRead;
  isDetecting: boolean;
  lastOperation?: import('../../api/operationsApi').OperationRead | null;
  onRedetect: () => void;
  onCancel?: () => void;
}

export const GapReportHeader: React.FC<GapReportHeaderProps> = ({
  report,
  isDetecting,
  lastOperation,
  onRedetect,
  onCancel,
}) => {
  const [showPerf, setShowPerf] = React.useState(false);
  const gapCount = report.gaps?.length ?? 0;
  const reportDate = formatDateTime(report.updated_at);

  return (
    <div className="glass-card rounded-xl p-6 space-y-4">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-lg text-amber-400 flex-shrink-0 shadow-[0_0_12px_rgba(245,158,11,0.1)]">
            <Compass className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white tracking-tight font-heading">
              Research Gap Report
            </h3>
            <div className="flex items-center gap-3 text-xs text-slate-400 mt-1 flex-wrap">
              <StatusBadge status={report.status} />
              <span className="flex items-center gap-1">
                <FileText className="h-3 w-3" />
                {report.total_papers_analyzed} papers analyzed
              </span>
              <span className="text-slate-600">•</span>
              <span>{gapCount} gap{gapCount !== 1 ? 's' : ''} detected</span>
              <span className="text-slate-600">•</span>
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {reportDate}
              </span>
            </div>
          </div>
        </div>

        {/* Re-detect & Cancel Buttons */}
        <div className="flex items-center gap-2 flex-shrink-0">
          <button
            onClick={onRedetect}
            disabled={isDetecting}
            className="inline-flex items-center gap-1.5 px-4 py-2 gradient-btn-amber text-white text-xs font-medium rounded-lg disabled:opacity-40 disabled:cursor-not-allowed disabled:transform-none disabled:shadow-none flex-shrink-0"
          >
            {isDetecting ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Detecting...</span>
              </>
            ) : (
              <>
                <RotateCw className="h-3.5 w-3.5" />
                <span>Re-detect Gaps</span>
              </>
            )}
          </button>

          {isDetecting && onCancel && (
            <button
              onClick={onCancel}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 text-xs font-medium rounded-lg transition-all duration-200 border border-rose-500/20 flex-shrink-0"
              title="Cancel ongoing gap detection"
            >
              <XCircle className="h-3.5 w-3.5" />
              <span>Cancel</span>
            </button>
          )}
        </div>
      </div>

      {/* Report Summary */}
      {report.summary && (
        <div className="glass-panel p-4 rounded-lg">
          <p className="text-sm text-slate-300 leading-relaxed">{report.summary}</p>
        </div>
      )}

      {/* Performance Details Expandable Section */}
      {lastOperation && lastOperation.duration_ms && !isDetecting && (
        <div className="pt-2 border-t border-slate-800/50">
          <button 
            onClick={() => setShowPerf(!showPerf)}
            className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-300 transition-colors"
          >
            <Compass className="h-3 w-3" />
            {showPerf ? 'Hide' : 'Show'} Performance Details
          </button>
          
          {showPerf && (
            <div className="mt-3 bg-slate-900/50 rounded-lg p-3 text-xs text-slate-300 space-y-2 font-mono">
              <div className="flex justify-between">
                <span>Total Processing Time:</span>
                <span className="text-white">{(lastOperation.duration_ms / 1000).toFixed(2)}s</span>
              </div>
              {lastOperation.stage_timings && lastOperation.stage_timings.candidate_generation_ms && (
                <div className="flex justify-between">
                  <span>Candidate Generation:</span>
                  <span className="text-white">{(lastOperation.stage_timings.candidate_generation_ms / 1000).toFixed(2)}s</span>
                </div>
              )}
              {lastOperation.stage_timings && lastOperation.stage_timings.evidence_retrieval_ms !== undefined && (
                <div className="flex justify-between">
                  <span>Evidence Retrieval:</span>
                  <span className="text-white">{(lastOperation.stage_timings.evidence_retrieval_ms / 1000).toFixed(2)}s</span>
                </div>
              )}
              {lastOperation.stage_timings && lastOperation.stage_timings.synthesis_ms !== undefined && (
                <div className="flex justify-between">
                  <span>Deep Gap Synthesis:</span>
                  <span className="text-white">{(lastOperation.stage_timings.synthesis_ms / 1000).toFixed(2)}s</span>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
