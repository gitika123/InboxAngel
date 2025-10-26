import type { ThreadOut } from '@/types';
import { formatRelativeTime } from '@/lib/time';
import { Badge } from './ui/badge';
import { cn } from '@/lib/utils';

export function ThreadItem({
  thread,
  selected,
  onClick,
}: {
  thread: ThreadOut;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <div
      onClick={onClick}
      className={cn(
        'p-4 border-b cursor-pointer hover:bg-accent/50 transition-colors',
        selected && 'bg-accent'
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <h3
            className={cn(
              'text-sm truncate',
              thread.unread_count > 0 ? 'font-bold' : 'font-normal'
            )}
          >
            {thread.subject || '(No subject)'}
          </h3>
          {thread.last_message_at && (
            <p className="text-xs text-muted-foreground mt-1">
              {formatRelativeTime(thread.last_message_at)}
            </p>
          )}
        </div>
        {thread.unread_count > 0 && (
          <Badge variant="default" className="ml-2 shrink-0">
            {thread.unread_count}
          </Badge>
        )}
      </div>
    </div>
  );
}
