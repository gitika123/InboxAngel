import { Inbox } from 'lucide-react';

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex flex-col items-center justify-center p-12 space-y-4">
      <Inbox className="h-16 w-16 text-muted-foreground/50" />
      <p className="text-center text-muted-foreground">{message}</p>
    </div>
  );
}
