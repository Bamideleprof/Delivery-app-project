import { useEffect, useRef, useState, type SyntheticEvent } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { getChatHistory, markMessagesRead } from '@/api/chat';
import type { Message } from '@/types/message';
import { Button } from '@/components/ui/Button';
import { Send, MessageSquare, Check, CheckCheck } from 'lucide-react';
import { format } from 'date-fns';
import { cn } from '@/lib/cn';

export function ChatPanel({ orderId }: { orderId: string }) {
  const { user } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [newMessage, setNewMessage] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  // 1. Play a "beep" sound using Web Audio API (No audio files needed!)
  const playBeep = () => {
    try {
      const AudioContext = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioContext) return;
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.type = 'sine';
      osc.frequency.setValueAtTime(800, ctx.currentTime); // Pitch
      gain.gain.setValueAtTime(0.1, ctx.currentTime);     // Volume
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.1); // Fade out
      osc.start();
      osc.stop(ctx.currentTime + 0.1);
    } catch (e) {
      console.error("Audio play failed", e);
    }
  };

  // Scroll to bottom whenever messages change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  // Auto-mark messages as read when they arrive and the window is focused
  useEffect(() => {
    const unreadMessages = messages.filter(m => m.sender_id !== user?.id && !m.read_at);
    if (unreadMessages.length > 0 && document.visibilityState === 'visible') {
      markMessagesRead(orderId).catch(console.error);
      
      // Optimistically update the UI so the sender sees the blue tick
      setMessages(prev => prev.map(m => 
        m.sender_id !== user?.id && !m.read_at ? { ...m, read_at: new Date().toISOString() } : m
      ));
    }
  }, [messages, orderId, user?.id]);

  useEffect(() => {
    if (!user) return;

    getChatHistory(orderId).then(setMessages).catch(console.error);

    // ✅ FIX: Dynamic WebSocket URL for both localhost and production
    const token = localStorage.getItem('access_token');
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host; 
    const wsUrl = `${protocol}//${host}/ws/orders/${orderId}?token=${token}`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => setIsConnected(true);
    ws.onclose = () => setIsConnected(false);

    ws.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        
        if (payload.event === 'message' || payload.event === 'system') {
          const newMsg = payload.data;
          
          setMessages((prev) => {
            if (prev.some((m) => m.id === newMsg.id)) return prev;
            return [...prev, newMsg];
          });

          // Play beep if the message is from the OTHER person
          if (newMsg.sender_id !== user.id && newMsg.message_type !== 'system') {
            playBeep();
          }
        }

        if (payload.event === 'messages_read') {
          const readerId = payload.data.reader_id;
          // If the OTHER person read the messages, mark all MY messages as read
          if (readerId !== user.id) {
            setMessages((prev) => 
              prev.map(m => m.sender_id === user.id ? { ...m, read_at: new Date().toISOString() } : m)
            );
          }
        }
      } catch (err) {
        console.error("WS parse error", err);
      }
    };

    return () => ws.close();
  }, [orderId, user]);

  const sendMessage = (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!newMessage.trim() || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;

    wsRef.current.send(JSON.stringify({
      content: newMessage.trim(),
      message_type: 'text'
    }));
    setNewMessage('');
  };

  return (
    // ✅ FIXED: Changed 'h-100' to 'h-[500px]' so it has a valid height
    <div className="flex flex-col h-125 border border-gray-200 dark:border-zinc-800 rounded-card overflow-hidden bg-white dark:bg-zinc-950">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-100 dark:border-zinc-800 bg-gray-50 dark:bg-zinc-900 flex items-center justify-between">
        <h3 className="font-semibold flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-primary" /> Order Chat
        </h3>
        <span className={cn("text-xs px-2 py-1 rounded-full", isConnected ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700")}>
          {isConnected ? 'Live' : 'Connecting...'}
        </span>
      </div>

      {/* Messages Area */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.length === 0 ? (
          <p className="text-center text-gray-400 text-sm mt-10">No messages yet. Say hello!</p>
        ) : (
          messages.map((msg) => {
            const isMe = msg.sender_id === user?.id;
            const isSystem = msg.message_type === 'system';

            if (isSystem) {
              return (
                <div key={msg.id} className="flex justify-center my-2">
                  <span className="text-xs text-gray-500 bg-gray-100 dark:bg-zinc-800 px-3 py-1.5 rounded-full">
                    {msg.content}
                  </span>
                </div>
              );
            }

            if (msg.message_type === 'image') {
              return (
                <div key={msg.id} className={cn("flex flex-col max-w-[80%]", isMe ? "ml-auto items-end" : "mr-auto items-start")}>
                  {/* Wrapping in <a> makes it clickable to open full screen */}
                  <a href={msg.attachment_url || ''} target="_blank" rel="noreferrer">
                    <img 
                      src={msg.attachment_url || ''} 
                      alt="Delivery proof" 
                      className="rounded-xl max-w-full h-auto shadow-sm border border-gray-200 hover:opacity-90 transition-opacity cursor-pointer"
                    />
                  </a>
                  <span className="text-[10px] text-gray-400 mt-1">{format(new Date(msg.created_at), 'h:mm a')}</span>
                </div>
              );
            }

            return (
              <div key={msg.id} className={cn("flex flex-col max-w-[80%]", isMe ? "ml-auto items-end" : "mr-auto items-start")}>
                <div className={cn("px-3 py-2 rounded-2xl text-sm", isMe ? "bg-primary text-white rounded-tr-sm" : "bg-gray-100 dark:bg-zinc-800 text-gray-900 dark:text-gray-50 rounded-tl-sm")}>
                  {msg.content}
                </div>
                
                {/* Timestamp and Read Receipts */}
                <div className="flex items-center gap-1 mt-1">
                  <span className="text-[10px] text-gray-400">{format(new Date(msg.created_at), 'h:mm a')}</span>
                  {isMe && (
                    <span className="text-gray-400">
                      {msg.read_at ? (
                        <CheckCheck className="w-3.5 h-3.5 text-blue-500" /> // Blue double tick
                      ) : (
                        <Check className="w-3.5 h-3.5" /> // Grey single tick
                      )}
                    </span>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Input Area */}
      <form onSubmit={sendMessage} className="p-3 border-t border-gray-100 dark:border-zinc-800 bg-white dark:bg-zinc-950 flex gap-2">
        <input
          type="text"
          value={newMessage}
          onChange={(e) => setNewMessage(e.target.value)}
          placeholder="Type a message..."
          className="flex-1 px-4 py-2 text-sm rounded-full bg-gray-100 dark:bg-zinc-900 border border-transparent focus:border-primary focus:bg-white dark:focus:bg-zinc-950 outline-none transition-colors"
        />
        <Button type="submit" size="sm" className="rounded-full w-10 h-10 p-0 shrink-0" disabled={!newMessage.trim() || !isConnected}>
          <Send className="w-4 h-4" />
        </Button>
      </form>
    </div>
  );
}