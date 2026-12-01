import { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, ExternalLink, FileText } from 'lucide-react';
import type { SourceCitation } from '../../services/api';

export function EvidenceCard({
  source,
  onOpenDocument,
}: {
  source: SourceCitation;
  onOpenDocument?: (documentId: string) => void;
}) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="liquid-glass rounded-2xl transition-all duration-200 hover:border-[rgba(142,165,255,0.36)] hover:shadow-[0_0_24px_-10px_rgba(142,165,255,0.35)] overflow-hidden">
      <div className="flex items-center justify-between gap-3 px-3.5 py-2.5">
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-2.5 min-w-0 flex-1 text-left cursor-pointer"
        >
          <span className="px-2 py-0.5 rounded-lg text-[11px] font-medium bg-[rgba(142,165,255,0.14)] text-[var(--accent-blue)] border border-[rgba(142,165,255,0.24)] shrink-0">
            {source.evidence_id}
          </span>
          <FileText className="w-3.5 h-3.5 text-[var(--text-secondary)] shrink-0" />
          <span className="text-xs font-medium text-[var(--text-primary)] truncate">
            {source.document_name}
          </span>
          <span className="text-[11px] text-[var(--text-muted)] shrink-0">
            Page {source.page_number}
            {source.section_heading ? ` · ${source.section_heading}` : ''}
          </span>
        </button>

        <div className="flex items-center gap-1.5 shrink-0">
          {onOpenDocument && (
            <button
              type="button"
              onClick={() => onOpenDocument(source.document_id)}
              className="inline-flex items-center gap-1 text-[11px] px-2 py-1 rounded-lg text-[var(--accent-cyan)] hover:bg-[var(--glass-elevated)] transition cursor-pointer"
              title="Open document preview"
            >
              <span>Open</span>
              <ExternalLink className="w-3 h-3" />
            </button>
          )}
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            aria-label={expanded ? 'Collapse passage' : 'Expand passage'}
            className="p-1 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--glass-elevated)] transition cursor-pointer"
          >
            <ChevronDown
              className={`w-3.5 h-3.5 transition-transform duration-200 ${
                expanded ? 'rotate-180' : ''
              }`}
            />
          </button>
        </div>
      </div>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-3.5 pb-3 pt-1 border-t border-[var(--glass-border)] text-xs text-[var(--text-secondary)] leading-relaxed whitespace-pre-wrap">
              {source.supporting_passage}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
