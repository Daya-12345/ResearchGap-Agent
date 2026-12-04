import React, { useState } from 'react';
import { Search, Sparkles, Filter } from 'lucide-react';
import type { PaperList } from '../types';
import { useProjectAnalysis } from '../hooks/useProjectAnalysis';
import { BatchAnalysisHeader } from '../components/analysis/BatchAnalysisHeader';
import { AnalysisCard } from '../components/analysis/AnalysisCard';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { AlertBanner } from '../components/common/AlertBanner';
import { EmptyState } from '../components/common/EmptyState';

interface AnalysisWorkspaceViewProps {
  projectId: string;
  papers: PaperList[];
  onRefreshProject?: () => void;
}

export const AnalysisWorkspaceView: React.FC<AnalysisWorkspaceViewProps> = ({
  projectId,
  papers,
  onRefreshProject,
}) => {
  const {
    analysesMap,
    loading,
    error,
    refreshAnalyses,
    analyzeSinglePaper,
    analyzeAllPapers,
    cancelAnalysis,
    analyzingPaperId,
    isBatchAnalyzing,
    batchProgress,
    lastBatchOperation,
  } = useProjectAnalysis(projectId, papers);

  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');

  const extractedPapers = papers.filter((p) => p.processing_status === 'COMPLETED');
  const extractedPapersCount = extractedPapers.length;

  // Derive paper-level status taking active batch / single analysis progress into account
  const getPaperStatus = (
    paper: PaperList
  ): 'COMPLETED' | 'PROCESSING' | 'QUEUED' | 'FAILED' | 'NOT_ANALYZED' => {
    // 1. If currently being analyzed as single paper
    if (analyzingPaperId === paper.id && !isBatchAnalyzing) {
      return 'PROCESSING';
    }

    // 2. If batch analysis is actively running
    if (isBatchAnalyzing && batchProgress) {
      if (batchProgress.current_paper_id === paper.id) {
        return 'PROCESSING';
      }

      const analysis = analysesMap[paper.id];
      if (analysis?.analysis_status === 'COMPLETED') {
        return 'COMPLETED';
      }
      if (analysis?.analysis_status === 'FAILED') {
        return 'FAILED';
      }

      // If this paper is an extracted candidate in the batch that hasn't run yet
      if (paper.processing_status === 'COMPLETED') {
        return 'QUEUED';
      }
    }

    // 3. Normal fallback from analysesMap
    const analysis = analysesMap[paper.id];
    if (analysis?.analysis_status === 'COMPLETED') return 'COMPLETED';
    if (analysis?.analysis_status === 'PROCESSING') return 'PROCESSING';
    if (analysis?.analysis_status === 'FAILED') return 'FAILED';
    return 'NOT_ANALYZED';
  };

  const liveCounts = {
    completed: papers.filter((p) => getPaperStatus(p) === 'COMPLETED').length,
    processing: papers.filter((p) => getPaperStatus(p) === 'PROCESSING').length,
    queued: papers.filter((p) => getPaperStatus(p) === 'QUEUED').length,
    failed: papers.filter((p) => getPaperStatus(p) === 'FAILED').length,
    notAnalyzed: papers.filter((p) => getPaperStatus(p) === 'NOT_ANALYZED').length,
  };

  const handleAnalyzeAll = async () => {
    try {
      await analyzeAllPapers();
      if (onRefreshProject) {
        onRefreshProject();
      }
    } catch (err: unknown) {
      // Error is caught in hook state
    }
  };

  const handleAnalyzeSingle = async (paperId: string) => {
    try {
      await analyzeSinglePaper(paperId);
      if (onRefreshProject) {
        onRefreshProject();
      }
    } catch (err: unknown) {
      // Error is caught in hook state
    }
  };

  // Filter papers
  const filteredPapers = papers.filter((paper) => {
    const matchesSearch =
      paper.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      paper.original_filename.toLowerCase().includes(searchQuery.toLowerCase());

    const status = getPaperStatus(paper);

    let matchesStatus = true;
    if (statusFilter === 'COMPLETED') matchesStatus = status === 'COMPLETED';
    if (statusFilter === 'PROCESSING') matchesStatus = status === 'PROCESSING';
    if (statusFilter === 'QUEUED') matchesStatus = status === 'QUEUED';
    if (statusFilter === 'FAILED') matchesStatus = status === 'FAILED';
    if (statusFilter === 'NOT_ANALYZED') matchesStatus = status === 'NOT_ANALYZED';

    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Batch Header Bar with live progress */}
      <BatchAnalysisHeader
        totalPapers={papers.length}
        extractedPapersCount={extractedPapersCount}
        analyzedPapersCount={liveCounts.completed}
        failedAnalysesCount={liveCounts.failed}
        isBatchAnalyzing={isBatchAnalyzing}
        batchProgress={batchProgress}
        lastBatchOperation={lastBatchOperation}
        onAnalyzeAll={handleAnalyzeAll}
        onCancel={cancelAnalysis}
      />

      {/* Error alert if any */}
      {error && <AlertBanner type="error" title="Analysis Error" message={error} onRetry={refreshAnalyses} />}

      {/* Search & Filter Controls */}
      {papers.length > 0 && (
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 glass-card p-4 rounded-xl">
          <div className="relative w-full sm:w-80">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search paper by title..."
              className="w-full pl-9 pr-3 py-2 bg-slate-950/60 border border-slate-700/50 rounded-lg text-sm text-white focus-ring transition-all duration-200"
            />
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            <Filter className="h-4 w-4 text-slate-500" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 bg-slate-950/60 border border-slate-700/50 rounded-lg text-xs font-medium text-slate-300 focus-ring transition-all duration-200"
            >
              <option value="ALL">All Analysis Statuses</option>
              <option value="COMPLETED">Completed ({liveCounts.completed})</option>
              <option value="PROCESSING">Processing / Analyzing ({liveCounts.processing})</option>
              {isBatchAnalyzing && liveCounts.queued > 0 && (
                <option value="QUEUED">Queued ({liveCounts.queued})</option>
              )}
              <option value="NOT_ANALYZED">Not Analyzed Yet ({liveCounts.notAnalyzed})</option>
              <option value="FAILED">Failed ({liveCounts.failed})</option>
            </select>
          </div>
        </div>
      )}

      {/* Loading state */}
      {loading ? (
        <LoadingSpinner message="Loading structured paper analyses..." />
      ) : papers.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-10 w-10 text-indigo-400" />}
          title="No Papers Available for Analysis"
          description="Upload research papers first. Once text extraction is complete, you can trigger AI structured information extraction."
        />
      ) : filteredPapers.length === 0 ? (
        <div className="glass-card rounded-xl p-8 text-center text-slate-400">
          <p className="text-sm">No papers match your filter criteria.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredPapers.map((paper) => (
            <AnalysisCard
              key={paper.id}
              paper={paper}
              analysis={analysesMap[paper.id] || null}
              isAnalyzing={analyzingPaperId === paper.id}
              derivedStatus={getPaperStatus(paper)}
              progressMessage={
                (analyzingPaperId === paper.id || batchProgress?.current_paper_id === paper.id)
                  ? batchProgress?.current_status
                  : null
              }
              onAnalyze={handleAnalyzeSingle}
              onCancel={cancelAnalysis}
            />
          ))}
        </div>
      )}
    </div>
  );
};
