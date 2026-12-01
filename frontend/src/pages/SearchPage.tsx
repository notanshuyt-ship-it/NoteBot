import { useState } from 'react';
import { motion } from 'framer-motion';
import { ExternalLink, FileText, Search } from 'lucide-react';
import { api, type CollectionItem } from '../services/api';
import {
  GlassButton,
  GlassDropdown,
  GlassPanel,
  SectionHeading,
} from '../components/glass/GlassPrimitives';

interface SearchPageProps {
  collections: CollectionItem[];
  onOpenDocument: (docId: string) => void;
}

export function SearchPage({ collections, onOpenDocument }: SearchPageProps) {
  const [query, setQuery] = useState('');
  const [collectionId, setCollectionId] = useState('all');
  const [mode, setMode] = useState<'hybrid' | 'semantic' | 'keyword'>('hybrid');
  const [results, setResults] = useState<any[]>([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await api.searchKnowledge(
        query.trim(),
        collectionId === 'all' ? null : [collectionId],
        mode
      );
      setResults(res.results || []);
      setSearched(true);
    } finally {
      setLoading(false);
    }
  };

  const highlightText = (text: string, q: string) => {
    const terms = q
      .trim()
      .split(/\s+/)
      .filter((t) => t.length >= 2)
      .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    if (terms.length === 0) return text;
    const regex = new RegExp(`(${terms.join('|')})`, 'gi');
    const parts = text.split(regex);
    return parts.map((part, i) =>
      regex.test(part) ? (
        <mark
          key={i}
          className="bg-[rgba(142,165,255,0.24)] text-[var(--text-primary)] rounded px-1 py-0.5 border border-[rgba(142,165,255,0.3)]"
        >
          {part}
        </mark>
      ) : (
        part
      )
    );
  };

  return (
    <div className="p-6 sm:p-8 lg:p-10 max-w-5xl mx-auto space-y-7">
      <SectionHeading
        title="EXPLORE YOUR KNOWLEDGE."
        subtitle="Search across your private documents offline using hybrid semantic vectors and FTS5 keywords."
      />

      {/* Large Glass Search Input */}
      <form onSubmit={handleSearch} className="space-y-3">
        <div className="liquid-glass-input rounded-2xl p-2 pl-4 flex flex-col sm:flex-row sm:items-center gap-2">
          <div className="flex items-center gap-3 flex-1">
            <Search className="w-4 h-4 text-[var(--accent-blue)] shrink-0" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search concepts, definitions, formulas, or keywords..."
              className="w-full bg-transparent py-2 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] outline-none"
            />
          </div>

          <div className="flex items-center gap-2 justify-end">
            <GlassDropdown
              label="Collection scope"
              value={collectionId}
              onChange={setCollectionId}
              options={[
                { value: 'all', label: 'All Collections' },
                ...collections.map((c) => ({ value: c.id, label: c.name })),
              ]}
            />
            <GlassDropdown
              label="Search mode"
              value={mode}
              onChange={(v) => setMode(v as 'hybrid' | 'semantic' | 'keyword')}
              options={[
                { value: 'hybrid', label: 'Hybrid' },
                { value: 'semantic', label: 'Semantic' },
                { value: 'keyword', label: 'Keyword (FTS5)' },
              ]}
            />
            <GlassButton type="submit" variant="primary" disabled={loading}>
              {loading ? 'Searching...' : 'Search'}
            </GlassButton>
          </div>
        </div>
      </form>

      {/* Editorial Search Results */}
      {searched && (
        <div className="space-y-3">
          <div className="text-xs text-[var(--text-muted)] px-1">
            Found {results.length} matching passage(s)
          </div>

          {results.length === 0 ? (
            <GlassPanel className="p-8 text-center text-sm text-[var(--text-muted)]">
              No matching passages found in your selected scope.
            </GlassPanel>
          ) : (
            <div className="divide-y divide-[var(--glass-border)] border-t border-[var(--glass-border)]">
              {results.map((r, i) => (
                <motion.div
                  key={`${r.chunk_id}_${i}`}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2, delay: Math.min(i * 0.03, 0.2) }}
                  className="py-5 px-2 space-y-2.5 hover:bg-[var(--glass-surface)] transition-colors rounded-xl"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 text-xs">
                      <FileText className="w-3.5 h-3.5 text-[var(--accent-blue)]" />
                      <span className="font-medium text-[var(--text-primary)]">
                        {r.document_name}
                      </span>
                      <span className="text-[var(--text-muted)]">
                        · Page {r.page_number}
                        {r.section_heading ? ` · ${r.section_heading}` : ''}
                      </span>
                    </div>

                    <div className="flex items-center gap-3">
                      <span className="text-[11px] text-[var(--text-muted)] tabular-nums">
                        Relevance {(Number(r.score || 0) * 100).toFixed(0)}%
                      </span>
                      <button
                        type="button"
                        onClick={() => onOpenDocument(r.document_id)}
                        className="inline-flex items-center gap-1 text-xs text-[var(--accent-cyan)] hover:underline cursor-pointer"
                      >
                        <span>Open Document</span>
                        <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>

                  <p className="text-sm text-[var(--text-secondary)] leading-[1.7] whitespace-pre-wrap">
                    {highlightText(r.content, query)}
                  </p>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
