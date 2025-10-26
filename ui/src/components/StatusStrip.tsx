import { Alert, AlertDescription } from './ui/alert';

export function StatusStrip({ statusLine }: { statusLine?: string | null }) {
  if (!statusLine) return null;

  return (
    <Alert className="mb-4">
      <AlertDescription className="text-sm">{statusLine}</AlertDescription>
    </Alert>
  );
}
