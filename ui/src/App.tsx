import { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Header } from './components/Header';
import { ThreadsPane } from './components/ThreadsPane';
import { AllMessagesPane } from './components/AllMessagesPane';
import { MessagesPane } from './components/MessagesPane';
import { AssistantPane } from './components/AssistantPane';
import { Sheet, SheetContent, SheetHeader, SheetTitle } from './components/ui/sheet';
import { Toaster } from './components/ui/toaster';
import { TooltipProvider } from './components/ui/tooltip';
import { useSelection } from './state/selection';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30000, // 30 seconds
      retry: 1,
    },
  },
});

function AppContent() {
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [threadsOpen, setThreadsOpen] = useState(false);
  const {
    selectedThreadId,
    setSelectedThreadId,
    selectedMessageId,
    setSelectedMessageId,
    viewMode,
    setViewMode,
  } = useSelection();

  const handleCitationClick = (messageId: string, threadId: string) => {
    // Load the thread if not already selected
    if (selectedThreadId !== threadId) {
      setSelectedThreadId(threadId);
    }
    // Select the message
    setSelectedMessageId(messageId);
    // Close mobile sheet if open
    setThreadsOpen(false);
    // Switch to threads view
    setViewMode('threads');
  };

  const handleSearchResultClick = (messageId: string, threadId: string) => {
    handleCitationClick(messageId, threadId);
  };

  const handleMessageSelect = (messageId: string, threadId?: string) => {
    setSelectedMessageId(messageId);
    if (threadId) {
      setSelectedThreadId(threadId);
    }
  };

  return (
    <TooltipProvider>
      <div className="h-screen flex flex-col bg-background text-foreground">
        <Header
          unreadOnly={unreadOnly}
          onUnreadOnlyChange={setUnreadOnly}
          onMenuClick={() => setThreadsOpen(true)}
          viewMode={viewMode}
          onViewModeChange={setViewMode}
        />

        <div className="flex-1 flex overflow-hidden">
          {/* Desktop: Left Sidebar - Threads or All Messages */}
          <aside className="hidden md:flex w-80 border-r flex-col bg-card">
            {viewMode === 'threads' ? (
              <ThreadsPane
                unreadOnly={unreadOnly}
                selectedThreadId={selectedThreadId}
                onSelectThread={(id) => {
                  setSelectedThreadId(id);
                  setSelectedMessageId(null);
                }}
              />
            ) : (
              <AllMessagesPane
                unreadOnly={unreadOnly}
                selectedMessageId={selectedMessageId}
                onSelectMessage={handleMessageSelect}
              />
            )}
          </aside>

          {/* Mobile: Drawer */}
          <Sheet open={threadsOpen} onOpenChange={setThreadsOpen}>
            <SheetContent side="left" className="p-0 w-80">
              <SheetHeader className="p-4 border-b">
                <SheetTitle>{viewMode === 'threads' ? 'Threads' : 'All Messages'}</SheetTitle>
              </SheetHeader>
              {viewMode === 'threads' ? (
                <ThreadsPane
                  unreadOnly={unreadOnly}
                  selectedThreadId={selectedThreadId}
                  onSelectThread={(id) => {
                    setSelectedThreadId(id);
                    setSelectedMessageId(null);
                    setThreadsOpen(false);
                  }}
                />
              ) : (
                <AllMessagesPane
                  unreadOnly={unreadOnly}
                  selectedMessageId={selectedMessageId}
                  onSelectMessage={(msgId, threadId) => {
                    handleMessageSelect(msgId, threadId);
                    setThreadsOpen(false);
                  }}
                />
              )}
            </SheetContent>
          </Sheet>

          {/* Center: Messages */}
          <main className="flex-1 flex flex-col overflow-hidden">
            {viewMode === 'threads' ? (
              <MessagesPane
                threadId={selectedThreadId}
                selectedMessageId={selectedMessageId}
                onSelectMessage={setSelectedMessageId}
              />
            ) : (
              <MessagesPane
                threadId={selectedThreadId}
                selectedMessageId={selectedMessageId}
                onSelectMessage={setSelectedMessageId}
              />
            )}
          </main>

          {/* Right: Assistant */}
          <aside className="hidden lg:flex w-96 border-l flex-col bg-card">
            <AssistantPane
              onCitationClick={handleCitationClick}
              onSearchResultClick={handleSearchResultClick}
            />
          </aside>

          {/* Mobile: Assistant at bottom or as overlay */}
          <div className="lg:hidden fixed bottom-0 left-0 right-0 h-1/2 border-t bg-card md:hidden">
            <AssistantPane
              onCitationClick={handleCitationClick}
              onSearchResultClick={handleSearchResultClick}
            />
          </div>
        </div>

        <Toaster />
      </div>
    </TooltipProvider>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AppContent />
    </QueryClientProvider>
  );
}
