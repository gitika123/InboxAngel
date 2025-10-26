import { useState, useEffect, useRef } from 'react';
import { useMutation } from '@tanstack/react-query';
import { ask } from '@/lib/api';
import { Input } from './ui/input';
import { Button } from './ui/button';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { MicOff, Send, Sparkles, ChevronDown, ChevronUp, Zap, Volume2, VolumeX } from 'lucide-react';
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from './ui/tooltip';
import { Markdown } from '@/lib/markdown';
import { Loader2 } from './Loader';
import { isStructuredResponse } from '@/types';
import type { AskOut } from '@/types';
import { ScrollArea } from './ui/scroll-area';

type HistoryItem = {
  query: string;
  response: AskOut;
};

export function AssistantAsk({
  onCitationClick,
}: {
  onCitationClick: (messageId: string, threadId: string) => void;
}) {
  const [query, setQuery] = useState('');
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [showNarration, setShowNarration] = useState(false);
  const [playingAudio, setPlayingAudio] = useState<number | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const askMutation = useMutation({
    mutationFn: ask,
    onSuccess: (response) => {
      setHistory((prev) => [...prev, { query, response }]);
      setQuery('');
    },
  });

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [history, askMutation.isPending]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    askMutation.mutate(query);
  };

  const playAudio = async (text: string, idx: number) => {
    try {
      // If already playing this message, stop it
      if (playingAudio === idx) {
        window.speechSynthesis.cancel();
        setPlayingAudio(null);
        return;
      }

      // Stop any other playing audio
      window.speechSynthesis.cancel();
      setPlayingAudio(idx);

      // Create speech utterance
      const utterance = new SpeechSynthesisUtterance(text);
      
      // Optional: Set voice properties
      utterance.rate = 1.0; // Speed (0.1 to 10)
      utterance.pitch = 1.0; // Pitch (0 to 2)
      utterance.volume = 1.0; // Volume (0 to 1)

      // Try to find a good English voice
      const voices = window.speechSynthesis.getVoices();
      const englishVoice = voices.find(voice => 
        voice.lang.startsWith('en-') && voice.name.includes('Google')
      ) || voices.find(voice => voice.lang.startsWith('en-'));
      
      if (englishVoice) {
        utterance.voice = englishVoice;
      }

      // Handle completion
      utterance.onend = () => {
        setPlayingAudio(null);
      };

      utterance.onerror = (event) => {
        console.error('Speech synthesis error:', event);
        setPlayingAudio(null);
      };

      // Start speaking
      window.speechSynthesis.speak(utterance);
    } catch (error) {
      console.error('Audio playback error:', error);
      setPlayingAudio(null);
    }
  };

  const currentResponse = askMutation.data;
  const statusLine = currentResponse && isStructuredResponse(currentResponse)
    ? currentResponse.status_line
    : null;

  return (
    <div className="flex flex-col h-full bg-gradient-to-b from-background to-muted/20">
      <ScrollArea className="flex-1 px-4">
        <div className="max-w-3xl mx-auto py-4 space-y-6">
          {history.length === 0 && !askMutation.isPending && !currentResponse && (
            <div className="flex flex-col items-center justify-center h-full text-center p-8 animate-in fade-in duration-500">
              <div className="relative">
                <Sparkles className="h-20 w-20 text-primary/50 mb-6 animate-pulse" />
                <div className="absolute inset-0 bg-primary/10 blur-3xl rounded-full" />
              </div>
              <h3 className="text-2xl font-bold mb-3 bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">
                AI Email Assistant
              </h3>
              <p className="text-sm text-muted-foreground max-w-md leading-relaxed">
                Ask me anything about your emails. I can help you find information, summarize
                threads, draft responses, and answer questions.
              </p>
            </div>
          )}

          {history.map((item, idx) => (
            <div key={idx} className="space-y-3 animate-in slide-in-from-bottom duration-300">
              {/* User Query */}
              <div className="flex justify-end">
                <div className="max-w-[80%] p-4 rounded-2xl bg-primary text-primary-foreground shadow-md">
                  <p className="text-sm font-medium">{item.query}</p>
                </div>
              </div>

              {/* Status Line below user message - Gemini-style */}
              {isStructuredResponse(item.response) && item.response.status_line && (
                <div className="flex justify-start pl-4 animate-in slide-in-from-left duration-300">
                  <Badge 
                    variant="outline" 
                    className="bg-primary/10 border-primary/20 text-primary px-3 py-1.5 text-xs font-medium flex items-center gap-2 w-fit"
                  >
                    <Zap className="h-3 w-3" />
                    {item.response.status_line}
                  </Badge>
                </div>
              )}

              {/* AI Response */}
              <div className="flex justify-start">
                <Card className="max-w-[85%] shadow-lg border-primary/10 hover:shadow-xl transition-shadow duration-300">
                  <CardContent className="p-5">
                    {isStructuredResponse(item.response) ? (
                      <>
                        <div className="prose prose-sm max-w-none dark:prose-invert">
                          <Markdown content={item.response.answer_text} />
                        </div>
                        
                        {item.response.citations && item.response.citations.length > 0 && (
                          <div className="mt-5 pt-4 border-t">
                            <p className="text-xs font-semibold text-muted-foreground mb-3 flex items-center gap-2">
                              <span className="inline-block w-1 h-4 bg-primary rounded-full" />
                              Sources ({item.response.citations.length})
                            </p>
                            <div className="space-y-2">
                              {item.response.citations.map((citation, cidx) => (
                                <div
                                  key={cidx}
                                  onClick={() => onCitationClick(citation.message_id, citation.thread_id)}
                                  className="text-xs p-3 rounded-lg bg-muted/50 hover:bg-muted border border-transparent hover:border-primary/20 cursor-pointer transition-all duration-200 group"
                                >
                                  <p className="text-muted-foreground group-hover:text-foreground transition-colors line-clamp-2">
                                    "{citation.snippet}"
                                  </p>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {item.response.speak_text && (() => {
                          const speakText = item.response.speak_text;
                          return (
                            <div className="mt-5 pt-4 border-t">
                              <button
                                onClick={() => setShowNarration(!showNarration)}
                                className="flex items-center gap-2 text-xs font-semibold text-muted-foreground hover:text-foreground transition-colors"
                              >
                                {showNarration ? (
                                  <ChevronUp className="h-3.5 w-3.5" />
                                ) : (
                                  <ChevronDown className="h-3.5 w-3.5" />
                                )}
                                Voice Narration
                              </button>
                              {showNarration && (
                                <div className="text-sm mt-3 p-3 bg-muted/30 rounded-lg text-muted-foreground italic border-l-2 border-primary flex items-start gap-2">
                                  <button
                                    onClick={() => playAudio(speakText || '', idx)}
                                    className="flex-shrink-0 p-1.5 hover:bg-muted rounded transition-colors"
                                    title={playingAudio === idx ? 'Stop audio' : 'Play audio'}
                                  >
                                    {playingAudio === idx ? (
                                      <VolumeX className="h-4 w-4" />
                                    ) : (
                                      <Volume2 className="h-4 w-4" />
                                    )}
                                  </button>
                                  <span className="flex-1">{speakText}</span>
                                </div>
                              )}
                            </div>
                          );
                        })()}
                      </>
                    ) : (
                      <div className="prose prose-sm max-w-none dark:prose-invert">
                        <Markdown content={item.response.answer} />
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            </div>
          ))}

          {askMutation.isPending && (
            <div className="space-y-3 animate-in slide-in-from-bottom duration-300">
              <div className="flex justify-end">
                <div className="max-w-[80%] p-4 rounded-2xl bg-primary text-primary-foreground shadow-md">
                  <p className="text-sm font-medium">{query}</p>
                </div>
              </div>

              {/* Status Line for pending query */}
              {statusLine && (
                <div className="flex justify-start pl-4 animate-in slide-in-from-left duration-300">
                  <Badge 
                    variant="outline" 
                    className="bg-primary/10 border-primary/20 text-primary px-3 py-1.5 text-xs font-medium flex items-center gap-2 w-fit animate-pulse"
                  >
                    <Zap className="h-3 w-3" />
                    {statusLine}
                  </Badge>
                </div>
              )}

              <div className="flex justify-start">
                <Card className="max-w-[85%] shadow-lg border-primary/10">
                  <CardContent className="p-5 flex items-center gap-3">
                    <Loader2 className="h-5 w-5 text-primary" />
                    <span className="text-sm text-muted-foreground">Analyzing your emails...</span>
                  </CardContent>
                </Card>
              </div>
            </div>
          )}

          {/* Scroll anchor */}
          <div ref={scrollRef} />
        </div>
      </ScrollArea>

      <form onSubmit={handleSubmit} className="p-4 border-t bg-card/50 backdrop-blur-sm">
        <div className="max-w-3xl mx-auto flex gap-2">
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask about your emails..."
            disabled={askMutation.isPending}
            className="flex-1 h-11 bg-background"
          />
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button type="button" size="icon" variant="outline" disabled className="h-11 w-11">
                  <MicOff className="h-4 w-4" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Voice coming soon</TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <Button 
            type="submit" 
            disabled={!query.trim() || askMutation.isPending}
            className="h-11 px-6 bg-gradient-to-r from-primary to-primary/80 hover:from-primary/90 hover:to-primary/70"
          >
            <Send className="h-4 w-4 mr-2" />
            Send
          </Button>
        </div>
      </form>
    </div>
  );
}
