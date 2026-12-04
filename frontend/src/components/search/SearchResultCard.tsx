import React, { useCallback, useState } from 'react';
import { ChevronDown, ChevronUp, FileText, Hash, Copy, Check } from 'lucide-react';
import type { SearchResultItem } from '../../types';
import { SimilarityScoreIndicator } from './SimilarityScoreIndicator';

interface SearchResultCardProps {
  result: SearchResultItem;
  rank: number;
}

/** Maximum visible characters before truncation in collapsed view */
const TRUNCATE_LENGTH = 300;

export const SearchResultCard: React.FC<SearchResultCardProps> = ({ result, rank }) => {
  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [copied, setCopied] = useState<boolean>(false);

  const textContent = result.text || '';
  const isTruncatable = textContent.length > TRUNCATE_LENGTH;
  const displayText =
    !isExpanded && isTruncatable
      ? textContent.slice(0, TRUNCATE_LENGTH) + '…'
      : textContent;

  const handleCopy = useCallback(async () => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(textContent);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } else {
        // Fallback for environments where clipboard API is unavailable
        const textarea = document.createElement('textarea');
        textarea.value = textContent;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }
    } catch {
      // Clipboard permission denied or unavailable — fail silently
      // Do not break the component
    }
  }, [textContent]);

  return (
    <div className="glass-card rounded-xl overflow-hidden transition-all duration-300 hover-glow-indigo animate-fade-in-up"
      style={{ animationDelay: `${(rank - 1) * 0.04}s` }}
    >
      {/* Card Header */}
      <div className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3 min-w-0 flex-1">
          {/* Rank Badge */}
          <div className="flex-shrink-0 h-8 w-8 rounded-lg bg-gradient-to-br from-indigo-500/20 to-violet-500/20 border border-indigo-500/25 flex items-center justify-center shadow-[0_0_8px_rgba(99,102,241,0.1)]">
            <span className="text-xs font-bold text-indigo-400">#{rank}</span>
          </div>

          <div className="min-w-0 flex-1">
            <h4 className="font-semibold text-white text-sm tracking-tight truncate font-heading" title={result.paper_title}>
              <FileText className="inline h-3.5 w-3.5 text-slate-500 mr-1.5 -mt-0.5" />
              {result.paper_title}
            </h4>
            <div className="flex items-center gap-3 text-xs text-slate-500 mt-1 flex-wrap">
              <span className="flex items-center gap-1">
                <Hash className="h-3 w-3" />
                Chunk {result.chunk_index}
              </span>
              <span className="text-slate-600">•</span>
              <span className="font-mono text-[10px] text-slate-600" title={`Paper ID: ${result.paper_id}`}>
                {result.paper_id.slice(0, 8)}…
              </span>
            </div>
          </div>
        </div>

        {/* Score + Actions */}
        <div className="flex items-center gap-3 flex-shrink-0">
          <SimilarityScoreIndicator score={result.score} />
          <button
            onClick={handleCopy}
            className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800/60 rounded-lg transition-all duration-200"
            title={copied ? 'Copied!' : 'Copy text snippet'}
          >
            {copied ? (
              <Check className="h-4 w-4 text-emerald-400" />
            ) : (
              <Copy className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {/* Text Content */}
      <div className="border-t border-slate-800/50 bg-slate-950/30 px-5 py-4">
        <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-wrap break-words">
          {displayText}
        </p>
        {isTruncatable && (
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="mt-2 inline-flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300 font-medium transition-all duration-200"
          >
            {isExpanded ? (
              <>
                <ChevronUp className="h-3.5 w-3.5" />
                Show less
              </>
            ) : (
              <>
                <ChevronDown className="h-3.5 w-3.5" />
                Show full text
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
};
