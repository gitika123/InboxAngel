import ReactMarkdown from 'react-markdown';
import type { Components } from 'react-markdown';

const markdownComponents: Components = {
  a: ({ node, ...props }) => (
    <a {...props} className="text-primary underline hover:text-primary/80" target="_blank" rel="noopener noreferrer" />
  ),
  p: ({ node, ...props }) => <p {...props} className="mb-3 last:mb-0" />,
  ul: ({ node, ...props }) => <ul {...props} className="list-disc list-inside mb-3 space-y-1" />,
  ol: ({ node, ...props }) => <ol {...props} className="list-decimal list-inside mb-3 space-y-1" />,
  li: ({ node, ...props }) => <li {...props} className="ml-2" />,
  h1: ({ node, ...props }) => <h1 {...props} className="text-2xl font-bold mb-3 mt-4 first:mt-0" />,
  h2: ({ node, ...props }) => <h2 {...props} className="text-xl font-bold mb-2 mt-3 first:mt-0" />,
  h3: ({ node, ...props }) => <h3 {...props} className="text-lg font-semibold mb-2 mt-3 first:mt-0" />,
  code: ({ node, inline, ...props }: any) =>
    inline ? (
      <code {...props} className="bg-muted px-1.5 py-0.5 rounded text-sm font-mono" />
    ) : (
      <code {...props} className="block bg-muted p-3 rounded-lg text-sm font-mono overflow-x-auto mb-3" />
    ),
  blockquote: ({ node, ...props }) => (
    <blockquote {...props} className="border-l-4 border-primary/30 pl-4 italic my-3 text-muted-foreground" />
  ),
};

export function Markdown({ content }: { content: string }) {
  return (
    <div className="prose prose-sm dark:prose-invert max-w-none">
      <ReactMarkdown components={markdownComponents}>{content}</ReactMarkdown>
    </div>
  );
}
