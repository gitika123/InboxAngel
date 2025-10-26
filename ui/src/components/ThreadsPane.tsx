import { useQuery } from '@tanstack/react-query';
import { listThreads } from '@/lib/api';
import { ScrollArea } from './ui/scroll-area';
import { ThreadItem } from './ThreadItem';
import { ErrorState } from './ErrorState';
import { EmptyState } from './EmptyState';
import { Skeleton } from './ui/skeleton';

export function ThreadsPane({
  unreadOnly,
  selectedThreadId,
  onSelectThread,
}: {
  unreadOnly: boolean;
  selectedThreadId: string | null;
  onSelectThread: (threadId: string) => void;
}) {
  const {
    data: threads,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['threads', unreadOnly],
    queryFn: () => listThreads({ unread_only: unreadOnly }),
  });

  if (isLoading) {
    return (
      <div className="p-4 space-y-3">
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} className="h-20 w-full" />
        ))}
      </div>
    );
  }

  if (error) {
    return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  }

  if (!threads || threads.length === 0) {
    return <EmptyState message="No threads found" />;
  }

  return (
    <ScrollArea className="h-full">
      {threads.map((thread) => (
        <ThreadItem
          key={thread.id}
          thread={thread}
          selected={selectedThreadId === thread.id}
          onClick={() => onSelectThread(thread.id)}
        />
      ))}
    </ScrollArea>
  );
}
