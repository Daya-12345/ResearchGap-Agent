import React from 'react';
import { Link } from 'react-router-dom';
import { Search as SearchIcon, FileText, ArrowRight, Loader2, Lightbulb } from 'lucide-react';
import { useSemanticSearch } from '../hooks/useSemanticSearch';
import { SearchInput } from '../components/search/SearchInput';
import { SearchFilters } from '../components/search/SearchFilters';
import { SearchResultCard } from '../components/search/SearchResultCard';
import { AlertBanner } from '../components/common/AlertBanner';

interface SemanticSearchWorkspaceViewProps {
  projectId: string;
  completedPapersCount: number;
}

export const SemanticSearchWorkspaceView: React.FC<SemanticSearchWorkspaceViewProps> = ({
  projectId,
  completedPapersCount,
}) => {
  const {
    query,
    setQuery,
    results,
    totalResults,
    loading,
    error,
    hasSearched,
    topK,
    setTopK,
    scoreThreshold,
    setScoreThreshold,
    executeSearch,
    clearSearch,
  } = useSemanticSearch(projectId);

  const handleSearch = () => {
    executeSearch(query);
  };

  // --- No Indexed Papers Guidance ---
  if (completedPapersCount === 0) {
    return (
      <div className="glass-card rounded-xl p-8 space-y-4 animate-fade-in-up">
        <div className="flex flex-col items-center text-center space-y-4 max-w-lg mx-auto">
          <div className="p-3 bg-indigo-500/10 border border-indigo-500/20 rounded-full shadow-[0_0_16px_rgba(99,102,241,0.1)] animate-float">
            <SearchIcon className="h-10 w-10 text-indigo-400" />
          </div>
          <h3 className="text-lg font-bold text-white font-heading">Papers Needed for Search</h3>
          <p className="text-sm text-slate-400 leading-relaxed">
            Semantic search requires uploaded research papers with successfully completed text extraction.
            Papers are automatically indexed for search when processing completes.
          </p>
          <p className="text-xs text-slate-500">
            Upload and process research paper PDFs first, then return here to search across your literature corpus.
          </p>
          <Link
            to={`/projects/${projectId}/papers`}
            className="inline-flex items-center gap-2 px-4 py-2 gradient-btn text-white text-sm font-medium rounded-lg"
          >
            <FileText className="h-4 w-4" />
            Go to Papers
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Search Input & Filters */}
      <div className="glass-card rounded-xl p-5 space-y-4">
        <div className="flex items-center gap-2 mb-1">
          <SearchIcon className="h-5 w-5 text-indigo-400" />
          <h3 className="text-lg font-bold text-white tracking-tight font-heading">Semantic Search</h3>
        </div>
        <SearchInput
          query={query}
          onQueryChange={setQuery}
          onSearch={handleSearch}
          onClear={clearSearch}
          loading={loading}
          hasResults={hasSearched}
        />
        <SearchFilters
          topK={topK}
          onTopKChange={setTopK}
          scoreThreshold={scoreThreshold}
          onScoreThresholdChange={setScoreThreshold}
          disabled={loading}
        />
      </div>

      {/* Error Banner */}
      {error && (
        <AlertBanner type="error" title="Search Error" message={error} />
      )}

      {/* Loading State */}
      {loading && (
        <div className="glass-card rounded-xl p-12 flex flex-col items-center justify-center space-y-4 animate-fade-in">
          <div className="relative">
            <Loader2 className="h-8 w-8 text-indigo-400 animate-spin" />
            <div className="absolute inset-0 rounded-full bg-indigo-500/10 blur-xl" />
          </div>
          <p className="text-sm text-slate-400">Searching your research corpus...</p>
        </div>
      )}

      {/* Results */}
      {!loading && hasSearched && results.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Found <span className="text-white font-semibold">{totalResults}</span>{' '}
              result{totalResults !== 1 ? 's' : ''}
            </p>
          </div>
          {results.map((result, index) => (
            <SearchResultCard key={result.doc_id} result={result} rank={index + 1} />
          ))}
        </div>
      )}

      {/* No Results */}
      {!loading && hasSearched && results.length === 0 && !error && (
        <div className="glass-card rounded-xl p-8 text-center space-y-3 animate-fade-in">
          <SearchIcon className="h-10 w-10 text-slate-500 mx-auto" />
          <h3 className="text-lg font-bold text-white font-heading">No Results Found</h3>
          <p className="text-sm text-slate-400 max-w-md mx-auto">
            No matching text chunks were found for your query. Try different search terms,
            broaden your keywords, or lower the similarity threshold.
          </p>
        </div>
      )}

      {/* Initial State — Before First Search */}
      {!loading && !hasSearched && !error && (
        <div className="glass-card rounded-xl p-8 space-y-4 animate-fade-in-up">
          <div className="flex flex-col items-center text-center space-y-3 max-w-lg mx-auto">
            <Lightbulb className="h-8 w-8 text-amber-400 animate-float" />
            <h3 className="text-base font-semibold text-white font-heading">
              Search Across Your Literature
            </h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Enter a natural-language query above to find semantically relevant text passages
              from your uploaded research papers. Results are ranked by cosine similarity.
            </p>
            <div className="text-xs text-slate-500 space-y-1 mt-2">
              <p><strong className="text-slate-400">Tip:</strong> Try research questions, methodology terms, or topic descriptions.</p>
              <p>
                <span className="text-white font-medium">{completedPapersCount}</span> paper{completedPapersCount !== 1 ? 's' : ''} indexed for search.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
