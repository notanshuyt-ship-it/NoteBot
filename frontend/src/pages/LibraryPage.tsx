import { useEffect, useState } from 'react';
import {
  Check,
  Edit3,
  Folder,
  FolderPlus,
  Save,
  Search,
  X,
} from 'lucide-react';
import {
  api,
  type CollectionItem,
  type DocumentItem,
  type DocumentPage,
  formatBytes,
} from '../services/api';
import {
  GlassButton,
  GlassDropdown,
  GlassInput,
  GlassModal,
  GlassPanel,
  SectionHeading,
} from '../components/glass/GlassPrimitives';
import { DocumentRow } from '../components/glass/DocumentRow';

interface LibraryPageProps {
  collections: CollectionItem[];
  onCollectionsChanged: () => void;
  initialDocId?: string | null;
}

export function LibraryPage({
  collections,
  onCollectionsChanged,
  initialDocId,
}: LibraryPageProps) {
  const [selectedCollection, setSelectedCollection] = useState<string>('');
  const [fileTypeFilter, setFileTypeFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [newColName, setNewColName] = useState('');

  // Document Reader Modal
  const [previewDoc, setPreviewDoc] = useState<DocumentItem | null>(null);
  const [previewPages, setPreviewPages] = useState<DocumentPage[]>([]);
  const [previewChunksCount, setPreviewChunksCount] = useState(0);
  const [activePageIdx, setActivePageIdx] = useState(0);
  const [editingPage, setEditingPage] = useState<number | null>(null);
  const [editText, setEditText] = useState('');
  const [savingPage, setSavingPage] = useState(false);

  const loadDocs = () => {
    api
      .listDocuments({
        collection_id: selectedCollection || undefined,
        file_type: fileTypeFilter || undefined,
        status: statusFilter || undefined,
        search: searchTerm || undefined,
      })
      .then((res) => setDocs(res.documents))
      .catch(() => {});
  };

  useEffect(() => {
    loadDocs();
  }, [selectedCollection, fileTypeFilter, statusFilter, searchTerm]);

  useEffect(() => {
    if (initialDocId) {
      openPreview(initialDocId);
    }
  }, [initialDocId]);

  const openPreview = async (docId: string) => {
    const res = await api.getDocumentDetail(docId);
    setPreviewDoc(res.document);
    setPreviewPages(res.pages);
    setPreviewChunksCount(res.chunks.length);
    setActivePageIdx(0);
    setEditingPage(null);
  };

  const handleCreateCollection = async () => {
    if (!newColName.trim()) return;
    await api.createCollection(newColName.trim());
    setNewColName('');
    onCollectionsChanged();
  };

  const handleRenameCollection = async (col: CollectionItem) => {
    const next = prompt('Rename collection:', col.name);
    if (next && next.trim() && next.trim() !== col.name) {
      await api.renameCollection(col.id, next.trim());
      onCollectionsChanged();
    }
  };

  const handleDeleteCollection = async (col: CollectionItem) => {
    if (col.id === 'default') return;
    if (!confirm(`Delete collection '${col.name}' and all its documents?`)) return;
    await api.deleteCollection(col.id);
    if (selectedCollection === col.id) setSelectedCollection('');
    onCollectionsChanged();
    loadDocs();
  };

  const handleSaveCorrection = async (pageNum: number) => {
    if (!previewDoc) return;
    setSavingPage(true);
    try {
      const res = await api.updatePageText(previewDoc.id, pageNum, editText, true);
      setPreviewDoc(res.document);
      setPreviewPages(res.pages);
      setEditingPage(null);
      loadDocs();
    } finally {
      setSavingPage(false);
    }
  };

  const currentPage = previewPages[activePageIdx];

  return (
    <div className="p-6 sm:p-8 lg:p-10 max-w-6xl mx-auto space-y-7">
      <SectionHeading
        title="YOUR KNOWLEDGE LIBRARY"
        subtitle="Every document, organized and searchable."
        action={
          <div className="flex items-center gap-2">
            <GlassInput
              value={newColName}
              onChange={setNewColName}
              placeholder="New collection..."
              className="w-44"
            />
            <GlassButton variant="primary" onClick={handleCreateCollection}>
              <FolderPlus className="w-3.5 h-3.5" />
              <span>Create</span>
            </GlassButton>
          </div>
        }
      />

      {/* Minimal Glass Collection Folders */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setSelectedCollection('')}
          className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-2xl text-xs font-medium transition cursor-pointer ${
            selectedCollection === ''
              ? 'bg-[rgba(142,165,255,0.16)] border border-[rgba(142,165,255,0.4)] text-[var(--text-primary)]'
              : 'liquid-glass text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
          }`}
        >
          <Folder className="w-3.5 h-3.5 text-[var(--accent-blue)]" />
          <span>All Collections</span>
        </button>

        {collections.map((c) => {
          const active = selectedCollection === c.id;
          return (
            <div
              key={c.id}
              className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-2xl text-xs transition ${
                active
                  ? 'bg-[rgba(142,165,255,0.16)] border border-[rgba(142,165,255,0.4)] text-[var(--text-primary)]'
                  : 'liquid-glass text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              <button
                type="button"
                onClick={() => setSelectedCollection(c.id)}
                className="inline-flex items-center gap-2 cursor-pointer"
              >
                <Folder className="w-3.5 h-3.5 text-[var(--accent-lavender)]" />
                <span>{c.name}</span>
                <span className="text-[11px] text-[var(--text-muted)]">{c.document_count}</span>
              </button>
              {c.id !== 'default' && (
                <span className="inline-flex items-center gap-1 ml-1">
                  <button
                    type="button"
                    onClick={() => handleRenameCollection(c)}
                    className="opacity-60 hover:opacity-100 cursor-pointer"
                    title="Rename collection"
                  >
                    <Edit3 className="w-3 h-3" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteCollection(c)}
                    className="opacity-60 hover:opacity-100 hover:text-red-400 cursor-pointer"
                    title="Delete collection"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}
            </div>
          );
        })}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <GlassInput
          value={searchTerm}
          onChange={setSearchTerm}
          placeholder="Filter by document title..."
          icon={<Search className="w-4 h-4" />}
          className="flex-1 min-w-[220px]"
        />
        <GlassDropdown
          label="Filter by file type"
          value={fileTypeFilter}
          onChange={setFileTypeFilter}
          options={[
            { value: '', label: 'All Types' },
            ...['.pdf', '.docx', '.pptx', '.xlsx', '.csv', '.txt', '.md', '.png', '.jpg', '.jpeg', '.webp'].map(
              (t) => ({ value: t, label: t.toUpperCase() })
            ),
          ]}
        />
        <GlassDropdown
          label="Filter by status"
          value={statusFilter}
          onChange={setStatusFilter}
          options={[
            { value: '', label: 'All Statuses' },
            { value: 'Indexed successfully', label: 'Indexed' },
            { value: 'Processing failed', label: 'Failed' },
            { value: 'Running OCR', label: 'Running OCR' },
          ]}
        />
      </div>

      {/* List-first Archive */}
      <GlassPanel className="overflow-hidden">
        {docs.length === 0 ? (
          <div className="p-10 text-center text-sm text-[var(--text-muted)]">
            No documents match your current filter.
          </div>
        ) : (
          <div>
            {docs.map((doc) => (
              <DocumentRow
                key={doc.id}
                doc={doc}
                collections={collections}
                onPreview={openPreview}
                onMove={(id, colId) =>
                  api.moveDocument(id, colId).then(() => {
                    loadDocs();
                    onCollectionsChanged();
                  })
                }
                onReprocess={(id) => api.reprocessDocument(id).then(loadDocs)}
                onDelete={(id) =>
                  api.deleteDocument(id).then(() => {
                    if (previewDoc?.id === id) setPreviewDoc(null);
                    loadDocs();
                    onCollectionsChanged();
                  })
                }
              />
            ))}
          </div>
        )}
      </GlassPanel>

      {/* Polished Document Reader & OCR Correction Modal */}
      <GlassModal
        open={Boolean(previewDoc)}
        onClose={() => setPreviewDoc(null)}
        title={previewDoc?.original_name || ''}
        subtitle={
          previewDoc
            ? `${previewDoc.file_type.toUpperCase()} · ${formatBytes(previewDoc.file_size)} · ${
                previewDoc.page_count
              } page(s) · ${previewChunksCount} chunks${
                previewDoc.ocr_confidence !== null
                  ? ` · OCR ${(previewDoc.ocr_confidence * 100).toFixed(0)}%`
                  : ''
              }`
            : ''
        }
        maxWidth="max-w-4xl"
      >
        <div className="p-6 space-y-5">
          {/* Page Navigation Strip */}
          {previewPages.length > 1 && (
            <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
              {previewPages.map((pg, idx) => (
                <button
                  key={pg.id}
                  type="button"
                  onClick={() => {
                    setActivePageIdx(idx);
                    setEditingPage(null);
                  }}
                  className={`px-3 py-1 rounded-xl text-xs shrink-0 transition cursor-pointer ${
                    activePageIdx === idx
                      ? 'bg-[rgba(142,165,255,0.2)] text-[var(--accent-blue)] border border-[rgba(142,165,255,0.4)]'
                      : 'liquid-glass text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  Page {pg.page_number}
                </button>
              ))}
            </div>
          )}

          {currentPage ? (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs">
                  <span className="font-medium text-[var(--accent-blue)]">
                    Page {currentPage.page_number}
                  </span>
                  {currentPage.section_heading && (
                    <span className="text-[var(--text-secondary)]">
                      · {currentPage.section_heading}
                    </span>
                  )}
                  {currentPage.corrected_text !== null && (
                    <span className="inline-flex items-center gap-1 text-emerald-400">
                      <Check className="w-3 h-3" /> User Corrected
                    </span>
                  )}
                </div>

                {editingPage !== currentPage.page_number ? (
                  <GlassButton
                    size="sm"
                    onClick={() => {
                      const displayed =
                        currentPage.corrected_text !== null &&
                        currentPage.corrected_text !== undefined
                          ? currentPage.corrected_text
                          : currentPage.raw_text;
                      setEditingPage(currentPage.page_number);
                      setEditText(displayed);
                    }}
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                    <span>Edit Extracted Text</span>
                  </GlassButton>
                ) : (
                  <div className="flex items-center gap-2">
                    <GlassButton
                      size="sm"
                      variant="primary"
                      disabled={savingPage}
                      onClick={() => handleSaveCorrection(currentPage.page_number)}
                    >
                      <Save className="w-3.5 h-3.5" />
                      <span>{savingPage ? 'Reindexing...' : 'Save & Reindex'}</span>
                    </GlassButton>
                    <GlassButton size="sm" variant="ghost" onClick={() => setEditingPage(null)}>
                      Cancel
                    </GlassButton>
                  </div>
                )}
              </div>

              {editingPage === currentPage.page_number ? (
                <textarea
                  rows={12}
                  value={editText}
                  onChange={(e) => setEditText(e.target.value)}
                  className="w-full p-4 rounded-2xl liquid-glass-input text-xs sm:text-sm font-mono text-[var(--text-primary)] outline-none leading-relaxed"
                />
              ) : (
                <div className="p-5 rounded-2xl bg-[rgba(255,255,255,0.025)] border border-[var(--glass-border)] text-sm text-[var(--text-primary)] leading-[1.75] whitespace-pre-wrap">
                  {(currentPage.corrected_text !== null &&
                  currentPage.corrected_text !== undefined
                    ? currentPage.corrected_text
                    : currentPage.raw_text) || '(No text extracted on this page)'}
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-[var(--text-muted)]">No extracted pages available.</p>
          )}
        </div>
      </GlassModal>
    </div>
  );
}
