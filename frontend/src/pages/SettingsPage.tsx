import { useEffect, useState } from 'react';
import {
  Archive,
  Brain,
  Cpu,
  HardDrive,
  RefreshCw,
  ScanText,
  ShieldCheck,
  Sliders,
} from 'lucide-react';
import { api, formatBytes } from '../services/api';
import {
  GlassButton,
  GlassDropdown,
  GlassPanel,
  GlassStatusIndicator,
  SectionHeading,
} from '../components/glass/GlassPrimitives';

type SettingsSection =
  | 'local_ai'
  | 'model_config'
  | 'ocr'
  | 'hardware'
  | 'storage'
  | 'privacy';

const SECTIONS: { id: SettingsSection; label: string; icon: React.ReactNode }[] = [
  { id: 'local_ai', label: 'Local AI', icon: <Brain className="w-4 h-4" /> },
  { id: 'model_config', label: 'Model Configuration', icon: <Sliders className="w-4 h-4" /> },
  { id: 'ocr', label: 'OCR & Scanning', icon: <ScanText className="w-4 h-4" /> },
  { id: 'hardware', label: 'Hardware Information', icon: <Cpu className="w-4 h-4" /> },
  { id: 'storage', label: 'Storage & Backups', icon: <HardDrive className="w-4 h-4" /> },
  { id: 'privacy', label: 'Privacy & Offline', icon: <ShieldCheck className="w-4 h-4" /> },
];

interface SettingsPageProps {
  onSettingsUpdated: () => void;
}

export function SettingsPage({ onSettingsUpdated }: SettingsPageProps) {
  const [activeSection, setActiveSection] = useState<SettingsSection>('local_ai');
  const [info, setInfo] = useState<any>(null);
  const [form, setForm] = useState<any>({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  const load = () => {
    api.getSettings().then((res) => {
      setInfo(res);
      setForm(res.settings);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMessage('');
    try {
      await api.updateSettings(form);
      setMessage('Preferences saved.');
      onSettingsUpdated();
      load();
    } finally {
      setSaving(false);
    }
  };

  const handleBackup = async () => {
    const res = await api.createBackup();
    setMessage(`Backup created: ${res.backup_filename} (${formatBytes(res.size_bytes)})`);
    load();
  };

  const handleRebuild = async () => {
    const res = await api.rebuildIndex();
    setMessage(`Index rebuilt: ${res.reindexed} document(s) reindexed, ${res.failed} failed.`);
  };

  if (!info) {
    return (
      <div className="p-8 text-sm text-[var(--text-secondary)]">Loading preferences...</div>
    );
  }

  const hw = info.hardware || {};
  const ollama = info.ollama || {};
  const models: any[] = ollama.models || [];

  return (
    <div className="p-6 sm:p-8 lg:p-10 max-w-6xl mx-auto space-y-7">
      <SectionHeading
        title="Preferences"
        subtitle="Configure local AI inference, OCR scanning, hardware profiles, backups, and offline verification."
        action={
          <GlassButton variant="primary" disabled={saving} onClick={handleSave}>
            {saving ? 'Saving...' : 'Save Preferences'}
          </GlassButton>
        }
      />

      {message && (
        <div className="liquid-glass rounded-2xl px-4 py-2.5 text-xs text-[var(--accent-cyan)]">
          {message}
        </div>
      )}

      {/* Two-column macOS Preferences Layout */}
      <div className="grid grid-cols-1 md:grid-cols-[240px_1fr] gap-6 items-start">
        {/* Left Navigation */}
        <GlassPanel className="p-2 space-y-1">
          {SECTIONS.map((s) => {
            const active = activeSection === s.id;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => setActiveSection(s.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs font-medium transition cursor-pointer ${
                  active
                    ? 'bg-[var(--glass-elevated)] text-[var(--text-primary)] border border-[var(--glass-border)]'
                    : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)]'
                }`}
              >
                <span className={active ? 'text-[var(--accent-blue)]' : 'text-[var(--text-muted)]'}>
                  {s.icon}
                </span>
                <span>{s.label}</span>
              </button>
            );
          })}
        </GlassPanel>

        {/* Right Selected Settings Panel */}
        <GlassPanel className="p-6 space-y-6">
          {activeSection === 'local_ai' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">Local AI Engine</h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  All inference runs through your local Ollama service at 127.0.0.1:11434.
                </p>
              </div>

              <GlassStatusIndicator
                status={ollama.service_running && ollama.has_models ? 'ok' : 'warn'}
                label={
                  ollama.service_running
                    ? ollama.has_models
                      ? `Ollama running · ${models.length} local model(s) installed`
                      : 'Ollama running · No models pulled yet'
                    : ollama.error || 'Ollama not running'
                }
              />

              <div className="space-y-2">
                <label className="block text-xs text-[var(--text-secondary)]">
                  Default Local Model
                </label>
                <GlassDropdown
                  label="Default local model"
                  value={form.default_ollama_model || ''}
                  onChange={(v) => setForm({ ...form, default_ollama_model: v })}
                  options={[
                    ...models.map((m) => ({
                      value: m.name,
                      label: `${m.name} (${formatBytes(m.size_bytes)})`,
                    })),
                    ...(!models.some((m) => m.name === form.default_ollama_model) &&
                    form.default_ollama_model
                      ? [
                          {
                            value: form.default_ollama_model,
                            label: `${form.default_ollama_model} (not installed)`,
                          },
                        ]
                      : []),
                  ]}
                />
              </div>

              <ToggleRow
                label="Strict Knowledge Mode"
                description="Require every answer to be strictly grounded in your uploaded documents."
                checked={Boolean(form.strict_knowledge_mode)}
                onChange={(v) => setForm({ ...form, strict_knowledge_mode: v })}
              />
            </div>
          )}

          {activeSection === 'model_config' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">
                  Model &amp; Retrieval Configuration
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Fine-tune generation determinism and hybrid evidence thresholds.
                </p>
              </div>

              <div className="space-y-2">
                <div className="flex justify-between text-xs">
                  <span className="text-[var(--text-secondary)]">Temperature</span>
                  <span className="text-[var(--text-primary)] tabular-nums">
                    {form.temperature ?? 0.1}
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="0.7"
                  step="0.05"
                  value={form.temperature ?? 0.1}
                  onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
                  className="w-full accent-[var(--accent-blue)] cursor-pointer"
                />
              </div>

              <div className="space-y-2">
                <div className="flex justify-between text-xs">
                  <span className="text-[var(--text-secondary)]">
                    Evidence Relevance Threshold
                  </span>
                  <span className="text-[var(--text-primary)] tabular-nums">
                    {form.relevance_threshold ?? 0.22}
                  </span>
                </div>
                <input
                  type="range"
                  min="0.05"
                  max="0.6"
                  step="0.05"
                  value={form.relevance_threshold ?? 0.22}
                  onChange={(e) =>
                    setForm({ ...form, relevance_threshold: parseFloat(e.target.value) })
                  }
                  className="w-full accent-[var(--accent-blue)] cursor-pointer"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="block text-xs text-[var(--text-secondary)]">
                    Retrieval Top-K Passages
                  </label>
                  <input
                    type="number"
                    min={2}
                    max={20}
                    value={form.retrieval_top_k ?? 6}
                    onChange={(e) =>
                      setForm({ ...form, retrieval_top_k: parseInt(e.target.value, 10) })
                    }
                    className="w-full liquid-glass-input rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] outline-none"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="block text-xs text-[var(--text-secondary)]">
                    Max Context Length
                  </label>
                  <input
                    type="number"
                    min={1024}
                    max={32768}
                    step={512}
                    value={form.max_context_length ?? 4096}
                    onChange={(e) =>
                      setForm({ ...form, max_context_length: parseInt(e.target.value, 10) })
                    }
                    className="w-full liquid-glass-input rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {activeSection === 'ocr' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">
                  OCR &amp; Document Scanning
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Local RapidOCR (PaddleOCR ONNX) and OpenCV image enhancement pipeline.
                </p>
              </div>

              <ToggleRow
                label="OpenCV Image Preprocessing"
                description="Automatically correct rotation, page perspective, and shadows before OCR."
                checked={Boolean(form.ocr_preprocess)}
                onChange={(v) => setForm({ ...form, ocr_preprocess: v })}
              />
              <ToggleRow
                label="Manual OCR Review Flagging"
                description="Flag low-confidence OCR pages for manual inspection and correction."
                checked={Boolean(form.ocr_manual_review)}
                onChange={(v) => setForm({ ...form, ocr_manual_review: v })}
              />
            </div>
          )}

          {activeSection === 'hardware' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">
                  Hardware &amp; Model Compatibility
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Detected local system resources and recommended Ollama model profiles.
                </p>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <InfoCell label="OS" value={hw.os} />
                <InfoCell label="CPU" value={`${hw.cpu_cores}C / ${hw.cpu_threads}T`} />
                <InfoCell
                  label="RAM"
                  value={`${hw.total_ram_gb} GB (${hw.available_ram_gb} free)`}
                />
                <InfoCell label="Disk Free" value={`${hw.disk_free_gb} GB`} />
              </div>

              {hw.limitation_note && (
                <div className="p-3 rounded-xl bg-amber-400/10 border border-amber-400/25 text-xs text-amber-200">
                  {hw.limitation_note}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {(hw.profiles || []).map((p: any) => (
                  <div
                    key={p.id}
                    className={`p-3.5 rounded-2xl border text-xs ${
                      p.recommended
                        ? 'bg-[rgba(142,165,255,0.10)] border-[rgba(142,165,255,0.4)]'
                        : 'bg-[var(--glass-surface)] border-[var(--glass-border)]'
                    }`}
                  >
                    <div className="flex items-center justify-between font-medium text-[var(--text-primary)]">
                      <span>{p.name}</span>
                      {p.recommended && (
                        <span className="text-[10px] text-[var(--accent-cyan)]">Recommended</span>
                      )}
                    </div>
                    <div className="font-mono text-[var(--accent-blue)] mt-1">{p.model}</div>
                    <p className="text-[var(--text-muted)] mt-1.5 leading-relaxed">
                      {p.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeSection === 'storage' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">
                  Storage, Backups &amp; Index
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Manage local SQLite, ChromaDB, and document archives.
                </p>
              </div>

              <div className="space-y-2 text-xs text-[var(--text-secondary)]">
                <div>
                  Data Directory:{' '}
                  <code className="text-[var(--text-primary)]">{info.storage?.data_dir}</code>
                </div>
                <div>
                  Total Storage Used:{' '}
                  <span className="text-[var(--text-primary)] font-medium">
                    {formatBytes(info.storage?.total_storage_bytes)}
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap gap-3">
                <GlassButton onClick={handleBackup}>
                  <Archive className="w-3.5 h-3.5 text-[var(--accent-blue)]" />
                  <span>Create Local Backup (.zip)</span>
                </GlassButton>
                <GlassButton onClick={handleRebuild}>
                  <RefreshCw className="w-3.5 h-3.5 text-[var(--accent-cyan)]" />
                  <span>Rebuild Search Index</span>
                </GlassButton>
              </div>
            </div>
          )}

          {activeSection === 'privacy' && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-medium text-[var(--text-primary)]">
                  Privacy &amp; Offline Verification
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Active socket-level verification ensures zero external AI or telemetry traffic.
                </p>
              </div>

              <ToggleRow
                label="Offline Verification Mode"
                description="Block and log any unexpected outbound non-localhost network connections."
                checked={Boolean(form.offline_verification_mode)}
                onChange={(v) => setForm({ ...form, offline_verification_mode: v })}
              />

              <div className="p-4 rounded-2xl bg-[var(--glass-surface)] border border-[var(--glass-border)] text-xs space-y-2 text-[var(--text-secondary)]">
                <GlassStatusIndicator
                  status={info.network_monitor?.offline_verification_enabled ? 'ok' : 'warn'}
                  label={`Offline Monitor: ${
                    info.network_monitor?.offline_verification_enabled ? 'ACTIVE' : 'PAUSED'
                  } · ${info.network_monitor?.blocked_attempts_count ?? 0} outbound attempts blocked`}
                />
                <p className="leading-relaxed">
                  All uploaded documents, extracted text, embeddings, and chat history stay on
                  your computer. No external AI APIs, cloud accounts, or remote CDNs are used.
                </p>
              </div>
            </div>
          )}
        </GlassPanel>
      </div>
    </div>
  );
}

function ToggleRow({
  label,
  description,
  checked,
  onChange,
}: {
  label: string;
  description: string;
  checked: boolean;
  onChange: (val: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-2">
      <div>
        <div className="text-xs font-medium text-[var(--text-primary)]">{label}</div>
        <div className="text-[11px] text-[var(--text-muted)] mt-0.5">{description}</div>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`w-10 h-6 rounded-full p-0.5 transition-colors cursor-pointer shrink-0 ${
          checked
            ? 'bg-[var(--accent-blue)]'
            : 'bg-[var(--glass-elevated)] border border-[var(--glass-border)]'
        }`}
      >
        <span
          className={`block w-5 h-5 rounded-full bg-white shadow transition-transform ${
            checked ? 'translate-x-4' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );
}

function InfoCell({ label, value }: { label: string; value: string }) {
  return (
    <div className="p-3 rounded-xl bg-[var(--glass-surface)] border border-[var(--glass-border)]">
      <div className="text-[10px] text-[var(--text-muted)]">{label}</div>
      <div className="text-xs text-[var(--text-primary)] mt-1 truncate" title={value}>
        {value}
      </div>
    </div>
  );
}
