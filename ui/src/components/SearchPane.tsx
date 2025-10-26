import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { searchMessages } from '@/lib/api';
import { Input } from './ui/input';
import { Button } from './ui/button';
import { Search } from 'lucide-react';
import { ScrollArea } from './ui/scroll-area';
import { Card, CardContent } from './ui/card';
import { formatRelativeTime } from '@/lib/time';
import { Skeleton } from './ui/skeleton';
import { EmptyState } from './EmptyState';
import { ErrorState } from './ErrorState';

export function SearchPane({
  onResultClick,
}: {
  onResultClick: (messageId: string, threadId: string) => void;
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeQuery, setActiveQuery] = useState('');

  const {
    data: results,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['search', activeQuery],
    queryFn: () => searchMessages(activeQuery),
    enabled: activeQuery.length > 0,
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      setActiveQuery(searchQuery.trim());
    }
  };

  return (
    <div className="flex flex-col h-full">
      <form onSubmit={handleSearch} className="p-4 border-b">
        <div className="flex gap-2">
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search emails..."
            className="flex-1"
          />
          <Button type="submit" disabled={!searchQuery.trim()}>
            <Search className="h-4 w-4" />
          </Button>
        </div>
      </form>

      <ScrollArea className="flex-1">
        {!activeQuery && (
          <EmptyState message="Enter a search query to find emails" />
        )}

        {isLoading && (
          <div className="p-4 space-y-3">
            {[...Array(3)].map((_, i) => (
              <Skeleton key={i} className="h-24 w-full" />
            ))}
          </div>
        )}

        {error && (
          <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
        )}

        {activeQuery && !isLoading && results && results.length === 0 && (
          <EmptyState message={`No results found for "${activeQuery}"`} />
        )}

        {results && results.length > 0 && (
          <div className="p-4 space-y-3">
            {results.map((message) => (
              <Card
                key={message.id}
                className="cursor-pointer hover:bg-accent/50 transition-colors"
                onClick={() => onResultClick(message.id, message.thread_id)}
              >
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <h4 className="text-sm font-semibold">
                      {message.subject || '(No subject)'}
                    </h4>
                    {message.sent_at && (
                      <span className="text-xs text-muted-foreground whitespace-nowrap">
                        {formatRelativeTime(message.sent_at)}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mb-2">
                    From: {message.sender_name || message.sender_email || 'Unknown'}
                  </p>
                  {message.plain_text && (
                    <p className="text-xs text-muted-foreground line-clamp-2">
                      {message.plain_text}
                    </p>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
