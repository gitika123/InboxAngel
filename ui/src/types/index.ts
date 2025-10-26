export type ThreadOut = {
  id: string;
  subject: string;
  unread_count: number;
  last_message_at?: string | null;
};

export type MessageOut = {
  id: string;
  thread_id: string;
  subject?: string | null;
  sender_email?: string | null;
  sender_name?: string | null;
  sent_at?: string | null;
  is_read: boolean;
  plain_text?: string | null;
};

export type AskOutStructured = {
  answer_text: string;
  speak_text?: string | null;
  citations?: Array<{ message_id: string; thread_id: string; snippet: string }>;
  status_line?: string | null;
};

export type AskOutLegacy = { answer: string };

export type AskOut = AskOutStructured | AskOutLegacy;

// Type guard
export function isStructuredResponse(response: AskOut): response is AskOutStructured {
  return 'answer_text' in response;
}
