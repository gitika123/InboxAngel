import { useState } from 'react';

export type ViewMode = 'threads' | 'messages';

export function useSelection() {
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null);
  const [selectedMessageId, setSelectedMessageId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>('threads');

  return {
    selectedThreadId,
    setSelectedThreadId,
    selectedMessageId,
    setSelectedMessageId,
    viewMode,
    setViewMode,
  };
}
