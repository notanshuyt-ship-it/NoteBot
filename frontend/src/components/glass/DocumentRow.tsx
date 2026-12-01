import { Eye, FileText, RefreshCw, Trash2 } from 'lucide-react';
import { type CollectionItem, type DocumentItem, formatBytes } from '../../services/api';
import { GlassStatusIndicator } from './GlassPrimitives';

export function DocumentRow({
  doc,
  collections,
  onPreview,
  onMove,
  onReprocess,
  onDelete,
}: {
  doc: DocumentItem;
  collections: CollectionItem[];
  onPreview: (docId: string) => void;
  onMove: (docId: string, collectionId: string) => void;
  onReprocess: (docId: string) => void;
  onDelete: (docId: string) => void;
}) {
  const statusKind =
    doc.status === 'Indexed successfully'
      ? 'ok'
      : doc.status === 'Processing failed'
      ? 'error'
      : 'neutral';

  return (
    <div className="group flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-4 py-3.5 border-b border-[var(--glass-border)] last:border-b-0 hover:bg-[var(--glass-surface)] transition-colors">
      <div className="flex items-start gap-3 min-w-0 flex-1">
        <div className="p-2 rounded-xl bg-[var(--glass-surface)] border border-[var(--glass-border)] text-[var(--accent-blue)] shrink-0 mt-0.5">
          <FileText className="w-4 h-4" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <button
              type="button"
              onClick={() => onPreview(doc.id)}
              className="text-sm font-medium text-[var(--text-primary)] hover:text-[var(--accent-blue)] transition truncate text-left cursor-pointer"
            >
              {doc.original_name}
            </button>
            <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-md bg-[var(--glass-surface)] text-[var(--text-muted)] border border-[var(--glass-border)]">
              {doc.file_type.replace('.', '').toUpperCase()}
            </span>
            {Boolean(doc.needs_review) && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-400/15 text-amber-300 border border-amber-400/25">
                Needs OCR review
              </span>
            )}
          </div>
          <div className="flex items-center flex-wrap gap-x-3 gap-y-1 text-xs text-[var(--text-muted)] mt-1">
            <span>{doc.collection_name || 'General'}</span>
            <span>·</span>
            <span>{formatBytes(doc.file_size)}</span>
            <span>·</span>
            <span>{doc.page_count} page(s)</span>
            <span>·</span>
            <span>{doc.chunk_count ?? 0} chunks</span>
            {doc.ocr_confidence !== null && (
              <>
                <span>·</span>
                <span>OCR {(doc.ocr_confidence * 100).toFixed(0)}%</span>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0 pl-11 sm:pl-0">
        <GlassStatusIndicator
          status={statusKind}
          label={doc.status === 'Indexed successfully' ? 'Indexed' : doc.status}
        />

        <select
          aria-label="Move document to collection"
          value={doc.collection_id}
          onChange={(e) => onMove(doc.id, e.target.value)}
          className="text-xs px-2.5 py-1 rounded-lg liquid-glass text-[var(--text-secondary)] outline-none cursor-pointer ml-2"
        >
          {collections.map((c) => (
            <option key={c.id} value={c.id} className="bg-[#12141C] text-[#F5F6FA]">
              {c.name}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={() => onPreview(doc.id)}
          className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-xl liquid-glass text-[var(--text-primary)] hover:border-[var(--glass-highlight)] transition cursor-pointer"
        >
          <Eye className="w-3.5 h-3.5 text-[var(--accent-blue)]" />
          <span>Read</span>
        </button>

        <button
          type="button"
          onClick={() => onReprocess(doc.id)}
          className="p-1.5 rounded-xl text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)] transition cursor-pointer"
          title="Reprocess document"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>

        <button
          type="button"
          onClick={() => onDelete(doc.id)}
          className="p-1.5 rounded-xl text-[var(--text-muted)] hover:text-red-400 hover:bg-red-500/10 transition cursor-pointer"
          title="Delete document"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
