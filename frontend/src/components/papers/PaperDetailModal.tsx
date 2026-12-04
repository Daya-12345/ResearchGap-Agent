import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { X, FileText, Copy, Check, AlertCircle, FileCode } from 'lucide-react';
import { papersApi } from '../../api/papersApi';
import type { PaperRead } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { AlertBanner } from '../common/AlertBanner';
import { formatDate } from '../../utils/date';

interface PaperDetailModalProps {
  paperId: string | null;
  onClose: () => void;
}

export const PaperDetailModal: React.FC<PaperDetailModalProps> = ({ paperId, onClose }) => {
  const [paper, setPaper] = useState<PaperRead | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    if (!paperId) {
      setPaper(null);
      return;
    }

    const loadPaper = async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await papersApi.get(paperId);
        setPaper(data);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to load paper details');
      } finally {
        setLoading(false);
      }
    };

    loadPaper();
  }, [paperId]);

  if (!paperId) return null;

  const handleCopyText = () => {
    if (paper?.extracted_text) {
      navigator.clipboard.writeText(paper.extracted_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const wordCount = paper?.extracted_text
    ? paper.extracted_text.trim().split(/\s+/).filter(Boolean).length
    : 0;

  return createPortal(
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="bg-slate-900/95 border border-slate-700/70 rounded-xl max-w-3xl w-full p-6 shadow-2xl space-y-6 max-h-[90vh] flex flex-col text-slate-100 relative">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 pb-4 border-b border-slate-800/50 flex-shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <div className="p-2 bg-indigo-600/10 border border-indigo-500/20 rounded-lg text-indigo-400 flex-shrink-0">
              <FileText className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h2 className="text-lg font-bold text-white tracking-tight truncate font-heading">
                {paper?.title || 'Paper Details'}
              </h2>
              {paper && (
                <div className="flex items-center gap-3 text-xs text-slate-400 mt-1 flex-wrap">
                  <span className="font-mono">{paper.original_filename}</span>
                  <span className="text-slate-600">•</span>
                  <span>Pages: {paper.page_count ?? 'N/A'}</span>
                  <span className="text-slate-600">•</span>
                  <span>Uploaded: {formatDate(paper.created_at)}</span>
                </div>
              )}
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-slate-500 hover:text-white p-1.5 rounded-lg hover:bg-slate-800/60 transition-all duration-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto space-y-4 pr-1 custom-scrollbar">
          {loading ? (
            <LoadingSpinner message="Loading paper details..." />
          ) : error ? (
            <AlertBanner type="error" message={error} />
          ) : paper ? (
            <div className="space-y-4 animate-fade-in">
              {/* Status Header */}
              <div className="flex items-center justify-between glass-panel p-3 rounded-lg">
                <span className="text-xs font-medium text-slate-400">Processing Status:</span>
                <StatusBadge status={paper.processing_status} />
              </div>

              {/* Extracted Text Section */}
              {paper.processing_status === 'COMPLETED' && paper.extracted_text && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                      <FileCode className="h-4 w-4 text-indigo-400" />
                      Extracted Paper Text ({wordCount.toLocaleString()} words)
                    </div>
                    <button
                      onClick={handleCopyText}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1 glass-panel hover:bg-slate-700/50 text-xs font-medium text-slate-300 rounded-lg transition-all duration-200"
                    >
                      {copied ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-emerald-400" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" /> Copy Text
                        </>
                      )}
                    </button>
                  </div>

                  <div className="bg-slate-950/60 p-4 rounded-lg border border-slate-800/50 font-mono text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto select-text custom-scrollbar">
                    {paper.extracted_text}
                  </div>
                </div>
              )}

              {/* Failed Error Message */}
              {paper.processing_status === 'FAILED' && (
                <div className="bg-rose-500/8 border-l-4 border-l-rose-500 border-y border-r border-y-rose-500/15 border-r-rose-500/15 p-4 rounded-lg text-rose-300 space-y-2">
                  <div className="flex items-center gap-2 font-semibold text-sm text-rose-400">
                    <AlertCircle className="h-4 w-4" /> PDF Text Extraction Failed
                  </div>
                  <p className="text-xs leading-relaxed">
                    {paper.processing_error ||
                      'The PDF file could not be parsed. Please verify the document is not password-protected or corrupted.'}
                  </p>
                </div>
              )}

              {/* Pending/Processing state */}
              {(paper.processing_status === 'PENDING' || paper.processing_status === 'PROCESSING') && (
                <div className="text-center py-8 glass-panel rounded-lg">
                  <p className="text-sm text-slate-400">
                    Text extraction is currently processing. Status will update automatically.
                  </p>
                </div>
              )}
            </div>
          ) : null}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end pt-4 border-t border-slate-800/50 flex-shrink-0">
          <button
            onClick={onClose}
            className="px-4 py-2 glass-panel hover:bg-slate-700/50 text-white text-xs font-medium rounded-lg transition-all duration-200"
          >
            Close
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
};
