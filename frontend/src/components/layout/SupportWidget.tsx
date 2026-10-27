import { useState, useRef, useEffect, type SyntheticEvent } from 'react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { askSupport, type SupportSource } from '@/api/support';
import { Loader2, Send, Bot, User, MessageCircle, X, BookOpen } from 'lucide-react';
import { cn } from '@/lib/cn';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: SupportSource[];
}

export function SupportWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: 'Hi there! 👋 I am your AI support assistant. How can I help you today?' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading, isOpen]);

    const handleSend = async (e?: SyntheticEvent<HTMLFormElement>) => {
    e?.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    // 65-second timeout safety net
    const timeoutPromise = new Promise((_, reject) => 
      setTimeout(() => reject(new Error('Timeout')), 65000) 
    );

    try {
      const res = await Promise.race([
        askSupport({ question: userMessage }),
        timeoutPromise
      ]) as any; 

      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.answer, sources: res.sources }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, the AI is taking too long to respond. Please try again.' }
      ]);
    } finally {
      setLoading(false);
    }
  };
    
  return (
    <>
      {/* Floating Button */}
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 z-40 bg-primary hover:bg-primary-hover text-white p-4 rounded-full shadow-2xl transition-transform hover:scale-105 flex items-center justify-center"
        aria-label="Open Support Chat"
      >
        <MessageCircle className="w-6 h-6" />
      </button>

      {/* Chat Modal */}
      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-end sm:justify-center p-0 sm:p-4 bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full sm:max-w-md h-[85vh] sm:h-[600px] bg-white dark:bg-zinc-950 sm:rounded-2xl shadow-2xl flex flex-col overflow-hidden animate-in slide-in-from-bottom-10 sm:slide-in-from-bottom-0 sm:zoom-in-95 duration-200">
            
            {/* Header */}
            <div className="px-4 py-4 bg-primary text-white flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2">
                <Bot className="w-5 h-5" />
                <h2 className="font-semibold text-lg">AI Support</h2>
              </div>
              <button onClick={() => setIsOpen(false)} className="p-1 hover:bg-white/20 rounded-full transition-colors">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Chat Area */}
            <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50 dark:bg-zinc-900/50">
              {messages.map((msg, idx) => (
                <div key={idx} className={cn("flex gap-3 max-w-[85%]", msg.role === 'user' ? "ml-auto flex-row-reverse" : "")}>
                  <div className={cn("w-8 h-8 rounded-full flex items-center justify-center shrink-0", msg.role === 'user' ? "bg-primary text-white" : "bg-white dark:bg-zinc-800 text-primary shadow-sm")}>
                    {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                  </div>
                  <div className="space-y-2">
                    <div className={cn("px-4 py-3 rounded-2xl text-sm", msg.role === 'user' ? "bg-primary text-white rounded-tr-sm" : "bg-white dark:bg-zinc-800 text-gray-900 dark:text-gray-50 rounded-tl-sm shadow-sm")}>
                      {msg.content}
                    </div>
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="flex flex-wrap gap-2 text-[10px]">
                        {msg.sources.map((src, i) => (
                          <span key={i} className="flex items-center gap-1 bg-gray-100 dark:bg-zinc-800 px-2 py-1 rounded-md text-gray-500">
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
                  <div className="w-8 h-8 rounded-full bg-white dark:bg-zinc-800 text-primary flex items-center justify-center shrink-0 shadow-sm">
                    <Bot className="w-4 h-4" />
                  </div>
                  <div className="px-4 py-3 rounded-2xl bg-white dark:bg-zinc-800 rounded-tl-sm flex items-center gap-2 shadow-sm">
                    <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
                    <span className="text-sm text-gray-500">Thinking...</span>
                  </div>
                </div>
              )}
            </div>

            {/* Input Area */}
            <form onSubmit={handleSend} className="p-3 bg-white dark:bg-zinc-950 border-t border-gray-100 dark:border-zinc-800 flex gap-2 shrink-0">
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question..."
                className="flex-1 rounded-full bg-gray-100 dark:bg-zinc-900 border-transparent focus:bg-white"
                disabled={loading}
              />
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