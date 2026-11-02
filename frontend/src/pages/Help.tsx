import { useState, useRef, useEffect } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { askSupport, type SupportSource } from '@/api/support';
import { Loader2, Send, Bot, User, BookOpen } from 'lucide-react';
import { cn } from '@/lib/cn';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: SupportSource[];
}

export function Help() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: 'Hello! I am your AI support assistant. How can I help you today?' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // ← ADDED: stable per-conversation session id, persisted across reloads
  const [sessionId] = useState<string>(() => {
    let id = localStorage.getItem('support_session_id');
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem('support_session_id', id);
    }
    return id;
  });

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  const handleSend = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    try {
      const res = await askSupport({ question: userMessage, session_id: sessionId });
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.answer, sources: res.sources }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, I am having trouble connecting right now. Please try again or contact support on WhatsApp.' }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 h-[calc(100vh-64px)] flex flex-col">
      <div className="mb-6">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Bot className="w-6 h-6 text-primary" /> AI Support Assistant
        </h1>
        <p className="text-sm text-gray-500">Ask anything about orders, payments, or becoming a rider.</p>
      </div>

      <Card className="flex-1 flex flex-col p-0 overflow-hidden">
        {/* Chat Area */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((msg, idx) => (
            <div key={idx} className={cn("flex gap-3 max-w-[85%]", msg.role === 'user' ? "ml-auto flex-row-reverse" : "")}>
              {/* Avatar */}
              <div className={cn("w-8 h-8 rounded-full flex items-center justify-center shrink-0", msg.role === 'user' ? "bg-primary text-white" : "bg-gray-100 text-primary")}>
                {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              {/* Message Bubble */}
              <div className="space-y-2">
                <div className={cn("px-4 py-3 rounded-2xl text-sm", msg.role === 'user' ? "bg-primary text-white rounded-tr-sm" : "bg-gray-100 dark:bg-zinc-800 text-gray-900 dark:text-gray-50 rounded-tl-sm")}>
                  {msg.content}
                </div>

                {/* Sources (Only for AI answers) */}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="flex flex-wrap gap-2 text-xs">
                    {msg.sources.map((src, i) => (
                      <span key={i} className="flex items-center gap-1 bg-gray-50 dark:bg-zinc-900 border border-gray-200 dark:border-zinc-700 px-2 py-1 rounded-md text-gray-500">
                        <BookOpen className="w-3 h-3" /> {src.title}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex gap-3 max-w-[85%]">
              <div className="w-8 h-8 rounded-full bg-gray-100 text-primary flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="px-4 py-3 rounded-2xl bg-gray-100 dark:bg-zinc-800 rounded-tl-sm flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
                <span className="text-sm text-gray-500">Thinking...</span>
              </div>
            </div>
          )}
        </div>

        {/* Input Area */}
        <form onSubmit={handleSend} className="p-4 border-t border-gray-100 dark:border-zinc-800 bg-white dark:bg-zinc-950 flex gap-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="e.g., How do I withdraw my earnings?"
            className="flex-1"
            disabled={loading}
          />
          <Button type="submit" disabled={!input.trim() || loading} className="shrink-0">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          </Button>
        </form>
      </Card>
    </div>
  );
}