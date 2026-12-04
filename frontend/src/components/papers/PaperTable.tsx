import React from 'react';
import { FileText, Eye, Trash2, Calendar, File } from 'lucide-react';
import type { PaperList } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { formatDate } from '../../utils/date';

interface PaperTableProps {
  papers: PaperList[];
  onViewDetails: (paperId: string) => void;
  onDeletePaper: (paper: PaperList) => void;
}

export const PaperTable: React.FC<PaperTableProps> = ({
  papers,
  onViewDetails,
  onDeletePaper,
}) => {
  if (papers.length === 0) {
    return null;
  }

  return (
    <div className="glass-card rounded-xl overflow-hidden">
      <div className="overflow-x-auto custom-scrollbar">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="glass-header text-xs font-semibold uppercase tracking-wider text-slate-400">
            <tr>
              <th scope="col" className="py-3.5 px-4">
                Paper Title
              </th>
              <th scope="col" className="py-3.5 px-4">
                Original File
              </th>
              <th scope="col" className="py-3.5 px-4">
                Pages
              </th>
              <th scope="col" className="py-3.5 px-4">
                Processing Status
              </th>
              <th scope="col" className="py-3.5 px-4">
                Uploaded Date
              </th>
              <th scope="col" className="py-3.5 px-4 text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {papers.map((paper) => (
              <tr
                key={paper.id}
                className="table-row-hover group"
              >
                {/* Title */}
                <td className="py-4 px-4 font-medium text-white max-w-xs truncate">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-indigo-400 flex-shrink-0" />
                    <span className="truncate" title={paper.title}>
                      {paper.title}
                    </span>
                  </div>
                </td>

                {/* File name */}
                <td className="py-4 px-4 text-xs text-slate-400 max-w-xs truncate">
                  <div className="flex items-center gap-1.5 font-mono" title={paper.original_filename}>
                    <File className="h-3.5 w-3.5 text-slate-500 flex-shrink-0" />
                    <span className="truncate">{paper.original_filename}</span>
                  </div>
                </td>

                {/* Page count */}
                <td className="py-4 px-4 text-xs text-slate-400">
                  {paper.page_count !== null ? `${paper.page_count} pgs` : '-'}
                </td>

                {/* Processing Status */}
                <td className="py-4 px-4">
                  <StatusBadge status={paper.processing_status} />
                </td>

                {/* Created date */}
                <td className="py-4 px-4 text-xs text-slate-400">
                  <div className="flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5 text-slate-500" />
                    {formatDate(paper.created_at)}
                  </div>
                </td>

                {/* Actions */}
                <td className="py-4 px-4 text-right">
                  <div className="flex items-center justify-end gap-1 opacity-50 group-hover:opacity-100 transition-opacity duration-200">
                    <button
                      onClick={() => onViewDetails(paper.id)}
                      className="p-1.5 text-slate-400 hover:text-indigo-400 hover:bg-indigo-500/10 rounded-lg transition-all duration-200"
                      title="View Details & Extracted Text"
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => onDeletePaper(paper)}
                      className="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-all duration-200"
                      title="Delete Paper"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
