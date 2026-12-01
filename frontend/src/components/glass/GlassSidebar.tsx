import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  FolderOpen,
  LayoutDashboard,
  MessageSquare,
  Moon,
  Plus,
  Search,
  Settings,
  Sun,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import type { Conversation } from '../../services/api';
import { GlassButton, GlassStatusIndicator } from './GlassPrimitives';

export type NavTab = 'chat' | 'dashboard' | 'upload' | 'library' | 'search' | 'settings';

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ReactNode }[] = [
  { id: 'chat', label: 'AI Chat', icon: <MessageSquare className="w-4 h-4" /> },
  { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
  { id: 'upload', label: 'Document Upload', icon: <Upload className="w-4 h-4" /> },
  { id: 'library', label: 'Knowledge Library', icon: <FolderOpen className="w-4 h-4" /> },
  { id: 'search', label: 'Search Documents', icon: <Search className="w-4 h-4" /> },
  { id: 'settings', label: 'Settings', icon: <Settings className="w-4 h-4" /> },
];

interface GlassSidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onNewChat: () => void;
  conversations: Conversation[];
  activeConvId: string | null;
  onSelectConv: (id: string) => void;
  onDeleteConv: (e: React.MouseEvent, id: string) => void;
  darkMode: boolean;
  onToggleTheme: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function GlassSidebar(props: GlassSidebarProps) {
  const sidebarBody = (
    <div className="flex flex-col h-full w-68 liquid-glass-sidebar select-none">
      {/* Brand Area */}
      <div className="px-5 pt-5 pb-4 flex items-start justify-between border-b border-[var(--glass-border)]">
        <div>
          <div className="text-sm font-semibold tracking-[0.06em] text-[var(--text-primary)]">
            LOCAL BRAIN AI
          </div>
          <div className="text-[10px] tracking-[0.14em] text-[var(--text-muted)] mt-0.5">
            PRIVATE KNOWLEDGE SYSTEM
          </div>
          <div className="mt-2.5">
            <GlassStatusIndicator status="ok" label="Offline & Private" />
          </div>
        </div>
        {props.mobileOpen && (
          <button
            type="button"
            onClick={props.onCloseMobile}
            aria-label="Close navigation"
            className="lg:hidden p-1.5 rounded-xl text-[var(--text-secondary)] hover:bg-[var(--glass-surface)] cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* New Chat Button */}
      <div className="px-3.5 pt-3.5 pb-2">
        <GlassButton
          variant="primary"
          onClick={() => {
            props.onNewChat();
            props.onCloseMobile();
          }}
          className="w-full py-2.5"
        >
          <Plus className="w-4 h-4" />
          <span>New Chat</span>
        </GlassButton>
      </div>

      {/* Primary Navigation */}
      <nav aria-label="Primary navigation" className="px-3 py-1.5 space-y-1">
        {NAV_ITEMS.map((item) => {
          const isActive = props.activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                props.onSelectTab(item.id);
                props.onCloseMobile();
              }}
              className={`relative w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-colors cursor-pointer ${
                isActive
                  ? 'text-[var(--text-primary)]'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--glass-surface)]'
              }`}
            >
              {isActive && (
                <motion.div
                  layoutId="sidebarActivePill"
                  transition={{ type: 'spring', stiffness: 380, damping: 32 }}
                  className="absolute inset-0 rounded-xl bg-[var(--glass-elevated)] border border-[var(--glass-highlight)] shadow-[0_0_20px_-8px_rgba(142,165,255,0.45)]"
                />
              )}
              <span
                className={`relative z-10 ${
                  isActive ? 'text-[var(--accent-blue)]' : 'text-[var(--text-muted)]'
                }`}
              >
                {item.icon}
              </span>
              <span className="relative z-10">{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Recent Conversations */}
      <div className="mt-3 flex-1 overflow-y-auto px-3.5 pt-3 pb-2 border-t border-[var(--glass-border)]">
        <div className="text-[11px] font-medium text-[var(--text-muted)] px-1.5 mb-2">
          Recent Conversations
        </div>
        {props.conversations.length === 0 ? (
          <div className="px-2 py-4 text-xs text-[var(--text-muted)] leading-relaxed">
            No conversations yet. Start a new chat to explore your library.
          </div>
        ) : (
          <div className="space-y-0.5">
            {props.conversations.map((c) => {
              const selected = props.activeConvId === c.id && props.activeTab === 'chat';
              return (
                <div
                  key={c.id}
                  onClick={() => {
                    props.onSelectConv(c.id);
                    props.onCloseMobile();
                  }}
                  className={`group flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-xs cursor-pointer transition-colors ${
                    selected
                      ? 'bg-[var(--glass-elevated)] text-[var(--text-primary)] border border-[var(--glass-border)]'
                      : 'text-[var(--text-secondary)] hover:bg-[var(--glass-surface)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  <span className="truncate">{c.title}</span>
                  <button
                    type="button"
                    onClick={(e) => props.onDeleteConv(e, c.id)}
                    aria-label={`Delete ${c.title}`}
                    className="opacity-0 group-hover:opacity-100 p-1 rounded-lg hover:text-red-400 hover:bg-red-500/10 transition cursor-pointer shrink-0"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Bottom Area */}
      <div className="px-4 py-3 border-t border-[var(--glass-border)] flex items-center justify-between text-[11px] text-[var(--text-muted)]">
        <span>v1.0 · Local Engine</span>
        <button
          type="button"
          onClick={props.onToggleTheme}
          aria-label="Toggle dark or light theme"
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-xl liquid-glass text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition cursor-pointer"
        >
          {props.darkMode ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
          <span>{props.darkMode ? 'Dark' : 'Light'}</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:block h-full shrink-0 relative z-20">{sidebarBody}</aside>

      {/* Mobile / Tablet animated drawer */}
      <AnimatePresence>
        {props.mobileOpen && (
          <div className="lg:hidden fixed inset-0 z-50 flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              onClick={props.onCloseMobile}
              className="fixed inset-0 bg-black/65 backdrop-blur-sm"
            />
            <motion.aside
              initial={{ x: '-100%' }}
              animate={{ x: 0 }}
              exit={{ x: '-100%' }}
              transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
              className="relative z-10 h-full"
            >
              {sidebarBody}
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}
