import { Loader } from 'lucide-react';

export function Loader2({ className }: { className?: string }) {
  return <Loader className={`animate-spin ${className || ''}`} />;
}

export function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center p-8">
      <Loader2 className="h-8 w-8 text-primary" />
    </div>
  );
}
