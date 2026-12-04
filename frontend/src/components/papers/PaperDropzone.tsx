import React, { useRef, useState } from 'react';
import {
  Upload,
  Loader2,
  CheckCircle2,
  AlertCircle,
  Clock,
  XCircle,
  FileText,
  RotateCcw,
} from 'lucide-react';
import { papersApi } from '../../api/papersApi';
import type { PaperRead } from '../../types';

export interface UploadFileItem {
  id: string;
  name: string;
  size: number;
  status: 'waiting' | 'uploading' | 'uploaded' | 'failed';
  errorMessage?: string;
}

interface PaperDropzoneProps {
  projectId: string;
  onUploadSuccess: (paper: PaperRead) => void;
}

export const PaperDropzone: React.FC<PaperDropzoneProps> = ({ projectId, onUploadSuccess }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadQueue, setUploadQueue] = useState<UploadFileItem[]>([]);
  const [currentUploadIndex, setCurrentUploadIndex] = useState<number>(0);
  const [overallError, setOverallError] = useState<string | null>(null);
  const [warningMessage, setWarningMessage] = useState<string | null>(null);
  const [isCompleted, setIsCompleted] = useState<boolean>(false);

  const handleFiles = async (files: FileList | File[]) => {
    setOverallError(null);
    setWarningMessage(null);
    setIsCompleted(false);

    const fileList = Array.from(files);
    if (fileList.length === 0) return;

    const validFiles: File[] = [];
    const skippedFiles: string[] = [];

    fileList.forEach((file) => {
      const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
      if (isPdf && file.size > 0) {
        validFiles.push(file);
      } else {
        skippedFiles.push(file.name);
      }
    });

    if (validFiles.length === 0) {
      setOverallError('No valid PDF files selected. Only non-empty PDF files (.pdf) are accepted.');
      return;
    }

    if (skippedFiles.length > 0) {
      setWarningMessage(
        `Skipped ${skippedFiles.length} non-PDF/empty file(s): ${skippedFiles.join(', ')}.`
      );
    }

    // Initialize the queue with all valid files in 'waiting' state
    const queue: UploadFileItem[] = validFiles.map((file, idx) => ({
      id: `${file.name}-${file.size}-${idx}-${Date.now()}`,
      name: file.name,
      size: file.size,
      status: 'waiting',
    }));

    setUploadQueue(queue);
    setIsUploading(true);
    setCurrentUploadIndex(0);

    let successCount = 0;

    for (let i = 0; i < validFiles.length; i++) {
      const file = validFiles[i];
      setCurrentUploadIndex(i);

      // Set current file to 'uploading'
      setUploadQueue((prev) =>
        prev.map((item, idx) => (idx === i ? { ...item, status: 'uploading' } : item))
      );

      try {
        const uploadedPaper = await papersApi.upload(projectId, file);
        successCount++;

        // Mark as uploaded
        setUploadQueue((prev) =>
          prev.map((item, idx) => (idx === i ? { ...item, status: 'uploaded' } : item))
        );

        // Notify parent workspace so the papers table updates live
        onUploadSuccess(uploadedPaper);
      } catch (err: unknown) {
        const errorMsg =
          err instanceof Error
            ? err.message
            : typeof err === 'object' && err !== null && 'message' in err
            ? String((err as { message: unknown }).message)
            : 'Upload failed';

        // Mark as failed and allow remaining files to continue
        setUploadQueue((prev) =>
          prev.map((item, idx) =>
            idx === i ? { ...item, status: 'failed', errorMessage: errorMsg } : item
          )
        );
      }
    }

    setIsUploading(false);
    setIsCompleted(true);

    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleReset = () => {
    setUploadQueue([]);
    setIsUploading(false);
    setIsCompleted(false);
    setOverallError(null);
    setWarningMessage(null);
    setCurrentUploadIndex(0);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isUploading) setIsDragging(true);
  };

  const onDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    if (!isUploading && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFiles(e.dataTransfer.files);
    }
  };

  const onFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!isUploading && e.target.files && e.target.files.length > 0) {
      handleFiles(e.target.files);
    }
  };

  // Calculations for progress bar
  const totalCount = uploadQueue.length;
  const uploadedCount = uploadQueue.filter((item) => item.status === 'uploaded').length;
  const failedCount = uploadQueue.filter((item) => item.status === 'failed').length;
  const finishedCount = uploadedCount + failedCount;
  const progressPercent =
    totalCount > 0 ? Math.round((finishedCount / totalCount) * 100) : 0;
  const currentFileName =
    isUploading && uploadQueue[currentUploadIndex]
      ? uploadQueue[currentUploadIndex].name
      : null;

  return (
    <div className="space-y-4">
      {/* Interactive Dropzone */}
      <div
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => {
          if (!isUploading) {
            fileInputRef.current?.click();
          }
        }}
        className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-300 ${
          isUploading
            ? 'border-indigo-500/30 glass-panel cursor-not-allowed opacity-90'
            : isDragging
            ? 'border-indigo-500 bg-indigo-500/10 cursor-pointer scale-[1.01] shadow-[0_0_30px_rgba(99,102,241,0.15)]'
            : 'border-slate-700/60 bg-slate-900/40 hover:border-indigo-500/40 hover:bg-slate-900/60 cursor-pointer'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,application/pdf"
          onChange={onFileSelect}
          className="hidden"
          disabled={isUploading}
        />

        <div className="flex flex-col items-center justify-center space-y-3">
          <div
            className={`p-3 rounded-full border transition-all duration-300 ${
              isUploading
                ? 'bg-indigo-600/20 border-indigo-500/40 text-indigo-400 animate-pulse-glow'
                : isDragging
                ? 'bg-indigo-600/20 border-indigo-500/40 text-indigo-400 scale-110'
                : 'bg-indigo-600/10 border-indigo-500/20 text-indigo-400'
            }`}
          >
            {isUploading ? (
              <Loader2 className="h-6 w-6 animate-spin" />
            ) : (
              <Upload className="h-6 w-6" />
            )}
          </div>

          <div>
            <p className="text-sm font-semibold text-white">
              {isUploading
                ? `Uploading papers — ${Math.min(currentUploadIndex + 1, totalCount)} of ${totalCount}`
                : isDragging
                ? 'Drop the PDF file(s) here'
                : 'Click to upload or drag & drop PDFs'}
            </p>
            <p className="text-xs text-slate-400 mt-1">
              {isUploading && currentFileName
                ? `Current: ${currentFileName}`
                : 'Supports multiple research papers in standard PDF format.'}
            </p>
          </div>
        </div>
      </div>

      {/* Live Upload Progress Queue Panel */}
      {uploadQueue.length > 0 && (
        <div className="glass-card rounded-xl p-5 space-y-4 animate-fade-in-up">
          {/* Header & Status Summary */}
          <div className="flex items-center justify-between gap-3 border-b border-slate-800/50 pb-3">
            <div className="space-y-0.5">
              <div className="flex items-center gap-2">
                {isUploading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
                    <span className="text-sm font-semibold text-white">
                      Uploading papers — {Math.min(currentUploadIndex + 1, totalCount)} of{' '}
                      {totalCount}
                    </span>
                  </>
                ) : isCompleted ? (
                  failedCount === 0 ? (
                    <>
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                      <span className="text-sm font-semibold text-emerald-300">
                        ✓ {uploadedCount} of {totalCount} papers uploaded
                      </span>
                    </>
                  ) : (
                    <>
                      <AlertCircle className="h-4 w-4 text-amber-400" />
                      <span className="text-sm font-semibold text-amber-300">
                        Upload finished: {uploadedCount} uploaded, {failedCount} failed
                      </span>
                    </>
                  )
                ) : null}
              </div>

              {isUploading && currentFileName && (
                <p className="text-xs text-indigo-300 font-mono truncate max-w-md">
                  Processing: {currentFileName}
                </p>
              )}
            </div>

            {/* Clear / Reset Action */}
            {isCompleted && (
              <button
                onClick={handleReset}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 glass-panel hover:bg-slate-700/50 hover:text-white rounded-lg transition-all duration-200"
              >
                <RotateCcw className="h-3 w-3" />
                <span>Upload More</span>
              </button>
            )}
          </div>

          {/* Progress Bar */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs text-slate-400 font-medium">
              <span>Overall Progress</span>
              <span>{progressPercent}%</span>
            </div>
            <div className="w-full bg-slate-800/60 rounded-full h-2.5 overflow-hidden">
              <div
                className={`h-2.5 rounded-full transition-all duration-500 ease-out ${
                  isCompleted && failedCount === 0
                    ? 'bg-emerald-500'
                    : isCompleted && failedCount > 0
                    ? 'bg-amber-500'
                    : 'bg-indigo-500 progress-bar-striped progress-bar-glow'
                }`}
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>

          {/* Granular Per-File List */}
          <div className="space-y-2 max-h-56 overflow-y-auto pr-1 custom-scrollbar">
            {uploadQueue.map((item, index) => {
              return (
                <div
                  key={item.id}
                  className={`flex items-center justify-between p-2.5 rounded-lg text-xs transition-all duration-300 animate-slide-in-right ${
                    item.status === 'uploading'
                      ? 'glass-panel border-indigo-500/30 shadow-[0_0_12px_rgba(99,102,241,0.08)]'
                      : item.status === 'uploaded'
                      ? 'bg-slate-950/30 border border-emerald-500/20'
                      : item.status === 'failed'
                      ? 'bg-rose-950/20 border border-rose-500/25'
                      : 'bg-slate-950/20 border border-slate-800/50'
                  }`}
                  style={{ animationDelay: `${index * 0.03}s` }}
                >
                  <div className="flex items-center gap-2.5 min-w-0 flex-1 mr-2">
                    <FileText className="h-3.5 w-3.5 text-slate-400 flex-shrink-0" />
                    <span
                      className={`truncate font-medium ${
                        item.status === 'uploading'
                          ? 'text-white'
                          : item.status === 'uploaded'
                          ? 'text-slate-200'
                          : item.status === 'failed'
                          ? 'text-rose-200'
                          : 'text-slate-400'
                      }`}
                      title={item.name}
                    >
                      {item.name}
                    </span>
                  </div>

                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    {item.status === 'waiting' && (
                      <span className="inline-flex items-center gap-1 text-slate-500 font-medium">
                        <Clock className="h-3.5 w-3.5" />
                        Waiting
                      </span>
                    )}

                    {item.status === 'uploading' && (
                      <span className="inline-flex items-center gap-1 text-indigo-400 font-medium">
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Uploading...
                      </span>
                    )}

                    {item.status === 'uploaded' && (
                      <span className="inline-flex items-center gap-1 text-emerald-400 font-medium">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Uploaded
                      </span>
                    )}

                    {item.status === 'failed' && (
                      <span
                        className="inline-flex items-center gap-1 text-rose-400 font-medium"
                        title={item.errorMessage || 'Upload failed'}
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Failed
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Skipped files warning */}
      {warningMessage && (
        <div className="p-3 bg-amber-500/8 border-l-4 border-l-amber-500 border-y border-r border-y-amber-500/15 border-r-amber-500/15 rounded-lg text-xs text-amber-300 flex items-center gap-2 animate-slide-down">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          <span>{warningMessage}</span>
        </div>
      )}

      {/* Fatal/Global error feedback */}
      {overallError && (
        <div className="p-3 bg-rose-500/8 border-l-4 border-l-rose-500 border-y border-r border-y-rose-500/15 border-r-rose-500/15 rounded-lg text-xs text-rose-400 flex items-center gap-2 animate-slide-down">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          <span>{overallError}</span>
        </div>
      )}
    </div>
  );
};
