import { useState, useRef, useEffect, type SyntheticEvent } from 'react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { askSupport, type SupportSource, type SupportActionButton } from '@/api/support';
import { apiClient } from '@/api/client'; 
import { Loader2, Send, Bot, User, MessageSquare, X, BookOpen, UserRound, Check, CheckCheck } from 'lucide-react';
import { cn } from '@/lib/cn';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { toast } from 'sonner';

const SUGGESTIONS = [
  "Where is my order?",
  "How do I withdraw earnings?",
  "How do I top up my wallet?",
  "How do I update my profile?",
  "Talk to a human agent"
];

interface ChatMessage {
  role: 'user' | 'assistant' | 'human_admin';
  content: string;
  sources?: SupportSource[];
  read_at?: string | null; 
  action?:  SupportActionButton | null; 
}

export function SupportWidget() {
  const location = useLocation();
  const { user } = useAuth();
  const navigate = useNavigate(); // ✅ FIXED: Moved inside the component!
  
  if (location.pathname.startsWith('/admin') || user?.role?.toLowerCase() === 'admin') {
    return null;
  }
  
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId] = useState(() => {
    let id = localStorage.getItem('support_session_id');
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem('support_session_id', id);
    }
    return id;
  });

  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: 'Hi there! 👋 I am your AI support assistant. How can I help you today?' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [isHumanMode, setIsHumanMode] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading, isOpen]);

  useEffect(() => {
    if (!isHumanMode) return;
    
    // Load History
    apiClient.get(`/support/tickets/by-session/${sessionId}/messages`).then(res => {
      const history = res.data.map((m: any) => ({
        role: m.sender === 'admin' ? 'human_admin' : 'user',
        content: m.content,
        read_at: m.read_at 
      }));
      setMessages(prev => [...prev.slice(0, 2), ...history]);
    }).catch(() => {});

    // ✅ Dynamic WebSocket URL for production
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const ws = new WebSocket(`${protocol}//${host}/ws/support/${sessionId}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      if (payload.event === 'message') {
        if (payload.data.sender === 'user') return; 
        setMessages((prev) => [...prev, { role: 'human_admin', content: payload.data.content }]);
      }
      
      if (payload.event === 'messages_read') {
        setMessages((prev) => 
          prev.map(m => m.role === 'user' ? { ...m, read_at: new Date().toISOString() } : m)
        );
      }
    };

    return () => ws.close();
  }, [isHumanMode, sessionId]);

  const handleSend = async (e?: SyntheticEvent<HTMLFormElement>) => {
    e?.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
   
    if (isHumanMode) {
      setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
      try {
        await apiClient.post(`/support/tickets/by-session/${sessionId}/messages`, {
          content: userMessage,
          sender: 'user'
        });
      } catch (err: any) {
        console.error("Customer message failed:", err);
        toast.error(err.response?.data?.detail || "Failed to send message to admin.");
      }
      return;
    }

    // AI MODE
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);
    try {
      const res = await askSupport({ question: userMessage, session_id: sessionId, role: user?.role || 'guest' });
      
      // ✅ FIXED: Pass the action to the message state
      setMessages((prev) => [...prev, { 
        role: 'assistant', 
        content: res.answer, 
        sources: res.sources,
        action: res.action 
      }]);
      
      if (res.escalated) {
        setIsHumanMode(true);
      }
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Sorry, an error occurred.' }]);
    } finally {
      setLoading(false);
    }
  };

  const handleHumanHandoff = async () => {
    if (isHumanMode) return;
    setIsHumanMode(true);
    setMessages((prev) => [
      ...prev,
      { role: 'user', content: "I need to speak to a human agent." },
      { role: 'assistant', content: "I have connected you to a human agent. Please type your message below." }
    ]);
    
    await askSupport({ question: "User requested human agent", force_escalation: true, session_id: sessionId, role: user?.role || 'guest' });
  };

  return (
    <>
      <button 
        onClick={() => setIsOpen(true)} 
        className="fixed bottom-20 md:bottom-6 right-4 md:right-6 z-50 bg-primary hover:bg-primary-hover text-white p-4 rounded-full shadow-2xl transition-transform hover:scale-105 flex items-center justify-center">
       <MessageSquare className="w-6 h-6" />
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-end sm:justify-center p-0 sm:p-4 bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full sm:max-w-md h-[85vh] sm:h-150 bg-white dark:bg-zinc-950 sm:rounded-2xl shadow-2xl flex flex-col overflow-hidden animate-in slide-in-from-bottom-10 sm:slide-in-from-bottom-0 sm:zoom-in-95 duration-200">
            
            <div className="px-4 py-4 bg-primary text-white flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2">
                {isHumanMode ? <UserRound className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
                <h2 className="font-semibold text-lg">{isHumanMode ? 'Human Support' : 'AI Support'}</h2>
              </div>
              <button onClick={() => setIsOpen(false)} className="p-1 hover:bg-white/20 rounded-full transition-colors">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50 dark:bg-zinc-900/50">
              {messages.map((msg, idx) => (
                <div key={idx} className={cn("flex gap-3 max-w-[85%]", msg.role === 'user' ? "ml-auto flex-row-reverse" : "")}>
                  <div className={cn("w-8 h-8 rounded-full flex items-center justify-center shrink-0", msg.role === 'user' ? "bg-primary text-white" : msg.role === 'human_admin' ? "bg-green-500 text-white" : "bg-white dark:bg-zinc-800 text-primary shadow-sm")}>
                    {msg.role === 'user' ? <User className="w-4 h-4" /> : msg.role === 'human_admin' ? <UserRound className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                  </div>
                  <div className="space-y-2">
                    <div className={cn("px-4 py-3 rounded-2xl text-sm", msg.role === 'user' ? "bg-primary text-white rounded-tr-sm" : msg.role === 'human_admin' ? "bg-green-50 dark:bg-green-900/30 border border-green-200 text-green-900 dark:text-green-100 rounded-tl-sm" : "bg-white dark:bg-zinc-800 text-gray-900 dark:text-gray-50 rounded-tl-sm shadow-sm")}>
                      {msg.content}
                    </div>

                    {/* ✅ ADDED: AI Action Button */}
                    {msg.action && (
                      <button
                        onClick={() => {
                          setIsOpen(false);
                          navigate(msg.action!.path);
                        }}
                        className="mt-2 text-xs font-semibold bg-primary text-white px-3 py-1.5 rounded-full hover:bg-primary-hover transition-colors shadow-sm block"
                      >
                        {msg.action.label} →
                      </button>
                    )}
                    
                    {/* ✅ Read Receipts for User Messages */}
                    {msg.role === 'user' && isHumanMode && (
                      <div className="flex justify-end mt-1 pr-1">
                        {msg.read_at ? (
                          <span title="Read by Admin">
                            <CheckCheck className="w-3.5 h-3.5 text-blue-500" />
                          </span>
                        ) : (
                          <span title="Delivered">
                            <Check className="w-3.5 h-3.5 text-gray-300" />
                          </span>
                        )}
                      </div>
                    )}

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {msg.sources.map((src, i) => (
                          <span key={i} className="flex items-center gap-1 bg-gray-100 dark:bg-zinc-800/80 px-2 py-1 rounded-md text-[10px] text-gray-500 border border-gray-200 dark:border-zinc-700">
                            <BookOpen className="w-3 h-3" /> {src.title}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {loading && !isHumanMode && (
                <div className="flex gap-3 max-w-[85%]">
                  <div className="w-8 h-8 rounded-full bg-white dark:bg-zinc-800 text-primary shadow-sm flex items-center justify-center shrink-0">
                    <Bot className="w-4 h-4" />
                  </div>
                  <div className="px-4 py-3 rounded-2xl bg-white dark:bg-zinc-800 text-gray-900 dark:text-gray-50 rounded-tl-sm shadow-sm flex items-center gap-2">
                    <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
                    <span className="text-sm text-gray-500">Thinking...</span>
                  </div>
                </div>
              )}

              {messages.length === 1 && !loading && !isHumanMode && (
                <div className="flex flex-wrap gap-2 mt-4">
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion}
                      onClick={() => setInput(suggestion)}
                      className="px-3 py-1.5 bg-white dark:bg-zinc-800 border border-gray-200 dark:border-zinc-700 rounded-full text-xs text-gray-600 dark:text-gray-300 hover:border-primary hover:text-primary transition-colors"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {!isHumanMode && (
              <div className="px-4 pt-2 pb-1 bg-white dark:bg-zinc-950 border-t border-gray-100 dark:border-zinc-800">
                <button onClick={handleHumanHandoff} className="text-xs font-semibold text-primary hover:text-primary-hover flex items-center gap-1 mb-1">
                  <UserRound className="w-3 h-3" /> Talk to a Human Agent
                </button>
              </div>
            )}

            <form onSubmit={handleSend} className="p-3 pt-1 bg-white dark:bg-zinc-950 flex gap-2 shrink-0">
              <Input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question..." className="flex-1 rounded-full bg-gray-100 dark:bg-zinc-900 border-transparent focus:bg-white" disabled={loading} />
              <Button type="submit" disabled={!input.trim() || loading} className="shrink-0 rounded-full w-10 h-10 p-0">
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </Button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}