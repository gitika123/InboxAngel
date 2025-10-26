import { formatDistanceToNow, parseISO, format } from 'date-fns';

export function formatRelativeTime(dateString: string | null | undefined): string {
  if (!dateString) return 'Unknown';

  try {
    const date = parseISO(dateString);
    return formatDistanceToNow(date, { addSuffix: true });
  } catch {
    return dateString;
  }
}

export function formatFullTime(dateString: string | null | undefined): string {
  if (!dateString) return 'Unknown';

  try {
    const date = parseISO(dateString);
    return format(date, 'PPpp'); // e.g., "Apr 29, 2021, 12:00:00 PM"
  } catch {
    return dateString;
  }
}
