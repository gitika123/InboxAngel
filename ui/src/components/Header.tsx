import { Mail, Menu, Filter, List, Inbox } from 'lucide-react';
import { Input } from './ui/input';
import { Button } from './ui/button';
import { Avatar, AvatarFallback, AvatarImage } from './ui/avatar';
import { getUserEmail, setUserEmail } from '@/lib/api';
import { useState } from 'react';
import type { ViewMode } from '@/state/selection';

export function Header({
  unreadOnly,
  onUnreadOnlyChange,
  onMenuClick,
  viewMode,
  onViewModeChange,
}: {
  unreadOnly: boolean;
  onUnreadOnlyChange: (value: boolean) => void;
  onMenuClick: () => void;
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
}) {
  const [email, setEmail] = useState(getUserEmail());

  const handleEmailChange = (newEmail: string) => {
    setEmail(newEmail);
    setUserEmail(newEmail);
    // Trigger a page reload to fetch new data for the new user
    window.location.reload();
  };

  return (
    <header className="border-b bg-card px-4 py-3 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="md:hidden" onClick={onMenuClick}>
          <Menu className="h-5 w-5" />
        </Button>
        <Mail className="h-6 w-6 text-primary" />
        <h1 className="text-xl font-semibold">Email Assistant</h1>
      </div>

      <div className="flex items-center gap-3">
        {/* View Mode Toggle */}
        <div className="hidden md:flex items-center border rounded-lg p-1">
          <Button
            variant={viewMode === 'threads' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => onViewModeChange('threads')}
            className="gap-2"
          >
            <Inbox className="h-4 w-4" />
            Threads
          </Button>
          <Button
            variant={viewMode === 'messages' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => onViewModeChange('messages')}
            className="gap-2"
          >
            <List className="h-4 w-4" />
            Messages
          </Button>
        </div>

        <Input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onBlur={(e) => {
            if (e.target.value !== getUserEmail()) {
              handleEmailChange(e.target.value);
            }
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              handleEmailChange(email);
            }
          }}
          placeholder="user@example.com"
          className="w-48 sm:w-64"
        />
        <Button
          variant={unreadOnly ? 'default' : 'outline'}
          size="sm"
          onClick={() => onUnreadOnlyChange(!unreadOnly)}
          className="hidden sm:flex items-center gap-2"
        >
          <Filter className="h-4 w-4" />
          Unread
        </Button>
        
        {/* Spider-Man Profile Avatar */}
        <Avatar className="h-9 w-9 border-2 border-primary">
          <AvatarImage src="https://api.dicebear.com/7.x/bottts/svg?seed=spiderman&backgroundColor=red" alt="Profile" />
          <AvatarFallback className="bg-red-600 text-white">SM</AvatarFallback>
        </Avatar>
      </div>
    </header>
  );
}
