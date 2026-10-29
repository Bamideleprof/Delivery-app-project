import { useEffect, useRef, useState, type SyntheticEvent } from 'react';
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

export function SupportChatModal({ ticket, onClose }: { ticket: SupportTicket | null, onClose: () => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  // Extract ID safely so useEffect dependencies don't break
  const ticketId = ticket?.id;
  const sessionId = ticket?.session_id;

  useEffect(() => {
    if (!ticketId || !sessionId) {
      console.error("Missing ticketId or sessionId in SupportChatModal");
      return;
    }
    
    // 1. Load Chat History from Database
    apiClient.get(`/support/tickets/${ticketId}/messages`)
      .then(res => setMessages(res.data))
      .catch(err => console.error("Failed to load history", err));

    // 2. Connect to WebSocket for live updates
    const wsUrl = `ws://127.0.0.1:8000/ws/support/${sessionId}`;
    console.log("Admin connecting to WebSocket:", wsUrl);
    
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => console.log("Admin WebSocket CONNECTED to room:", sessionId);
    ws.onerror = (e) => console.error("Admin WebSocket ERROR", e);

    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      console.log("Admin received WS message:", payload);

      if (payload.event === 'message') {
        // Ignore echo
        if (payload.data.sender === 'admin') return; 
        setMessages((prev) => [...prev, { content: payload.data.content, sender: payload.data.sender }]);
      }
    };

    return () => ws.close();
  }, [ticketId, sessionId]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!input.trim() || !ticketId) return;
    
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

  // If ticket is null, the Modal will be closed, but we still render the shell safely
  return (
    <Modal isOpen={!!ticket} onClose={onClose} title="Live Support Chat">
      <p className="text-xs text-gray-500 mb-4">
        User Question: <span className="italic">"{ticket?.question || ''}"</span>
      </p>
      
      <div 
        ref={scrollRef} 
        className="h-64 overflow-y-auto bg-gray-50 dark:bg-zinc-900 rounded-lg p-3 space-y-3 mb-4 border border-gray-200 dark:border-zinc-800"
      >
        {messages.length === 0 ? (
          <p className="text-center text-gray-400 text-sm mt-10">Send a message to start chatting...</p>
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
    </Modal>
  );
}