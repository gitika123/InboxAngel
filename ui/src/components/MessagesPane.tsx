import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listThreadMessages, patchMessage } from '@/lib/api';
import { ScrollArea } from './ui/scroll-area';
import { MessageRow } from './MessageRow';
import { ErrorState } from './ErrorState';
import { EmptyState } from './EmptyState';
import { Card, CardContent, CardHeader } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Avatar, AvatarFallback } from './ui/avatar';
import { Check, CircleDot, Mail, User, Calendar } from 'lucide-react';
import { Skeleton } from './ui/skeleton';
import { useToast } from './ui/use-toast';
import { formatRelativeTime } from '@/lib/time';
import type { MessageOut } from '@/types';
import { cn } from '@/lib/utils';

export function MessagesPane({
  threadId,
  selectedMessageId,
  onSelectMessage,
}: {
  threadId: string | null;
  selectedMessageId: string | null;
  onSelectMessage: (messageId: string) => void;
}) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const {
    data: messages,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['messages', threadId],
    queryFn: () => (threadId ? listThreadMessages(threadId) : Promise.resolve([])),
    enabled: !!threadId,
  });

  const patchMutation = useMutation({
    mutationFn: ({ messageId, patch }: { messageId: string; patch: { is_read: boolean } }) =>
      patchMessage(messageId, patch),
    onSuccess: (updatedMessage: MessageOut) => {
      // Update the messages cache
      queryClient.setQueryData(['messages', threadId], (old: MessageOut[] | undefined) => {
        if (!old) return old;
        return old.map((msg) => (msg.id === updatedMessage.id ? updatedMessage : msg));
      });
      // Invalidate threads to update unread counts
      queryClient.invalidateQueries({ queryKey: ['threads'] });
    },
    onError: (error: Error) => {
      toast({
        title: 'Error',
        description: error.message,
        variant: 'destructive',
      });
    },
  });

  if (!threadId) {
    return <EmptyState message="Select a thread to view messages" />;
  }

  if (isLoading) {
    return (
      <div className="p-4 space-y-3">
        {[...Array(3)].map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    );
  }

  if (error) {
    return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  }

  if (!messages || messages.length === 0) {
    return <EmptyState message="No messages in this thread" />;
  }

  const selectedMessage = messages.find((m: MessageOut) => m.id === selectedMessageId);
  
  const senderInitials = selectedMessage?.sender_name
    ? selectedMessage.sender_name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2)
    : selectedMessage?.sender_email?.[0]?.toUpperCase() || 'U';

  return (
    <div className="flex flex-col h-full">
      <ScrollArea className="flex-1">
        <div className="p-4 space-y-2">
          {messages.map((message: MessageOut) => (
            <MessageRow
              key={message.id}
              message={message}
              selected={selectedMessageId === message.id}
              onClick={() => onSelectMessage(message.id)}
            />
          ))}
        </div>
      </ScrollArea>

      {selectedMessage && (
        <Card className="m-4 shadow-lg border-primary/20 animate-in slide-in-from-bottom duration-300">
          <CardHeader className="pb-4 space-y-4">
            {/* Subject Line with Icon */}
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-start gap-3 flex-1 min-w-0">
                <Mail className="h-5 w-5 text-primary mt-0.5 flex-shrink-0" />
                <div className="min-w-0 flex-1">
                  <Badge variant="outline" className="mb-2 text-xs">Subject</Badge>
                  <h3 className="text-lg font-bold leading-tight">
                    {selectedMessage.subject || '(No subject)'}
                  </h3>
                </div>
              </div>
              <Button
                size="sm"
                variant={selectedMessage.is_read ? 'outline' : 'default'}
                onClick={() =>
                  patchMutation.mutate({
                    messageId: selectedMessage.id,
                    patch: { is_read: !selectedMessage.is_read },
                  })
                }
                disabled={patchMutation.isPending}
                className="flex-shrink-0"
              >
                {selectedMessage.is_read ? (
                  <>
                    <CircleDot className="h-4 w-4 mr-2" />
                    Mark Unread
                  </>
                ) : (
                  <>
                    <Check className="h-4 w-4 mr-2" />
                    Mark Read
                  </>
                )}
              </Button>
            </div>

            {/* From/To Section */}
            <div className="flex items-start gap-4 pt-3 border-t">
              <Avatar className="h-12 w-12">
                <AvatarFallback className={cn(
                  'text-sm font-bold',
                  !selectedMessage.is_read ? 'bg-primary text-primary-foreground' : 'bg-muted'
                )}>
                  {senderInitials}
                </AvatarFallback>
              </Avatar>
              
              <div className="flex-1 min-w-0 space-y-2">
                <div className="flex items-center gap-2">
                  <Badge variant="secondary" className="gap-1">
                    <User className="h-3 w-3" />
                    From
                  </Badge>
                  <span className="font-semibold truncate">
                    {selectedMessage.sender_name || selectedMessage.sender_email || 'Unknown'}
                  </span>
                </div>
                <div className="text-sm text-muted-foreground truncate">
                  {selectedMessage.sender_email}
                </div>
                {selectedMessage.sent_at && (
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <Calendar className="h-3 w-3" />
                    {formatRelativeTime(selectedMessage.sent_at)}
                  </div>
                )}
              </div>
            </div>
          </CardHeader>

          <CardContent className="pt-0">
            <ScrollArea className="h-64 rounded-lg border bg-muted/30 p-4">
              <pre className="whitespace-pre-wrap text-sm font-sans leading-relaxed">
                {selectedMessage.plain_text || '(No content)'}
              </pre>
            </ScrollArea>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
