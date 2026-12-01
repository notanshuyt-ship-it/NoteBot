import { useEffect, useState } from 'react';
import { Menu } from 'lucide-react';
import { api, type CollectionItem, type Conversation } from './services/api';
import { AmbientBackground } from './components/glass/AmbientBackground';
import { GlassSidebar, type NavTab } from './components/glass/GlassSidebar';
import { PageTransition } from './components/glass/GlassPrimitives';
import { DashboardPage } from './pages/DashboardPage';
import { ChatPage } from './pages/ChatPage';
import { UploadPage } from './pages/UploadPage';
import { LibraryPage } from './pages/LibraryPage';
import { SearchPage } from './pages/SearchPage';
import { SettingsPage } from './pages/SettingsPage';

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('chat');
  const [darkMode, setDarkMode] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collections, setCollections] = useState<CollectionItem[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [availableModels, setAvailableModels] = useState<string[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [strictMode, setStrictMode] = useState<boolean>(true);
  const [previewDocId, setPreviewDocId] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('light', !darkMode);
  }, [darkMode]);

  const loadMeta = () => {
    api.listCollections().then((r) => setCollections(r.collections)).catch(() => {});
    api.listConversations().then((r) => setConversations(r.conversations)).catch(() => {});
    api
      .getSettings()
      .then((r) => {
        const models = (r.ollama?.models || []).map((m: any) => m.name);
        setAvailableModels(models);
        setSelectedModel((prev) => prev || r.settings?.default_ollama_model || models[0] || '');
        setStrictMode(Boolean(r.settings?.strict_knowledge_mode ?? true));
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadMeta();
  }, []);

  const handleNewChat = () => {
    setActiveConvId(null);
    setActiveTab('chat');
  };

  const handleDeleteConv = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    await api.deleteConversation(id);
    if (activeConvId === id) setActiveConvId(null);
    loadMeta();
  };

  const openDocumentPreview = (docId: string) => {
    setPreviewDocId(docId);
    setActiveTab('library');
  };

  return (
    <div className="relative flex h-screen w-screen overflow-hidden bg-[var(--bg-main)] text-[var(--text-primary)]">
      <AmbientBackground />

      <GlassSidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onNewChat={handleNewChat}
        conversations={conversations}
        activeConvId={activeConvId}
        onSelectConv={(id) => {
          setActiveConvId(id);
          setActiveTab('chat');
        }}
        onDeleteConv={handleDeleteConv}
        darkMode={darkMode}
        onToggleTheme={() => setDarkMode(!darkMode)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      {/* Main Content Area */}
      <div className="relative z-10 flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {/* Mobile Header */}
        <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-[var(--glass-border)] liquid-glass-sidebar">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
            className="p-2 rounded-xl liquid-glass text-[var(--text-primary)] cursor-pointer"
          >
            <Menu className="w-4 h-4" />
          </button>
          <span className="text-xs font-semibold tracking-[0.08em]">LOCAL BRAIN AI</span>
          <div className="w-8" />
        </header>

        <main className="flex-1 overflow-y-auto h-full">
          <PageTransition pageKey={activeTab}>
            {activeTab === 'dashboard' && (
              <DashboardPage
                onNavigate={(t) => setActiveTab(t as NavTab)}
                onSelectConversation={(id) => setActiveConvId(id)}
              />
            )}
            {activeTab === 'chat' && (
              <ChatPage
                conversationId={activeConvId}
                onConversationCreated={(id) => {
                  setActiveConvId(id);
                  loadMeta();
                }}
                collections={collections}
                availableModels={availableModels}
                selectedModel={selectedModel}
                onSelectModel={setSelectedModel}
                strictMode={strictMode}
                onOpenDocument={openDocumentPreview}
              />
            )}
            {activeTab === 'upload' && (
              <UploadPage collections={collections} onUploaded={loadMeta} />
            )}
            {activeTab === 'library' && (
              <LibraryPage
                collections={collections}
                onCollectionsChanged={loadMeta}
                initialDocId={previewDocId}
              />
            )}
            {activeTab === 'search' && (
              <SearchPage collections={collections} onOpenDocument={openDocumentPreview} />
            )}
            {activeTab === 'settings' && <SettingsPage onSettingsUpdated={loadMeta} />}
          </PageTransition>
        </main>
      </div>
    </div>
  );
}

export default App;
