import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Compass, Loader2, Sparkles, ArrowRight, XCircle } from 'lucide-react';
import { useResearchGaps } from '../hooks/useResearchGaps';
import { GapReportHeader } from '../components/gaps/GapReportHeader';
import { GapCard } from '../components/gaps/GapCard';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { AlertBanner } from '../components/common/AlertBanner';
import { EmptyState } from '../components/common/EmptyState';

interface ResearchGapsWorkspaceViewProps {
  projectId: string;
  analyzedPapersCount: number;
  onRefreshProject?: () => void;
}

export const ResearchGapsWorkspaceView: React.FC<ResearchGapsWorkspaceViewProps> = ({
  projectId,
  analyzedPapersCount,
  onRefreshProject,
}) => {
  const {
    report,
    loading,
    error,
    isDetecting,
    lastOperation,
    loadReport,
    detectGaps,
    cancelDetection,
  } = useResearchGaps(projectId);

  // Load the latest report on mount
  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const [elapsedSeconds, setElapsedSeconds] = React.useState(0);

  React.useEffect(() => {
    let interval: ReturnType<typeof setInterval>;
    if (isDetecting) {
      interval = setInterval(() => {
        if (lastOperation?.created_at) {
          const start = new Date(lastOperation.created_at + (lastOperation.created_at.endsWith('Z') ? '' : 'Z')).getTime();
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
  }, [isDetecting, lastOperation?.created_at]);

  const formatTime = (totalSeconds: number) => {
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  // Handle gap detection + refresh project summary afterwards
  const handleDetectGaps = async () => {
    const result = await detectGaps();
    if (result && onRefreshProject) {
      onRefreshProject();
    }
  };

  // Readiness check: require at least 2 papers with COMPLETED analysis
  const isReady = analyzedPapersCount >= 2;

  // --- Readiness Guidance ---
  if (!isReady) {
    return (
      <div className="glass-card rounded-xl p-8 space-y-4 animate-fade-in-up">
        <div className="flex flex-col items-center text-center space-y-4 max-w-lg mx-auto">
          <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-full shadow-[0_0_16px_rgba(245,158,11,0.1)] animate-float">
            <Compass className="h-10 w-10 text-amber-400" />
          </div>
          <h3 className="text-lg font-bold text-white font-heading">More Analyzed Papers Needed</h3>
          <p className="text-sm text-slate-400 leading-relaxed">
            Research gap detection requires at least <strong className="text-white">2 papers</strong> with{' '}
            <strong className="text-emerald-400">completed LLM analysis</strong>. You currently have{' '}
            <strong className="text-white">{analyzedPapersCount}</strong> analyzed paper{analyzedPapersCount !== 1 ? 's' : ''}.
          </p>
          <p className="text-xs text-slate-500">
            Go to the Analysis tab to run structured analysis on your uploaded papers first.
          </p>
          <Link
            to={`/projects/${projectId}/analysis`}
            className="inline-flex items-center gap-2 px-4 py-2 gradient-btn text-white text-sm font-medium rounded-lg"
          >
            <Sparkles className="h-4 w-4" />
            Go to Analysis
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    );
  }

  // --- Loading State ---
  if (loading) {
    return <LoadingSpinner message="Loading research gap report..." />;
  }

  // --- Error State ---
  if (error && !report) {
    return (
      <AlertBanner
        type="error"
        title="Research Gap Error"
        message={error}
        onRetry={loadReport}
      />
    );
  }

  // --- Detecting State (full-page initial load) ---
  if (isDetecting && !report) {
    const progressStatus = lastOperation?.error_message || lastOperation?.progress?.current_status || "Initializing multi-paper context...";

    return (
      <div className="glass-card rounded-xl p-12 flex flex-col items-center justify-center space-y-4 animate-fade-in">
        <div className="relative">
          <Loader2 className="h-10 w-10 text-amber-400 animate-spin" />
          <div className="absolute inset-0 rounded-full bg-amber-500/10 blur-xl" />
        </div>
        <h3 className="text-lg font-bold text-white font-heading">Analyzing Research Gaps</h3>
        <p className="text-sm text-slate-400 text-center max-w-md">
          {progressStatus}
        </p>
        <div className="flex flex-col items-center gap-1 mt-2">
          <span className="text-xs font-medium text-amber-400">
            Elapsed Time: {formatTime(elapsedSeconds)}
          </span>
          <span className="text-[10px] text-slate-500">
            Estimated time: ~2-3 minutes depending on paper count
          </span>
        </div>
        <button
          onClick={cancelDetection}
          className="inline-flex items-center gap-2 px-4 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 text-xs font-semibold rounded-lg transition-all duration-200 border border-rose-500/20 mt-2"
        >
          <XCircle className="h-4 w-4" /> Cancel Gap Detection
        </button>
      </div>
    );
  }

  // --- No Report Yet (Empty State) ---
  if (!report) {
    return (
      <div className="space-y-4 animate-fade-in">
        {error && (
          <AlertBanner
            type="error"
            title="Detection Error"
            message={error}
          />
        )}
        <EmptyState
          icon={<Compass className="h-10 w-10 text-amber-400" />}
          title="No Research Gap Report"
          description={`You have ${analyzedPapersCount} analyzed papers ready. Click below to detect research gaps across your literature corpus.`}
          actionLabel={isDetecting ? 'Detecting...' : 'Detect Research Gaps'}
          onAction={isDetecting ? undefined : handleDetectGaps}
        />
      </div>
    );
  }

  // --- Report Loaded ---
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Non-blocking error (e.g., re-detection failed but old report still visible) */}
      {error && (
        <AlertBanner
          type="error"
          title="Detection Error"
          message={error}
        />
      )}

      <GapReportHeader
        report={report}
        isDetecting={isDetecting}
        lastOperation={lastOperation}
        onRedetect={handleDetectGaps}
        onCancel={cancelDetection}
      />

      {/* Gap Cards */}
      {report.gaps && report.gaps.length > 0 ? (
        <div className="space-y-4">
          {report.gaps.map((gap, index) => (
            <GapCard key={gap.id} gap={gap} index={index} />
          ))}
        </div>
      ) : (
        <div className="glass-card rounded-xl p-8 text-center text-slate-400">
          <p className="text-sm">
            The report completed but no specific research gaps were identified.
          </p>
        </div>
      )}
    </div>
  );
};
