import React, { useState, useEffect } from 'react';
import { FileText, Download, Play, RefreshCw, XCircle, FileType2, FileArchive, Loader2 } from 'lucide-react';
import { reportsApi, operationsApi } from '../api';
import type { ProjectReport } from '../types';
import { AlertBanner } from '../components/common/AlertBanner';

interface ReportWorkspaceViewProps {
  projectId: string;
  completedPapersCount: number;
}

export const ReportWorkspaceView: React.FC<ReportWorkspaceViewProps> = ({
  projectId,
  completedPapersCount,
}) => {
  const [reports, setReports] = useState<ProjectReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeReport, setActiveReport] = useState<ProjectReport | null>(null);
  const [progressText, setProgressText] = useState<string>('Initializing...');

  const fetchReports = async () => {
    try {
      setLoading(true);
      const data = await reportsApi.list(projectId);
      setReports(data);
      const active = data.find(r => r.status === 'PENDING' || r.status === 'RUNNING');
      if (active) {
        setActiveReport(active);
      } else {
        setActiveReport(null);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to fetch reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, [projectId]);

  useEffect(() => {
    let interval: ReturnType<typeof setInterval>;
    if (activeReport?.operation_id && (activeReport.status === 'PENDING' || activeReport.status === 'RUNNING')) {
      interval = setInterval(async () => {
        try {
          const op = await operationsApi.getOperationStatus(activeReport.operation_id!);
          if (op.status === 'COMPLETED' || op.status === 'FAILED' || op.status === 'CANCELLED') {
            fetchReports();
          } else {
            setProgressText(op.error_message || 'Generating report...');
          }
        } catch (e) {
          console.error(e);
        }
      }, 2000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [activeReport]);

  const handleGenerateReport = async () => {
    try {
      setError(null);
      const newReport = await reportsApi.generate(projectId);
      setActiveReport(newReport);
      setReports([newReport, ...reports]);
    } catch (err: any) {
      setError(err.message || 'Failed to start report generation');
    }
  };

  const handleCancelReport = async () => {
    if (!activeReport?.operation_id) return;
    try {
      await operationsApi.cancelOperation(activeReport.operation_id);
    } catch (err: any) {
      console.error('Failed to cancel report:', err);
    }
  };

  if (loading && reports.length === 0) {
    return (
      <div className="glass-card rounded-xl p-8 text-center">
        <RefreshCw className="h-8 w-8 text-indigo-400 animate-spin mx-auto mb-4" />
        <h3 className="text-lg font-medium text-white font-heading">Loading reports...</h3>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-white font-heading flex items-center gap-2">
              <FileText className="h-6 w-6 text-indigo-400" />
              Comprehensive Research Report
            </h2>
            <p className="text-sm text-slate-400 mt-1">
              Generate an evidence-grounded academic report synthesizing analyses and research gaps.
            </p>
          </div>
          <button
            onClick={handleGenerateReport}
            disabled={!!activeReport || completedPapersCount === 0}
            className="btn-primary"
          >
            {activeReport ? (
              <><RefreshCw className="h-4 w-4 animate-spin" /> Generating...</>
            ) : (
              <><Play className="h-4 w-4" /> Generate Report</>
            )}
          </button>
        </div>

        {error && (
          <div className="mt-4">
            <AlertBanner type="error" title="Error" message={error} onRetry={fetchReports} />
          </div>
        )}

        {completedPapersCount === 0 && !activeReport && (
          <div className="mt-4">
            <AlertBanner
              type="warning"
              title="Insufficient Data"
              message="You need at least one analyzed paper to generate a report."
            />
          </div>
        )}
      </div>

      {activeReport && activeReport.operation_id && (
        <div className="glass-card rounded-xl p-6 relative overflow-hidden">
          <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-indigo-500 to-purple-500 animate-pulse-glow" />
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-bold text-white">Generating Report...</h3>
            <button
              onClick={handleCancelReport}
              className="inline-flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-rose-400 bg-rose-500/10 hover:bg-rose-500/20 rounded-lg transition-colors border border-rose-500/20"
            >
              <XCircle className="h-4 w-4" />
              Cancel Generation
            </button>
          </div>
          <div className="bg-indigo-950/30 border border-indigo-500/25 rounded-xl p-4 mt-4 text-sm text-indigo-300">
            <Loader2 className="h-4 w-4 animate-spin inline mr-2 text-indigo-400" />
            {progressText}
          </div>
        </div>
      )}

      <div className="space-y-4">
        <h3 className="text-lg font-bold text-white font-heading">Generated Reports History</h3>
        
        {reports.length === 0 ? (
          <div className="glass-card rounded-xl p-8 text-center flex flex-col items-center">
            <div className="h-16 w-16 bg-slate-800/50 rounded-full flex items-center justify-center mb-4 shadow-[0_0_15px_rgba(0,0,0,0.5)]">
              <FileArchive className="h-8 w-8 text-slate-500" />
            </div>
            <h3 className="text-lg font-medium text-white font-heading mb-2">No Reports Generated</h3>
            <p className="text-sm text-slate-400 max-w-sm">
              Generate a comprehensive research report to synthesize findings across your uploaded papers.
            </p>
          </div>
        ) : (
          <div className="grid gap-4">
            {reports.map((report) => (
              <div key={report.id} className="glass-card rounded-xl p-5 flex flex-col sm:flex-row gap-4 sm:items-center justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                      report.status === 'COMPLETED' ? 'bg-emerald-500/20 text-emerald-400' :
                      report.status === 'FAILED' ? 'bg-rose-500/20 text-rose-400' :
                      report.status === 'CANCELLED' ? 'bg-slate-500/20 text-slate-400' :
                      'bg-indigo-500/20 text-indigo-400'
                    }`}>
                      {report.status}
                    </span>
                    <span className="text-sm text-slate-400">
                      {new Date(report.created_at).toLocaleString()}
                    </span>
                  </div>
                  {report.summary && (
                    <p className="text-sm text-slate-300 mt-2 line-clamp-2">{report.summary}</p>
                  )}
                  {report.error_message && (
                    <p className="text-sm text-rose-400 mt-2">{report.error_message}</p>
                  )}
                </div>
                
                {report.status === 'COMPLETED' && (
                  <div className="flex gap-2 flex-shrink-0">
                    <button
                      onClick={() => reportsApi.download(projectId, report.id, 'md', `report_${report.id.substring(0, 8)}.md`)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm font-medium rounded-lg transition-colors border border-slate-700"
                    >
                      <FileType2 className="h-4 w-4 text-slate-400" />
                      Markdown
                    </button>
                    <button
                      onClick={() => reportsApi.download(projectId, report.id, 'pdf', `report_${report.id.substring(0, 8)}.pdf`)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 text-sm font-medium rounded-lg transition-colors border border-indigo-500/30"
                    >
                      <Download className="h-4 w-4 text-indigo-400" />
                      PDF Report
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
