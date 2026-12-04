import React, { useState } from 'react';
import {
  Sparkles,
  ChevronDown,
  ChevronUp,
  Loader2,
  FileText,
  Target,
  BookOpen,
  Database,
  Cpu,
  CheckCircle2,
  AlertTriangle,
  Compass,
  AlertCircle,
  XCircle,
  Clock,
  Globe,
  Quote,
} from 'lucide-react';
import type { PaperAnalysisRead, PaperList } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

const NOT_ESTABLISHED = 'Not clearly established from the paper.';

interface AnalysisCardProps {
  paper: PaperList;
  analysis: PaperAnalysisRead | null;
  isAnalyzing: boolean;
  derivedStatus?: string;
  progressMessage?: string | null;
  onAnalyze: (paperId: string) => void;
  onCancel?: () => void;
}

export const AnalysisCard: React.FC<AnalysisCardProps> = ({
  paper,
  analysis,
  isAnalyzing,
  derivedStatus,
  progressMessage,
  onAnalyze,
  onCancel,
}) => {
  const [isExpanded, setIsExpanded] = useState<boolean>(Boolean(analysis));

  const isTextExtracted = paper.processing_status === 'COMPLETED';
  const effectiveStatus = derivedStatus ?? (analysis?.analysis_status ?? 'NOT_ANALYZED');
  const isCompleted = effectiveStatus === 'COMPLETED';
  const isFailed = effectiveStatus === 'FAILED';
  const isProcessing = effectiveStatus === 'PROCESSING' || isAnalyzing;
  const isQueued = effectiveStatus === 'QUEUED';

  const rc = analysis?.research_context ?? null;
  const hasResearchContext = rc && (rc.domain || rc.subdomain || rc.research_problem || rc.research_task || (rc.methods && rc.methods.length > 0) || rc.application_area);

  return (
    <div className={`glass-card rounded-xl overflow-hidden transition-all duration-300 hover-glow-indigo ${
      isProcessing ? 'processing-border' : isCompleted ? 'completed-glow' : ''
    }`}>
      {/* Card Header Bar */}
      <div className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3 min-w-0">
          <div className="p-2 bg-indigo-600/10 border border-indigo-500/20 rounded-lg text-indigo-400 flex-shrink-0 mt-0.5">
            <FileText className="h-5 w-5" />
          </div>

          <div className="min-w-0">
            <h3 className="font-semibold text-white text-base tracking-tight truncate font-heading" title={paper.title}>
              {paper.title}
            </h3>
            <div className="flex items-center gap-3 text-xs text-slate-400 mt-1 flex-wrap">
              <span className="font-mono">{paper.original_filename}</span>
              <span className="text-slate-600">•</span>
              <span>{paper.page_count !== null ? `${paper.page_count} pages` : 'N/A'}</span>
            </div>
          </div>
        </div>

        {/* Action Controls & Badges */}
        <div className="flex items-center gap-3 flex-shrink-0 self-end sm:self-auto">
          {/* Analysis Status Badge */}
          {effectiveStatus !== 'NOT_ANALYZED' ? (
            <StatusBadge status={effectiveStatus} />
          ) : (
            <span className="px-2.5 py-1 rounded-full text-xs font-medium glass-panel text-slate-400">
              Not Analyzed
            </span>
          )}

          {/* Trigger Single Paper Analysis */}
          <button
            onClick={() => onAnalyze(paper.id)}
            disabled={!isTextExtracted || isProcessing || isQueued}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 gradient-btn text-white text-xs font-medium rounded-lg disabled:opacity-40 disabled:cursor-not-allowed disabled:transform-none disabled:shadow-none"
            title={
              !isTextExtracted
                ? 'Text extraction must complete before running AI analysis'
                : isQueued
                ? 'Paper is queued in active batch analysis'
                : 'Run LLM Structured Analysis'
            }
          >
            {isProcessing ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Analyzing...</span>
              </>
            ) : isQueued ? (
              <>
                <Clock className="h-3.5 w-3.5 text-indigo-300" />
                <span>Queued</span>
              </>
            ) : (
              <>
                <Sparkles className="h-3.5 w-3.5 text-indigo-200" />
                <span>{analysis ? 'Re-Analyze' : 'Analyze Paper'}</span>
              </>
            )}
          </button>

          {isAnalyzing && onCancel && (
            <button
              onClick={onCancel}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 text-xs font-medium rounded-lg transition-all duration-200 border border-rose-500/20"
              title="Cancel single paper analysis"
            >
              <XCircle className="h-3.5 w-3.5" />
              <span>Cancel</span>
            </button>
          )}

          {/* Expand / Collapse Button */}
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800/60 rounded-lg transition-all duration-200"
            title={isExpanded ? 'Collapse View' : 'Expand View'}
          >
            {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Expanded View Section */}
      {isExpanded && (
        <div className="border-t border-slate-800/50 bg-slate-950/30 p-6 space-y-6 animate-expand-down">
          {/* Processing State */}
          {isProcessing && (
            <div className="flex flex-col items-center justify-center p-8 text-center text-slate-400 glass-panel rounded-xl space-y-3">
              <div className="flex items-center">
                <Loader2 className="h-6 w-6 animate-spin text-indigo-400 mr-3" />
                <span className="text-sm font-medium">
                  Extracting structured information with LLM... Please wait...
                </span>
              </div>
              {progressMessage && (
                <span className="text-emerald-400 font-mono text-[11px] animate-pulse">
                  {progressMessage}
                </span>
              )}
            </div>
          )}

          {/* Failed State */}
          {isFailed && !isProcessing && (
            <div className="p-4 bg-rose-500/8 border-l-4 border-l-rose-500 border-y border-r border-y-rose-500/15 border-r-rose-500/15 rounded-lg text-rose-300 space-y-2 animate-fade-in">
              <div className="flex items-center gap-2 font-semibold text-sm text-rose-400">
                <AlertCircle className="h-4 w-4" /> AI Analysis Failed
              </div>
              <p className="text-xs leading-relaxed">
                {analysis?.analysis_error ||
                  'An error occurred while running structured LLM analysis for this paper.'}
              </p>
            </div>
          )}

          {/* Un-analyzed Prompt */}
          {!analysis && !isProcessing && (
            <div className="p-6 text-center glass-panel rounded-xl space-y-3 animate-fade-in">
              <Sparkles className="h-8 w-8 text-slate-500 mx-auto animate-float" />
              <p className="text-sm text-slate-400 max-w-md mx-auto">
                This paper has not been analyzed yet. Click <strong className="text-white">Analyze Paper</strong> above to extract structured research insights.
              </p>
            </div>
          )}

          {/* Completed Structured Results View */}
          {isCompleted && analysis && !isProcessing && (
            <div className="space-y-6 animate-fade-in">

              {/* Research Context Section */}
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <Globe className="h-4 w-4 text-cyan-400" />
                  Research Context
                </h4>
                <div className="bg-cyan-500/5 border border-cyan-500/15 p-4 rounded-xl hover:bg-cyan-500/8 transition-colors duration-200">
                  {hasResearchContext ? (
                    <div className="space-y-3">
                      {/* Domain & Subdomain row */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Domain</span>
                          <p className="text-xs text-cyan-200 mt-0.5">{rc!.domain || <span className="text-slate-500 italic">{NOT_ESTABLISHED}</span>}</p>
                        </div>
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Subdomain</span>
                          <p className="text-xs text-cyan-200 mt-0.5">{rc!.subdomain || <span className="text-slate-500 italic">{NOT_ESTABLISHED}</span>}</p>
                        </div>
                      </div>

                      {/* Research Problem & Task row */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Research Problem</span>
                          <p className="text-xs text-slate-300 mt-0.5">{rc!.research_problem || <span className="text-slate-500 italic">{NOT_ESTABLISHED}</span>}</p>
                        </div>
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Research Task</span>
                          <p className="text-xs text-slate-300 mt-0.5">{rc!.research_task || <span className="text-slate-500 italic">{NOT_ESTABLISHED}</span>}</p>
                        </div>
                      </div>

                      {/* Methods tags */}
                      {rc!.methods && rc!.methods.length > 0 && (
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Methods</span>
                          <div className="flex flex-wrap gap-1.5 mt-1">
                            {rc!.methods.map((method, idx) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 rounded-md text-[11px] font-medium"
                              >
                                {method}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Application Area & Keywords row */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Application Area</span>
                          <p className="text-xs text-slate-300 mt-0.5">{rc!.application_area || <span className="text-slate-500 italic">{NOT_ESTABLISHED}</span>}</p>
                        </div>
                        {rc!.keywords && rc!.keywords.length > 0 && (
                          <div>
                            <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Keywords</span>
                            <div className="flex flex-wrap gap-1.5 mt-1">
                              {rc!.keywords.map((kw, idx) => (
                                <span
                                  key={idx}
                                  className="px-2 py-0.5 bg-slate-700/40 text-slate-300 border border-slate-600/30 rounded-md text-[11px]"
                                >
                                  {kw}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>

                      {/* Domain Evidence */}
                      {rc!.domain_evidence && rc!.domain_evidence.length > 0 && (
                        <div className="mt-2 pt-2 border-t border-cyan-500/10">
                          <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold flex items-center gap-1">
                            <Quote className="h-3 w-3" /> Supporting Evidence
                          </span>
                          <div className="space-y-2 mt-1.5">
                            {rc!.domain_evidence.map((ev, idx) => (
                              <div key={idx} className="bg-slate-900/40 rounded-lg p-2.5 text-xs">
                                <p className="text-cyan-200/80 italic">&ldquo;{ev.snippet}&rdquo;</p>
                                <p className="text-slate-400 mt-1">{ev.explanation}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500 italic">{NOT_ESTABLISHED}</p>
                  )}
                </div>
              </div>
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <FileText className="h-4 w-4 text-indigo-400" />
                  Executive Summary
                </h4>
                <div className="glass-panel p-4 rounded-xl text-sm text-slate-200 leading-relaxed hover:bg-slate-900/60 transition-colors duration-200">
                  {analysis.summary || 'No summary provided by analysis.'}
                </div>
              </div>

              {/* Grid Section: Objectives & Methodology */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Research Objectives */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Target className="h-4 w-4 text-indigo-400" />
                    Research Objectives
                  </h4>
                  <div className="glass-panel p-4 rounded-xl min-h-[6rem] hover:bg-slate-900/60 transition-colors duration-200">
                    {analysis.objectives && analysis.objectives.length > 0 ? (
                      <ul className="space-y-2 text-xs text-slate-300">
                        {analysis.objectives.map((obj, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 mt-1.5 flex-shrink-0" />
                            <span className="leading-relaxed">{obj}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No specific objectives identified.</p>
                    )}
                  </div>
                </div>

                {/* Methodology */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <BookOpen className="h-4 w-4 text-indigo-400" />
                    Methodology & Framework
                  </h4>
                  <div className="glass-panel p-4 rounded-xl min-h-[6rem] text-xs text-slate-300 leading-relaxed hover:bg-slate-900/60 transition-colors duration-200">
                    {analysis.methodology || (
                      <span className="text-slate-500 italic">No specific methodology description identified.</span>
                    )}
                  </div>
                </div>
              </div>

              {/* Grid Section: Datasets & Algorithms */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Datasets */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Database className="h-4 w-4 text-emerald-400" />
                    Datasets & Benchmarks
                  </h4>
                  <div className="glass-panel p-4 rounded-xl hover:bg-slate-900/60 transition-colors duration-200">
                    {analysis.datasets && analysis.datasets.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {analysis.datasets.map((dataset, idx) => (
                          <span
                            key={idx}
                            className="px-2.5 py-1 bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-lg text-xs font-medium hover:bg-emerald-500/15 transition-colors duration-200"
                          >
                            {dataset}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No benchmark datasets identified.</p>
                    )}
                  </div>
                </div>

                {/* Algorithms & Models */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Cpu className="h-4 w-4 text-indigo-400" />
                    Algorithms & Models
                  </h4>
                  <div className="glass-panel p-4 rounded-xl hover:bg-slate-900/60 transition-colors duration-200">
                    {analysis.algorithms && analysis.algorithms.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {analysis.algorithms.map((algo, idx) => (
                          <span
                            key={idx}
                            className="px-2.5 py-1 bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 rounded-lg text-xs font-mono hover:bg-indigo-500/15 transition-colors duration-200"
                          >
                            {algo}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No specific algorithms or models identified.</p>
                    )}
                  </div>
                </div>
              </div>

              {/* Key Findings */}
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  Key Findings & Results
                </h4>
                <div className="glass-panel p-4 rounded-xl hover:bg-slate-900/60 transition-colors duration-200">
                  {analysis.key_findings && analysis.key_findings.length > 0 ? (
                    <ul className="space-y-2 text-xs text-slate-300">
                      {analysis.key_findings.map((finding, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <CheckCircle2 className="h-4 w-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                          <span className="leading-relaxed">{finding}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-500 italic">No key findings identified.</p>
                  )}
                </div>
              </div>

              {/* Grid Section: Limitations & Future Work */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Limitations */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
                    <AlertTriangle className="h-4 w-4" />
                    Stated Limitations
                  </h4>
                  <div className="bg-amber-500/5 border border-amber-500/15 p-4 rounded-xl hover:bg-amber-500/8 transition-colors duration-200">
                    {analysis.limitations && analysis.limitations.length > 0 ? (
                      <ul className="space-y-2 text-xs text-amber-200/90">
                        {analysis.limitations.map((lim, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="h-1.5 w-1.5 rounded-full bg-amber-400 mt-1.5 flex-shrink-0" />
                            <span className="leading-relaxed">{lim}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No explicit limitations stated.</p>
                    )}
                  </div>
                </div>

                {/* Proposed Future Work */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-indigo-400 flex items-center gap-1.5">
                    <Compass className="h-4 w-4" />
                    Proposed Future Work
                  </h4>
                  <div className="bg-indigo-500/5 border border-indigo-500/15 p-4 rounded-xl hover:bg-indigo-500/8 transition-colors duration-200">
                    {analysis.future_work && analysis.future_work.length > 0 ? (
                      <ul className="space-y-2 text-xs text-indigo-200/90">
                        {analysis.future_work.map((fw, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 mt-1.5 flex-shrink-0" />
                            <span className="leading-relaxed">{fw}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No future research directions proposed.</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
