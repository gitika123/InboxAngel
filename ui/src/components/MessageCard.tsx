import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Avatar, AvatarFallback } from './ui/avatar';
import { formatRelativeTime } from '@/lib/time';
import { Mail, Circle } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { MessageOut } from '@/types';

export function MessageCard({
  message,
  selected,
  onClick,
}: {
  message: MessageOut;
  selected: boolean;
  onClick: () => void;
}) {
  const senderInitials = message.sender_name
    ? message.sender_name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2)
    : message.sender_email?.[0]?.toUpperCase() || 'U';

  return (
    <Card
      onClick={onClick}
      className={cn(
        'cursor-pointer transition-all duration-200 hover:shadow-md hover:border-primary/50',
        selected && 'border-primary shadow-md bg-primary/5',
        !message.is_read && 'border-l-4 border-l-primary'
      )}
    >
      <CardContent className="p-4">
        <div className="flex gap-3">
          {/* Sender Avatar */}
          <Avatar className="h-10 w-10 flex-shrink-0">
            <AvatarFallback className={cn(
              'text-xs font-semibold',
              !message.is_read ? 'bg-primary text-primary-foreground' : 'bg-muted'
            )}>
              {senderInitials}
            </AvatarFallback>
          </Avatar>

          <div className="flex-1 min-w-0 space-y-2">
            {/* Header: Sender and Time */}
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h4 className={cn(
                    'text-sm font-semibold truncate',
                    !message.is_read && 'text-foreground'
                  )}>
                    {message.sender_name || message.sender_email || 'Unknown Sender'}
                  </h4>
                  {!message.is_read && (
                    <Circle className="h-2 w-2 fill-primary text-primary flex-shrink-0" />
                  )}
                </div>
                <p className="text-xs text-muted-foreground truncate">
                  {message.sender_email}
                </p>
              </div>
              <span className="text-xs text-muted-foreground whitespace-nowrap">
                {message.sent_at ? formatRelativeTime(message.sent_at) : 'Unknown'}
              </span>
            </div>

            {/* Subject Line */}
            <div className="flex items-center gap-2">
              <Mail className="h-3.5 w-3.5 text-muted-foreground flex-shrink-0" />
              <Badge variant="outline" className="text-xs font-medium flex-shrink-0">
                Subject:
              </Badge>
              <p className={cn(
                'text-sm',
                !message.is_read ? 'font-semibold' : 'text-muted-foreground'
              )}>
                {message.subject || '(No subject)'}
              </p>
            </div>

            {/* Preview */}
            <p className="text-xs text-muted-foreground line-clamp-3 leading-relaxed">
              {message.plain_text?.slice(0, 250) || '(No content)'}
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
