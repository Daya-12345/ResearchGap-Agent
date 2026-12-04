import React from 'react';
import { Sparkles, Loader2, CheckCircle2, FileText, AlertCircle, XCircle } from 'lucide-react';
import type { OperationProgress } from '../../api/operationsApi';

interface BatchAnalysisHeaderProps {
  totalPapers: number;
  extractedPapersCount: number;
  analyzedPapersCount: number;
  failedAnalysesCount: number;
  isBatchAnalyzing: boolean;
  batchProgress?: OperationProgress | null;
  lastBatchOperation?: import('../../api/operationsApi').OperationRead | null;
  onAnalyzeAll: () => void;
  onCancel?: () => void;
}

export const BatchAnalysisHeader: React.FC<BatchAnalysisHeaderProps> = ({
  totalPapers,
  extractedPapersCount,
  analyzedPapersCount,
  failedAnalysesCount,
  isBatchAnalyzing,
  batchProgress,
  lastBatchOperation,
  onAnalyzeAll,
  onCancel,
}) => {
  const [showPerf, setShowPerf] = React.useState(false);
  const [elapsedSeconds, setElapsedSeconds] = React.useState(0);
  const canAnalyze = extractedPapersCount > 0 && !isBatchAnalyzing;

  React.useEffect(() => {
    let interval: ReturnType<typeof setInterval>;
    if (isBatchAnalyzing) {
      interval = setInterval(() => {
        if (lastBatchOperation?.created_at) {
          const start = new Date(lastBatchOperation.created_at + (lastBatchOperation.created_at.endsWith('Z') ? '' : 'Z')).getTime();
          const now = Date.now();
          setElapsedSeconds(Math.max(0, Math.floor((now - start) / 1000)));
        } else {
          setElapsedSeconds((prev) => prev + 1);
        }
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => clearInterval(interval);
  }, [isBatchAnalyzing, lastBatchOperation?.created_at]);

  const formatTime = (totalSeconds: number) => {
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className="glass-card rounded-xl p-6 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2 font-heading">
            <Sparkles className="h-5 w-5 text-indigo-400" />
            Structured Paper Analysis Workspace
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Extract objectives, methodology, datasets, algorithms, key findings, limitations, and future work using AI.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          <button
            onClick={onAnalyzeAll}
            disabled={!canAnalyze}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 gradient-btn text-white text-sm font-medium rounded-lg disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none disabled:shadow-none flex-shrink-0"
          >
            {isBatchAnalyzing ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin text-white" />
                <span>
                  {batchProgress
                    ? `Analyzing (${batchProgress.completed}/${batchProgress.total})...`
                    : 'Analyzing All Papers...'}
                </span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4 text-indigo-200" />
                <span>Analyze All Papers ({extractedPapersCount})</span>
              </>
            )}
          </button>

          {isBatchAnalyzing && onCancel && (
            <button
              onClick={onCancel}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 text-sm font-medium rounded-lg transition-all duration-200 border border-rose-500/20 flex-shrink-0"
              title="Cancel ongoing batch paper analysis"
            >
              <XCircle className="h-4 w-4 text-rose-400" />
              <span>Cancel</span>
            </button>
          )}
        </div>
      </div>

      {/* Live Batch Progress Banner */}
      {isBatchAnalyzing && batchProgress && (
        <div className="bg-indigo-950/30 border border-indigo-500/25 rounded-xl p-4 space-y-3 animate-fade-in-up">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-2">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
              <span className="font-semibold text-white">
                Batch Analysis — {batchProgress.completed}/{batchProgress.total} completed
              </span>
            </div>
            <div className="flex flex-col items-end">
              <span className="text-xs text-indigo-300 font-medium font-mono">
                {Math.round((batchProgress.completed / (batchProgress.total || 1)) * 100)}%
              </span>
              <span className="text-[10px] text-slate-400">
                Elapsed: {formatTime(elapsedSeconds)} | Est: ~30-40s per paper
              </span>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="w-full h-2.5 bg-slate-800/60 rounded-full overflow-hidden">
            <div
              className="h-full bg-indigo-500 rounded-full transition-all duration-500 ease-out progress-bar-striped progress-bar-glow"
              style={{
                width: `${Math.min(100, (batchProgress.completed / (batchProgress.total || 1)) * 100)}%`,
              }}
            />
          </div>

          {/* Currently processing paper indicator */}
          {batchProgress.current_paper_title && (
            <div className="flex flex-col gap-1.5 mt-2 text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <span className="text-indigo-400 font-semibold flex items-center gap-1">
                  <Loader2 className="h-3 w-3 animate-spin" /> Analyzing:
                </span>
                <span className="font-medium text-white">
                  Paper {batchProgress.current_index} of {batchProgress.total}
                </span>
                <span className="text-slate-600">•</span>
                <span className="truncate text-slate-200 font-mono text-[11px]" title={batchProgress.current_paper_title}>
                  {batchProgress.current_paper_title}
                </span>
              </div>
              
              {/* Detailed Real-time Status */}
              {batchProgress.current_status && (
                <div className="flex items-center gap-2 pl-[86px]">
                  <span className="text-emerald-400 font-mono text-[11px] animate-pulse">
                    {batchProgress.current_status}
                  </span>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-slate-800/50 text-xs">
        {[
          { icon: <FileText className="h-4 w-4 text-slate-400" />, label: 'Total Papers', value: totalPapers, color: 'text-white' },
          { icon: <CheckCircle2 className="h-4 w-4 text-emerald-400" />, label: 'Text Extracted', value: extractedPapersCount, color: 'text-emerald-400' },
          { icon: <Sparkles className="h-4 w-4 text-indigo-400" />, label: 'AI Analyzed', value: analyzedPapersCount, color: 'text-indigo-400' },
          { icon: <AlertCircle className="h-4 w-4 text-amber-400" />, label: 'Pending / Failed', value: failedAnalysesCount > 0 ? `${totalPapers - analyzedPapersCount} (${failedAnalysesCount} failed)` : totalPapers - analyzedPapersCount, color: 'text-amber-400' },
        ].map((metric) => (
          <div key={metric.label} className="flex items-center gap-2 text-slate-400 glass-panel p-2.5 rounded-lg hover-lift-sm transition-all duration-200">
            <div className="flex-shrink-0">{metric.icon}</div>
            <div>
              <span className="text-slate-500 block text-[10px] uppercase font-semibold">{metric.label}</span>
              <span className={`font-bold ${metric.color} text-sm font-heading`}>{metric.value}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Performance Details Expandable Section */}
      {lastBatchOperation && lastBatchOperation.duration_ms && !isBatchAnalyzing && (
        <div className="pt-2 border-t border-slate-800/50">
          <button 
            onClick={() => setShowPerf(!showPerf)}
            className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-300 transition-colors"
          >
            <Sparkles className="h-3 w-3" />
            {showPerf ? 'Hide' : 'Show'} Performance Details
          </button>
          
          {showPerf && (
            <div className="mt-3 bg-slate-900/50 rounded-lg p-3 text-xs text-slate-300 space-y-2 font-mono">
              <div className="flex justify-between">
                <span>Total Processing Time:</span>
                <span className="text-white">{(lastBatchOperation.duration_ms / 1000).toFixed(2)}s</span>
              </div>
              {lastBatchOperation.metadata && typeof lastBatchOperation.metadata.average_per_paper_ms === 'number' && (
                <div className="flex justify-between">
                  <span>Average Per-Paper:</span>
                  <span className="text-white">{(lastBatchOperation.metadata.average_per_paper_ms / 1000).toFixed(2)}s</span>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
