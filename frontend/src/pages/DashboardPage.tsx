import { useEffect, useState } from 'react';
import {
  FileText,
  FolderOpen,
  Layers,
  MessageSquare,
  ScanText,
  Upload,
} from 'lucide-react';
import { api, formatBytes } from '../services/api';
import {
  GlassButton,
  GlassCard,
  GlassPanel,
  GlassStatusIndicator,
  SectionHeading,
} from '../components/glass/GlassPrimitives';

interface DashboardPageProps {
  onNavigate: (tab: string) => void;
  onSelectConversation: (convId: string) => void;
}

export function DashboardPage({ onNavigate, onSelectConversation }: DashboardPageProps) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getDashboard()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 text-sm text-[var(--text-secondary)]">
        Loading your knowledge space...
      </div>
    );
  }

  const stats = data?.stats || {};
  const status = data?.status || {};
  const ollama = status?.ollama || {};

  return (
    <div className="p-6 sm:p-8 lg:p-10 max-w-6xl mx-auto space-y-8">
      {/* Hero Section */}
      <SectionHeading
        title="YOUR KNOWLEDGE SPACE"
        subtitle="Everything you've taught your AI, in one place."
        action={
          <div className="flex items-center gap-2.5">
            <GlassButton variant="primary" onClick={() => onNavigate('upload')}>
              <Upload className="w-3.5 h-3.5" />
              <span>Upload Knowledge</span>
            </GlassButton>
            <GlassButton onClick={() => onNavigate('chat')}>Ask AI</GlassButton>
          </div>
        }
      />

      {/* 4 Glass Metric Panels */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricPanel
          icon={<FileText className="w-4 h-4 text-[var(--accent-blue)]" />}
          label="Documents"
          value={String(stats.total_documents ?? 0)}
          sub={`${stats.indexed_documents ?? 0} indexed`}
        />
        <MetricPanel
          icon={<Layers className="w-4 h-4 text-[var(--accent-lavender)]" />}
          label="Indexed Pages"
          value={String(stats.total_pages ?? 0)}
          sub={`${stats.total_chunks ?? 0} searchable chunks`}
        />
        <MetricPanel
          icon={<ScanText className="w-4 h-4 text-[var(--accent-cyan)]" />}
          label="Extracted Text"
          value={`${((stats.total_characters ?? 0) / 1000).toFixed(1)}k`}
          sub={`characters · ${formatBytes(stats.total_size_bytes ?? 0)}`}
        />
        <MetricPanel
          icon={<FolderOpen className="w-4 h-4 text-[var(--accent-silver)]" />}
          label="Knowledge Collections"
          value={String(stats.total_collections ?? 1)}
          sub={
            stats.needs_review_count > 0
              ? `${stats.needs_review_count} need OCR review`
              : 'All documents verified'
          }
        />
      </div>

      {/* Horizontal System Health */}
      <GlassPanel className="px-5 py-4">
        <div className="text-xs font-medium text-[var(--text-muted)] mb-3">System Health</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <GlassStatusIndicator
            status={ollama.service_running && ollama.has_models ? 'ok' : 'warn'}
            label={
              ollama.service_running
                ? ollama.has_models
                  ? `Ollama (${ollama.models.length} model)`
                  : 'Ollama (no models)'
                : 'Ollama offline'
            }
          />
          <GlassStatusIndicator
            status={status.ocr?.available ? 'ok' : 'error'}
            label={status.ocr?.available ? 'OCR Engine Ready' : 'OCR Unavailable'}
          />
          <GlassStatusIndicator status="ok" label="SQLite + ChromaDB" />
          <GlassStatusIndicator
            status={status.offline_mode ? 'ok' : 'warn'}
            label={status.offline_mode ? 'Offline Verified' : 'Monitor Paused'}
          />
          <GlassStatusIndicator
            status={status.strict_mode ? 'ok' : 'warn'}
            label={status.strict_mode ? 'Strict Grounding ON' : 'Flexible Mode'}
          />
        </div>
      </GlassPanel>

      {/* Editorial Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div>
          <div className="flex items-center justify-between mb-3 px-1">
            <h2 className="text-sm font-medium text-[var(--text-primary)]">Recent Uploads</h2>
            <button
              type="button"
              onClick={() => onNavigate('library')}
              className="text-xs text-[var(--accent-blue)] hover:underline cursor-pointer"
            >
              Open Library
            </button>
          </div>
          <div className="border-t border-[var(--glass-border)]">
            {stats.recent_documents?.length ? (
              stats.recent_documents.map((doc: any) => (
                <div
                  key={doc.id}
                  onClick={() => onNavigate('library')}
                  className="flex items-center justify-between gap-3 py-3 px-2 border-b border-[var(--glass-border)] hover:bg-[var(--glass-surface)] transition-colors cursor-pointer"
                >
                  <div className="min-w-0">
                    <div className="text-sm text-[var(--text-primary)] truncate">
                      {doc.original_name}
                    </div>
                    <div className="text-xs text-[var(--text-muted)] mt-0.5">
                      {doc.collection_name || 'General'} · {doc.page_count} page(s) ·{' '}
                      {formatBytes(doc.file_size)}
                    </div>
                  </div>
                  <GlassStatusIndicator
                    status={doc.status === 'Indexed successfully' ? 'ok' : 'neutral'}
                    label={doc.status === 'Indexed successfully' ? 'Indexed' : doc.status}
                  />
                </div>
              ))
            ) : (
              <p className="text-xs text-[var(--text-muted)] py-6 px-2">
                No documents uploaded yet.
              </p>
            )}
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-3 px-1">
            <h2 className="text-sm font-medium text-[var(--text-primary)]">
              Recent Conversations
            </h2>
            <button
              type="button"
              onClick={() => onNavigate('chat')}
              className="text-xs text-[var(--accent-blue)] hover:underline cursor-pointer"
            >
              Open Chat
            </button>
          </div>
          <div className="border-t border-[var(--glass-border)]">
            {data?.recent_conversations?.length ? (
              data.recent_conversations.map((conv: any) => (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => {
                    onSelectConversation(conv.id);
                    onNavigate('chat');
                  }}
                  className="w-full text-left flex items-center justify-between gap-3 py-3 px-2 border-b border-[var(--glass-border)] hover:bg-[var(--glass-surface)] transition-colors cursor-pointer"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <MessageSquare className="w-3.5 h-3.5 text-[var(--accent-blue)] shrink-0" />
                    <span className="text-sm text-[var(--text-primary)] truncate">
                      {conv.title}
                    </span>
                  </div>
                  <span className="text-xs text-[var(--text-muted)] shrink-0">
                    {conv.message_count ?? 0} messages
                  </span>
                </button>
              ))
            ) : (
              <p className="text-xs text-[var(--text-muted)] py-6 px-2">
                No conversations yet.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricPanel({
  icon,
  label,
  value,
  sub,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  sub: string;
}) {
  return (
    <GlassCard className="p-5">
      <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
        <span>{label}</span>
        {icon}
      </div>
      <div className="text-3xl font-medium tracking-tight text-[var(--text-primary)] mt-3 tabular-nums">
        {value}
      </div>
      <div className="text-xs text-[var(--text-muted)] mt-1">{sub}</div>
    </GlassCard>
  );
}
