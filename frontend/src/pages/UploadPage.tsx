import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  FileUp,
  Loader2,
  PenTool,
  RefreshCw,
  Trash2,
} from 'lucide-react';
import { api, type CollectionItem, type DocumentItem, formatBytes } from '../services/api';
import {
  GlassDropdown,
  GlassPanel,
  GlassStatusIndicator,
  SectionHeading,
} from '../components/glass/GlassPrimitives';

interface UploadPageProps {
  collections: CollectionItem[];
  onUploaded: () => void;
}

export function UploadPage({ collections, onUploaded }: UploadPageProps) {
  const [selectedCollection, setSelectedCollection] = useState('default');
  const [isHandwritten, setIsHandwritten] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [recentDocs, setRecentDocs] = useState<DocumentItem[]>([]);
  const [notices, setNotices] = useState<string[]>([]);
  const [errors, setErrors] = useState<string[]>([]);

  const refreshDocs = () => {
    api
      .listDocuments()
      .then((res) => setRecentDocs(res.documents.slice(0, 12)))
      .catch(() => {});
  };

  useEffect(() => {
    refreshDocs();
    const timer = setInterval(refreshDocs, 2500);
    return () => clearInterval(timer);
  }, []);

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setUploading(true);
    setNotices([]);
    setErrors([]);
    try {
      const files = Array.from(fileList);
      const res = await api.uploadDocuments(files, selectedCollection, isHandwritten);
      const newNotices: string[] = [];
      for (const item of res.uploaded || []) {
        if (item.duplicate) {
          newNotices.push(item.message);
        } else {
          newNotices.push(`Queued '${item.document.original_name}' for local processing.`);
        }
      }
      setNotices(newNotices);
      setErrors((res.errors || []).map((e: any) => `${e.filename}: ${e.error}`));
      refreshDocs();
      onUploaded();
    } catch (err: any) {
      setErrors([err.message || 'Upload failed']);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="p-6 sm:p-8 lg:p-10 max-w-5xl mx-auto space-y-8">
      <SectionHeading
        title="BRING YOUR KNOWLEDGE IN."
        subtitle="Add documents, photographs and handwritten notes to your private knowledge library."
      />

      {/* Upload Options */}
      <GlassPanel className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="text-xs text-[var(--text-secondary)]">Destination Collection</span>
          <GlassDropdown
            label="Destination collection"
            value={selectedCollection}
            onChange={setSelectedCollection}
            options={collections.map((c) => ({ value: c.id, label: c.name }))}
          />
        </div>

        {/* Handwritten Notes Mode Toggle */}
        <button
          type="button"
          onClick={() => setIsHandwritten(!isHandwritten)}
          className={`flex items-center gap-3 px-4 py-2 rounded-xl border transition-all cursor-pointer text-left ${
            isHandwritten
              ? 'bg-[rgba(142,165,255,0.12)] border-[rgba(142,165,255,0.42)] shadow-[0_0_24px_-8px_rgba(142,165,255,0.45)]'
              : 'bg-[var(--glass-surface)] border-[var(--glass-border)] hover:border-[var(--glass-highlight)]'
          }`}
        >
          <PenTool
            className={`w-4 h-4 ${
              isHandwritten ? 'text-[var(--accent-blue)]' : 'text-[var(--text-muted)]'
            }`}
          />
          <div>
            <div className="text-xs font-medium text-[var(--text-primary)]">
              Handwritten Notes Mode {isHandwritten ? '· Active' : ''}
            </div>
            <div className="text-[11px] text-[var(--text-muted)]">
              {isHandwritten
                ? 'Handwriting OCR preprocessing & line segmentation enabled'
                : 'Enable for photographed handwritten pages'}
            </div>
          </div>
        </button>
      </GlassPanel>

      {/* Liquid Glass Drop Zone */}
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`relative flex flex-col items-center justify-center rounded-3xl border border-dashed p-12 text-center cursor-pointer transition-all duration-300 overflow-hidden ${
          dragging
            ? 'liquid-glass-elevated border-[var(--accent-blue)] shadow-[0_0_50px_-14px_rgba(142,165,255,0.55)]'
            : 'liquid-glass border-[rgba(255,255,255,0.18)] hover:border-[rgba(142,165,255,0.45)]'
        }`}
      >
        <input
          type="file"
          multiple
          className="hidden"
          accept=".pdf,.jpg,.jpeg,.png,.webp,.docx,.txt,.md,.pptx,.xlsx,.csv"
          onChange={(e) => handleFiles(e.target.files)}
        />

        <motion.div
          animate={uploading ? { scale: [1, 1.06, 1] } : { y: [0, -3, 0] }}
          transition={{ duration: 2.6, repeat: Infinity, ease: 'easeInOut' }}
          className="w-14 h-14 rounded-2xl liquid-glass-elevated flex items-center justify-center text-[var(--accent-blue)] mb-4"
        >
          {uploading ? (
            <Loader2 className="w-6 h-6 animate-spin" />
          ) : (
            <FileUp className="w-6 h-6" />
          )}
        </motion.div>

        <p className="text-base font-medium text-[var(--text-primary)]">
          {uploading ? 'Uploading files to local vault...' : 'Drop files here, or browse your computer'}
        </p>
        <p className="text-xs text-[var(--text-secondary)] mt-1.5 max-w-md">
          Supported: PDF, JPG, JPEG, PNG, WEBP, DOCX, PPTX, XLSX, CSV, TXT, MD
        </p>
        <span className="mt-4 px-4 py-1.5 rounded-full liquid-glass text-xs text-[var(--accent-blue)]">
          Browse Files
        </span>
      </label>

      {notices.length > 0 && (
        <div className="liquid-glass rounded-2xl px-4 py-3 text-xs text-[var(--accent-cyan)] space-y-1">
          {notices.map((n, i) => (
            <div key={i}>{n}</div>
          ))}
        </div>
      )}

      {errors.length > 0 && (
        <div className="rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-xs text-red-300 space-y-1">
          {errors.map((e, i) => (
            <div key={i}>{e}</div>
          ))}
        </div>
      )}

      {/* Processing Queue */}
      <div className="space-y-3">
        <div className="text-xs font-medium text-[var(--text-muted)] px-1">
          Processing Queue
        </div>

        {recentDocs.length === 0 ? (
          <GlassPanel className="p-8 text-center text-xs text-[var(--text-muted)]">
            No files uploaded yet.
          </GlassPanel>
        ) : (
          <div className="space-y-2">
            {recentDocs.map((doc) => {
              const statusKind =
                doc.status === 'Indexed successfully'
                  ? 'ok'
                  : doc.status === 'Processing failed'
                  ? 'error'
                  : 'neutral';
              const isBusy =
                doc.status !== 'Indexed successfully' && doc.status !== 'Processing failed';

              return (
                <GlassPanel
                  key={doc.id}
                  className="px-4 py-3 flex items-center justify-between gap-4"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-[var(--text-primary)] truncate">
                        {doc.original_name}
                      </span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded-md bg-[var(--glass-surface)] border border-[var(--glass-border)] text-[var(--text-muted)]">
                        {doc.file_type.replace('.', '').toUpperCase()}
                      </span>
                    </div>
                    <div className="text-xs text-[var(--text-muted)] mt-0.5">
                      {formatBytes(doc.file_size)} · {doc.page_count} page(s) ·{' '}
                      {doc.collection_name || 'General'}
                      {doc.error_message && (
                        <span className="text-red-300 ml-2">{doc.error_message}</span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <div className="flex items-center gap-2">
                      {isBusy && (
                        <Loader2 className="w-3.5 h-3.5 text-[var(--accent-blue)] animate-spin" />
                      )}
                      <GlassStatusIndicator
                        status={statusKind}
                        label={doc.status === 'Indexed successfully' ? 'Indexed' : doc.status}
                      />
                    </div>

                    <button
                      type="button"
                      onClick={() => api.reprocessDocument(doc.id, isHandwritten).then(refreshDocs)}
                      className="p-1.5 rounded-xl text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)] transition cursor-pointer"
                      title="Reprocess"
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => api.deleteDocument(doc.id).then(refreshDocs)}
                      className="p-1.5 rounded-xl text-[var(--text-muted)] hover:text-red-400 hover:bg-red-500/10 transition cursor-pointer"
                      title="Delete"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </GlassPanel>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
