import { useQuery } from '@tanstack/react-query';
import { getUserEmail } from '@/lib/api';
import { ScrollArea } from './ui/scroll-area';
import { MessageCard } from './MessageCard';
import { ErrorState } from './ErrorState';
import { EmptyState } from './EmptyState';
import { Skeleton } from './ui/skeleton';

export function AllMessagesPane({
  unreadOnly,
  selectedMessageId,
  onSelectMessage,
}: {
  unreadOnly: boolean;
  selectedMessageId: string | null;
  onSelectMessage: (messageId: string, threadId: string) => void;
}) {
  const userEmail = getUserEmail();

  const {
    data: messages,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['all-messages', unreadOnly, userEmail],
    queryFn: async () => {
      // Fetch all messages by searching with empty query
      const response = await fetch(
        `/api/search?user_email=${encodeURIComponent(userEmail)}&q=&limit=100`
      );
      if (!response.ok) throw new Error('Failed to fetch messages');
      return response.json();
    },
  });

  if (isLoading) {
    return (
      <div className="p-4 space-y-3">
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} className="h-24 w-full" />
        ))}
      </div>
    );
  }

  if (error) {
    return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  }

  const filteredMessages = unreadOnly
    ? messages?.filter((m: any) => !m.is_read)
    : messages;

  if (!filteredMessages || filteredMessages.length === 0) {
    return <EmptyState message="No messages found" />;
  }

  return (
    <ScrollArea className="h-full">
      <div className="p-6 max-w-6xl space-y-3">
        {filteredMessages.map((message: any) => (
          <MessageCard
            key={message.id}
            message={message}
            selected={selectedMessageId === message.id}
            onClick={() => onSelectMessage(message.id, message.thread_id)}
          />
        ))}
      </div>
    </ScrollArea>
  );
}
