import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  ArrowUp,
  Check,
  Copy,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Square,
  Trash2,
} from 'lucide-react';
import { api, type ChatMessage, type CollectionItem } from '../services/api';
import { KnowledgeCore3D } from '../components/glass/KnowledgeCore3D';
import { EvidenceCard } from '../components/glass/EvidenceCard';
import {
  GlassDropdown,
  GlassFloatingToolbar,
  GlassStatusIndicator,
  GlassTooltip,
} from '../components/glass/GlassPrimitives';

const SUGGESTED_QUESTIONS = [
  'Explore my notes.',
  'Summarize a document.',
  'Find an important concept.',
  'Create revision questions.',
  'Compare two topics.',
];

const ANSWER_STYLES = [
  { value: 'short', label: 'Short answer' },
  { value: 'detailed', label: 'Detailed answer' },
  { value: 'bullets', label: 'Bullet points' },
  { value: 'exam', label: 'Exam-style' },
  { value: 'simple', label: 'Simple English' },
  { value: 'step_by_step', label: 'Step-by-step' },
];

interface ChatPageProps {
  conversationId: string | null;
  onConversationCreated: (id: string) => void;
  collections: CollectionItem[];
  availableModels: string[];
  selectedModel: string;
  onSelectModel: (m: string) => void;
  strictMode: boolean;
  onOpenDocument: (docId: string) => void;
}

export function ChatPage({
  conversationId,
  onConversationCreated,
  collections,
  availableModels,
  selectedModel,
  onSelectModel,
  strictMode,
  onOpenDocument,
}: ChatPageProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [selectedCollection, setSelectedCollection] = useState<string>('all');
  const [answerStyle, setAnswerStyle] = useState<string>('detailed');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!conversationId) {
      setMessages([]);
      return;
    }
    api
      .getConversation(conversationId)
      .then((res) => setMessages(res.messages || []))
      .catch(() => setMessages([]));
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const sendQuestion = async (questionText: string) => {
    const q = questionText.trim();
    if (!q || loading) return;
    setError('');
    setInput('');
    setLoading(true);

    const tempUserMsg: ChatMessage = {
      id: `temp_${Date.now()}`,
      conversation_id: conversationId || '',
      role: 'user',
      content: q,
      sources: [],
      answer_style: answerStyle,
      strict_mode: strictMode,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    abortRef.current = new AbortController();
    try {
      const res = await api.askQuestion({
        conversation_id: conversationId,
        question: q,
        collection_ids: selectedCollection === 'all' ? null : [selectedCollection],
        model: selectedModel || null,
        answer_style: answerStyle,
        strict_mode: strictMode,
      });
      if (!conversationId && res.conversation_id) {
        onConversationCreated(res.conversation_id);
      }
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserMsg.id),
        res.user_message,
        res.assistant_message,
      ]);
    } catch (err: any) {
      setError(err.message || 'Failed to generate local answer.');
    } finally {
      setLoading(false);
      abortRef.current = null;
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1600);
  };

  const handleRegenerate = () => {
    const lastUser = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUser) sendQuestion(lastUser.content);
  };

  const handleClear = async () => {
    if (!conversationId) return;
    await api.clearConversation(conversationId);
    setMessages([]);
  };

  const selectedCollectionName =
    selectedCollection === 'all'
      ? 'All Collections'
      : collections.find((c) => c.id === selectedCollection)?.name || 'Collection';

  return (
    <div className="flex flex-col h-full relative">
      {/* Floating Toolbar */}
      <div className="px-4 sm:px-8 pt-4 pb-2 z-10">
        <GlassFloatingToolbar>
          <div className="flex items-center flex-wrap gap-2.5">
            <GlassStatusIndicator
              status={strictMode ? 'ok' : 'warn'}
              label={strictMode ? 'Strict Knowledge Mode' : 'Flexible Mode'}
            />

            <GlassDropdown
              label="Knowledge collection"
              value={selectedCollection}
              onChange={setSelectedCollection}
              options={[
                { value: 'all', label: 'All Collections' },
                ...collections.map((c) => ({
                  value: c.id,
                  label: `${c.name} (${c.document_count})`,
                })),
              ]}
            />

            <GlassDropdown
              label="Answer style"
              value={answerStyle}
              onChange={setAnswerStyle}
              options={ANSWER_STYLES}
            />
          </div>

          <div className="flex items-center gap-2">
            <GlassDropdown
              label="Local model"
              value={selectedModel}
              onChange={onSelectModel}
              options={
                availableModels.length === 0
                  ? [{ value: '', label: 'No local Ollama model' }]
                  : availableModels.map((m) => ({ value: m, label: m }))
              }
            />
            {conversationId && messages.length > 0 && (
              <GlassTooltip label="Clear conversation">
                <button
                  type="button"
                  onClick={handleClear}
                  aria-label="Clear conversation"
                  className="p-2 rounded-xl text-[var(--text-muted)] hover:text-red-400 hover:bg-red-500/10 transition cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </GlassTooltip>
            )}
          </div>
        </GlassFloatingToolbar>
      </div>

      {/* Main Scrollable Stage */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-8 py-4">
        {messages.length === 0 ? (
          <div className="max-w-3xl mx-auto pt-4 sm:pt-10 pb-6 flex flex-col items-center text-center">
            <KnowledgeCore3D />

            <motion.h1
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="mt-4 text-3xl sm:text-5xl font-medium tracking-tight leading-[1.08] text-[var(--text-primary)]"
            >
              YOUR KNOWLEDGE.
              <br />
              <span className="bg-gradient-to-r from-[var(--accent-silver)] via-[var(--accent-blue)] to-[var(--accent-lavender)] bg-clip-text text-transparent">
                WITHOUT LIMITS.
              </span>
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.08 }}
              className="mt-4 max-w-lg text-sm sm:text-base text-[var(--text-secondary)] leading-relaxed"
            >
              Your personal knowledge system, ready to think with the information you provide.
            </motion.p>

            {/* Minimal horizontal suggestion tiles */}
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.14 }}
              className="mt-8 flex flex-wrap items-center justify-center gap-2.5 max-w-2xl"
            >
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendQuestion(q)}
                  className="liquid-glass px-4 py-2 rounded-full text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[rgba(142,165,255,0.4)] hover:shadow-[0_0_20px_-8px_rgba(142,165,255,0.4)] transition-all duration-200 cursor-pointer"
                >
                  {q}
                </button>
              ))}
            </motion.div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-8 py-4">
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25 }}
                className={msg.role === 'user' ? 'flex justify-end' : 'space-y-4'}
              >
                {msg.role === 'user' ? (
                  <div className="max-w-[82%] liquid-glass-elevated rounded-2xl rounded-tr-sm px-4 py-3 text-sm text-[var(--text-primary)] leading-relaxed">
                    {msg.content}
                  </div>
                ) : (
                  /* Editorial AI Answer Layout */
                  <div className="space-y-4">
                    <div className="flex items-center gap-2 text-[11px] font-medium tracking-[0.12em] text-[var(--accent-blue)]">
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>ANSWER</span>
                    </div>

                    <div className="text-[15px] text-[var(--text-primary)] leading-[1.75] whitespace-pre-wrap">
                      {msg.content}
                    </div>

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="pt-2 space-y-2">
                        <div className="text-xs font-medium text-[var(--text-muted)]">
                          Supporting Evidence ({msg.sources.length})
                        </div>
                        <div className="space-y-2">
                          {msg.sources.map((src, idx) => (
                            <EvidenceCard
                              key={`${src.evidence_id}_${idx}`}
                              source={src}
                              onOpenDocument={onOpenDocument}
                            />
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Minimalist Message Actions */}
                    <div className="flex items-center gap-1 pt-1">
                      <GlassTooltip label={copiedId === msg.id ? 'Copied' : 'Copy answer'}>
                        <button
                          type="button"
                          onClick={() => handleCopy(msg.id, msg.content)}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)] transition cursor-pointer"
                        >
                          {copiedId === msg.id ? (
                            <Check className="w-3.5 h-3.5 text-emerald-400" />
                          ) : (
                            <Copy className="w-3.5 h-3.5" />
                          )}
                          <span>{copiedId === msg.id ? 'Copied' : 'Copy'}</span>
                        </button>
                      </GlassTooltip>

                      <GlassTooltip label="Regenerate answer">
                        <button
                          type="button"
                          onClick={handleRegenerate}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)] transition cursor-pointer"
                        >
                          <RefreshCw className="w-3.5 h-3.5" />
                          <span>Regenerate</span>
                        </button>
                      </GlassTooltip>
                    </div>
                  </div>
                )}
              </motion.div>
            ))}

            {loading && (
              <div className="flex items-center gap-3 text-xs text-[var(--text-secondary)] py-2">
                <span className="w-2 h-2 rounded-full bg-[var(--accent-blue)] animate-pulse" />
                <span>Retrieving local evidence &amp; validating citations...</span>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Error Banner */}
      {error && (
        <div className="max-w-3xl mx-auto w-full px-4 sm:px-8 pb-2">
          <div className="px-4 py-2.5 rounded-2xl bg-red-500/10 border border-red-400/25 text-xs text-red-300">
            {error}
          </div>
        </div>
      )}

      {/* Floating Glass Input Area */}
      <div className="px-4 sm:px-8 pb-5 pt-2 z-10">
        <div className="max-w-3xl mx-auto">
          <div className="liquid-glass-input rounded-3xl p-2 pl-4 flex items-end gap-2">
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  sendQuestion(input);
                }
              }}
              placeholder="Ask anything from your knowledge library..."
              className="flex-1 resize-none bg-transparent py-2.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] outline-none max-h-36"
            />
            {loading ? (
              <button
                type="button"
                onClick={handleStop}
                aria-label="Stop generation"
                className="p-2.5 rounded-2xl bg-red-500/20 border border-red-400/35 text-red-300 hover:bg-red-500/30 transition cursor-pointer shrink-0"
              >
                <Square className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => sendQuestion(input)}
                disabled={!input.trim()}
                aria-label="Send question"
                className="p-2.5 rounded-2xl bg-gradient-to-b from-[#9EB2FF] to-[#7A91F8] text-[#08090D] shadow-[0_4px_20px_-4px_rgba(142,165,255,0.6)] hover:brightness-110 disabled:opacity-30 disabled:shadow-none transition cursor-pointer shrink-0"
              >
                <ArrowUp className="w-4 h-4" />
              </button>
            )}
          </div>
          <div className="flex items-center justify-between px-3 pt-2 text-[11px] text-[var(--text-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="w-3 h-3 text-[var(--accent-cyan)]" />
              {selectedCollectionName} · {strictMode ? 'Strict Grounded' : 'Flexible'}
            </span>
            <span className="hidden sm:inline">Enter to send · Shift + Enter for newline</span>
          </div>
        </div>
      </div>
    </div>
  );
}
