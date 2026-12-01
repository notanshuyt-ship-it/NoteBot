export interface CollectionItem {
  id: string;
  name: string;
  description: string;
  created_at: string;
  document_count: number;
}

export interface DocumentItem {
  id: string;
  filename: string;
  original_name: string;
  file_type: string;
  file_size: number;
  sha256: string;
  collection_id: string;
  collection_name?: string;
  status: string;
  error_message: string;
  page_count: number;
  char_count: number;
  chunk_count?: number;
  ocr_confidence: number | null;
  needs_review: number | boolean;
  extraction_method: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentPage {
  id: string;
  document_id: string;
  page_number: number;
  section_heading: string;
  raw_text: string;
  corrected_text: string | null;
  ocr_confidence: number | null;
  extraction_method: string;
  needs_review: number | boolean;
}

export interface SourceCitation {
  evidence_id: string;
  document_id: string;
  document_name: string;
  page_number: number;
  section_heading: string;
  supporting_passage: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  sources: SourceCitation[];
  answer_style: string;
  strict_mode: boolean;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  collection_id: string | null;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

const API_BASE = '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getHealth: () => request<any>('/health'),
  getDashboard: () => request<any>('/dashboard'),

  // Collections
  listCollections: () => request<{ collections: CollectionItem[] }>('/collections'),
  createCollection: (name: string, description = '') =>
    request<{ collection: CollectionItem }>('/collections', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description }),
    }),
  renameCollection: (id: string, name: string) =>
    request<{ collection: CollectionItem }>(`/collections/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }),
  deleteCollection: (id: string) =>
    request<{ deleted: boolean }>(`/collections/${id}`, { method: 'DELETE' }),

  // Documents
  listDocuments: (params?: { collection_id?: string; file_type?: string; status?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.collection_id) qs.set('collection_id', params.collection_id);
    if (params?.file_type) qs.set('file_type', params.file_type);
    if (params?.status) qs.set('status', params.status);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<{ documents: DocumentItem[] }>(`/documents${suffix}`);
  },
  uploadDocuments: (files: File[], collectionId: string, isHandwritten: boolean) => {
    const fd = new FormData();
    files.forEach((f) => fd.append('files', f));
    fd.append('collection_id', collectionId);
    fd.append('is_handwritten', String(isHandwritten));
    return request<{ uploaded: any[]; errors: any[] }>('/documents/upload', {
      method: 'POST',
      body: fd,
    });
  },
  getDocumentDetail: (docId: string) =>
    request<{ document: DocumentItem; pages: DocumentPage[]; chunks: any[] }>(`/documents/${docId}`),
  updatePageText: (docId: string, pageNumber: number, correctedText: string, reindex = true) =>
    request<{ document: DocumentItem; pages: DocumentPage[] }>(`/documents/${docId}/pages/${pageNumber}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ corrected_text: correctedText, reindex }),
    }),
  reprocessDocument: (docId: string, isHandwritten = false) =>
    request<{ document: DocumentItem }>(`/documents/${docId}/reprocess?is_handwritten=${isHandwritten}`, {
      method: 'POST',
    }),
  moveDocument: (docId: string, collectionId: string) =>
    request<{ document: DocumentItem }>(`/documents/${docId}/move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ collection_id: collectionId }),
    }),
  deleteDocument: (docId: string) =>
    request<{ deleted: boolean }>(`/documents/${docId}`, { method: 'DELETE' }),

  // Chat
  listConversations: () => request<{ conversations: Conversation[] }>('/chat/conversations'),
  createConversation: (title = 'New Chat', collectionId: string | null = null) =>
    request<{ conversation: Conversation }>('/chat/conversations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, collection_id: collectionId }),
    }),
  getConversation: (id: string) =>
    request<{ conversation: Conversation; messages: ChatMessage[] }>(`/chat/conversations/${id}`),
  renameConversation: (id: string, title: string) =>
    request<{ conversation: Conversation }>(`/chat/conversations/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    }),
  deleteConversation: (id: string) =>
    request<{ deleted: boolean }>(`/chat/conversations/${id}`, { method: 'DELETE' }),
  clearConversation: (id: string) =>
    request<{ cleared: boolean }>(`/chat/conversations/${id}/clear`, { method: 'POST' }),
  askQuestion: (payload: {
    conversation_id?: string | null;
    question: string;
    collection_ids?: string[] | null;
    model?: string | null;
    answer_style: string;
    strict_mode: boolean;
  }) =>
    request<any>('/chat/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  // Search
  searchKnowledge: (query: string, collectionIds?: string[] | null, mode = 'hybrid') =>
    request<{ query: string; mode: string; results: any[] }>('/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, collection_ids: collectionIds, mode }),
    }),

  // Settings
  getSettings: () => request<any>('/settings'),
  updateSettings: (payload: Record<string, any>) =>
    request<any>('/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  createBackup: () => request<{ backup_filename: string; size_bytes: number }>('/settings/backup', { method: 'POST' }),
  restoreBackup: (backup_filename: string) =>
    request<{ restored: boolean }>('/settings/restore', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ backup_filename }),
    }),
  rebuildIndex: () => request<{ reindexed: number; failed: number }>('/settings/rebuild-index', { method: 'POST' }),
};

export function formatBytes(bytes: number): string {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}
