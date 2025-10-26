import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { AssistantAsk } from './AssistantAsk';
import { SearchPane } from './SearchPane';
import { Sparkles, Search } from 'lucide-react';

export function AssistantPane({
  onCitationClick,
  onSearchResultClick,
}: {
  onCitationClick: (messageId: string, threadId: string) => void;
  onSearchResultClick: (messageId: string, threadId: string) => void;
}) {
  return (
    <div className="h-full flex flex-col">
      <Tabs defaultValue="assistant" className="flex-1 flex flex-col">
        <TabsList className="grid w-full grid-cols-2 mx-4 mt-4">
          <TabsTrigger value="assistant" className="flex items-center gap-2">
            <Sparkles className="h-4 w-4" />
            Assistant
          </TabsTrigger>
          <TabsTrigger value="search" className="flex items-center gap-2">
            <Search className="h-4 w-4" />
            Search
          </TabsTrigger>
        </TabsList>
        <TabsContent value="assistant" className="flex-1 m-0">
          <AssistantAsk onCitationClick={onCitationClick} />
        </TabsContent>
        <TabsContent value="search" className="flex-1 m-0">
          <SearchPane onResultClick={onSearchResultClick} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
