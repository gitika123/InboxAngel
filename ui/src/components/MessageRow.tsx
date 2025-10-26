import type { MessageOut } from '@/types';
import { formatRelativeTime, formatFullTime } from '@/lib/time';
import { cn } from '@/lib/utils';
import { Circle, CircleDot } from 'lucide-react';
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from './ui/tooltip';

export function MessageRow({
  message,
  selected,
  onClick,
}: {
  message: MessageOut;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <TooltipProvider>
      <div
        onClick={onClick}
        className={cn(
          'p-3 border-b cursor-pointer hover:bg-accent/50 transition-colors',
          selected && 'bg-accent',
          !message.is_read && 'bg-primary/5'
        )}
      >
        <div className="flex items-start gap-3">
          <div className="pt-0.5">
            {message.is_read ? (
              <Circle className="h-4 w-4 text-muted-foreground" />
            ) : (
              <CircleDot className="h-4 w-4 text-primary" />
            )}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-baseline gap-2">
              <span className={cn('text-sm', !message.is_read && 'font-semibold')}>
                {message.sender_name || message.sender_email || 'Unknown'}
              </span>
              {message.sent_at && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="text-xs text-muted-foreground">
                      {formatRelativeTime(message.sent_at)}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent>
                    <p>{formatFullTime(message.sent_at)}</p>
                  </TooltipContent>
                </Tooltip>
              )}
            </div>
            {message.subject && (
              <p className="text-xs text-muted-foreground truncate mt-0.5">{message.subject}</p>
            )}
          </div>
        </div>
      </div>
    </TooltipProvider>
  );
}
