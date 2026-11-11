import { useEffect, useRef, useState, useCallback, type SyntheticEvent } from 'react';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import type { SupportTicket } from '@/api/admin';
import { Send, User, Headset } from 'lucide-react';
import { cn } from '@/lib/cn';
import { apiClient } from '@/api/client';
import { toast } from 'sonner';

interface Message {
  content: string;
  sender: 'user' | 'admin';
}

export function SupportChatModal({ 
  ticket, 
  onClose, 
  isReadOnly = false 
}: { 
  ticket: SupportTicket | null; 
  onClose: () => void; 
  isReadOnly?: boolean;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const ticketId = ticket?.id;
  const sessionId = ticket?.session_id;

  // ✅ 1. Define markAsRead safely
  const markAsRead = useCallback(async () => {
    if (!sessionId || isReadOnly) return;
    try {
      await apiClient.patch(`/support/tickets/by-session/${sessionId}/read`);
    } catch (err) {
      console.error("Failed to mark messages as read", err);
    }
  }, [sessionId, isReadOnly]);

  useEffect(() => {
    if (!ticketId || !sessionId) {
      console.error("Missing ticketId or sessionId in SupportChatModal");
      return;
    }
    
    // 1. Load Chat History from Database
    apiClient.get(`/support/tickets/${ticketId}/messages`)
      .then(res => {
        setMessages(res.data);
        // ✅ 2. Mark as read after history loads
        markAsRead(); 
      })
      .catch(err => console.error("Failed to load history", err));

    // 3. Connect to WebSocket for live updates (Only if not read-only)
    if (!isReadOnly) {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const host = window.location.host;
      const wsUrl = `${protocol}//${host}/ws/support/${sessionId}`;
      
      console.log("Admin connecting to WebSocket:", wsUrl);
      
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => console.log("Admin WebSocket CONNECTED to room:", sessionId);
      ws.onerror = (e) => console.error("Admin WebSocket ERROR", e);

      ws.onmessage = (event) => {
        const payload = JSON.parse(event.data);
        console.log("Admin received WS message:", payload);

        if (payload.event === 'message') {
          if (payload.data.sender === 'admin') return; 
          
          setMessages((prev) => [...prev, { content: payload.data.content, sender: payload.data.sender }]);
          
          // ✅ 3. Mark as read immediately since the modal is open
          markAsRead(); 
        }
      };

      return () => ws.close();
    }
  }, [ticketId, sessionId, isReadOnly, markAsRead]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!input.trim() || !ticketId || isReadOnly) return;
    
    const messageContent = input.trim();
    setInput('');
    
    setMessages((prev) => [...prev, { content: messageContent, sender: 'admin' }]);

    try {
      await apiClient.post(`/support/tickets/${ticketId}/messages`, {
        content: messageContent,
        sender: 'admin'
      });
    } catch (err) {
      console.error("Failed to send message", err);
      toast.error("Failed to send message.");
    }
  };

  return (
    <Modal 
      isOpen={!!ticket} 
      onClose={onClose} 
      title={isReadOnly ? "Ticket History (Read-Only)" : "Live Support Chat"}
    >
      <p className="text-xs text-gray-500 mb-4">
        User Question: <span className="italic">"{ticket?.question || ''}"</span>
      </p>
      
      <div 
        ref={scrollRef} 
        className="h-64 overflow-y-auto bg-gray-50 dark:bg-zinc-900 rounded-lg p-3 space-y-3 mb-4 border border-gray-200 dark:border-zinc-800"
      >
        {messages.length === 0 ? (
          <p className="text-center text-gray-400 text-sm mt-10">
            {isReadOnly ? "No messages were exchanged for this ticket." : "Send a message to start chatting..."}
          </p>
        ) : (
          messages.map((m, i) => (
            <div key={i} className={cn("flex gap-2 max-w-[85%]", m.sender === 'admin' ? "ml-auto flex-row-reverse" : "")}>
              <div className={cn("w-6 h-6 rounded-full flex items-center justify-center shrink-0", m.sender === 'admin' ? "bg-primary text-white" : "bg-gray-200 text-gray-600")}>
                {m.sender === 'admin' ? <Headset className="w-3 h-3" /> : <User className="w-3 h-3" />}
              </div>
              <div className={cn("px-3 py-2 rounded-xl text-sm", m.sender === 'admin' ? "bg-primary text-white rounded-tr-sm" : "bg-white dark:bg-zinc-800 text-gray-900 dark:text-gray-100 shadow-sm rounded-tl-sm")}>
                {m.content}
              </div>
            </div>
          ))
        )}
      </div>

      {!isReadOnly ? (
        <form onSubmit={handleSend} className="flex gap-2">
          <Input 
            value={input} 
            onChange={(e) => setInput(e.target.value)} 
            placeholder="Type your reply..." 
            className="flex-1" 
          />
          <Button type="submit" disabled={!input.trim()}>
            <Send className="w-4 h-4" />
          </Button>
        </form>
      ) : (
        <p className="text-center text-sm text-gray-500 pt-4 border-t border-gray-100 dark:border-zinc-800">
          This ticket has been marked as resolved.
        </p>
      )}
    </Modal>
  );
}