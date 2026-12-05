'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { clearChat, streamChat, type Source } from '@/lib/api';

type Message = {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  question?: string;
  standalone?: string;
  sources?: Source[];
  grounded?: boolean;
  streaming?: boolean;
  failed?: boolean;
};

type Props = { selectedVideoIds: string[]; hasVideos: boolean };

const EXAMPLES = [
  'Who is the creator of this video?',
  'What are the main points of the video?',
  'How many views and likes does it have?',
];

function newSessionId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return crypto.randomUUID();
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}

// Turns "[S1]" in the answer into a clickable chip once the sources have arrived.
function renderAnswer(text: string, sources?: Source[]) {
  return text.split(/(\[S\d+\])/g).map((part, i) => {
    const match = part.match(/^\[(S\d+)\]$/);
    if (!match) return <span key={i}>{part}</span>;

    const source = sources?.find((s) => s.label === match[1]);
    const chip =
      'mx-0.5 inline-block rounded bg-indigo-100 px-1 text-xs font-semibold text-indigo-700';
    if (!source) return <span key={i} className={chip}>{match[1]}</span>;

    return (
      <a
        key={i}
        href={source.link}
        target="_blank"
        rel="noreferrer"
        className={`${chip} hover:bg-indigo-200`}
        title={source.type === 'transcript' ? `Transcript at ${source.timestamp}` : 'Video metadata'}
      >
        {match[1]}
      </a>
    );
  });
}

export default function ChatWindow({ selectedVideoIds, hasVideos }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const sessionId = useRef('');
  const nextId = useRef(1);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    sessionId.current = newSessionId();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function ask(raw: string) {
    const question = raw.trim();
    if (!question || busy) return;

    const userId = nextId.current++;
    const botId = nextId.current++;
    setMessages((prev) => [
      ...prev,
      { id: userId, role: 'user', text: question },
      { id: botId, role: 'assistant', text: '', question, streaming: true },
    ]);
    setInput('');
    setBusy(true);

    const patch = (changes: Partial<Message>) =>
      setMessages((prev) => prev.map((m) => (m.id === botId ? { ...m, ...changes } : m)));

    try {
      let text = '';
      for await (const event of streamChat({
        sessionId: sessionId.current,
        question,
        videoIds: selectedVideoIds,
      })) {
        if (event.type === 'meta') {
          patch({ standalone: event.standalone_question });
        } else if (event.type === 'token') {
          text += event.text;
          patch({ text });
        } else if (event.type === 'sources') {
          patch({ sources: event.sources, grounded: event.grounded });
        } else if (event.type === 'error') {
          patch({ text: event.message, failed: true });
        }
      }
      patch({ streaming: false });
    } catch (err) {
      patch({
        text: err instanceof Error ? err.message : 'Something went wrong. Please try again.',
        failed: true,
        streaming: false,
      });
    } finally {
      setBusy(false);
    }
  }

  async function newChat() {
    await clearChat(sessionId.current).catch(() => undefined);
    sessionId.current = newSessionId();
    setMessages([]);
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    ask(input);
  }

  const scope =
    selectedVideoIds.length === 0
      ? 'Searching all your videos'
      : `Searching ${selectedVideoIds.length} selected video${selectedVideoIds.length > 1 ? 's' : ''}`;

  return (
    <div className="flex h-[75vh] flex-col">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2">
        <span className="text-xs text-slate-500">{scope}</span>
        <button
          onClick={newChat}
          disabled={messages.length === 0 || busy}
          className="text-xs text-slate-500 hover:text-indigo-700 disabled:opacity-40"
        >
          New chat
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <div className="space-y-3 text-sm text-slate-600">
            <p>
              {hasVideos
                ? 'Ask anything about your videos. Try one of these:'
                : 'Add a video on the left to start chatting.'}
            </p>
            {hasVideos &&
              EXAMPLES.map((example) => (
                <button
                  key={example}
                  onClick={() => ask(example)}
                  className="block w-full rounded-lg border border-slate-200 px-3 py-2 text-left hover:border-indigo-400 hover:bg-indigo-50"
                >
                  {example}
                </button>
              ))}
          </div>
        )}

        {messages.map((m) =>
          m.role === 'user' ? (
            <div key={m.id} className="flex justify-end">
              <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2 text-sm text-white">
                {m.text}
              </p>
            </div>
          ) : (
            <div key={m.id} className="max-w-[90%] space-y-2">
              <div
                className={`whitespace-pre-wrap rounded-2xl rounded-bl-sm px-4 py-2 text-sm ${
                  m.failed ? 'bg-red-50 text-red-700' : 'bg-slate-100 text-slate-900'
                }`}
              >
                {m.text ? renderAnswer(m.text, m.sources) : m.streaming ? 'Thinking...' : ''}
                {m.streaming && m.text && <span className="ml-0.5 animate-pulse">|</span>}
              </div>

              {m.standalone && m.question && m.standalone !== m.question && (
                <p className="text-xs text-slate-400">Searched for: {m.standalone}</p>
              )}

              {m.grounded === false && (
                <p className="text-xs text-amber-700">
                  This answer cites no source, so treat it with caution.
                </p>
              )}

              {m.sources && m.sources.length > 0 && (
                <details className="text-xs text-slate-600">
                  <summary className="cursor-pointer select-none text-slate-500">
                    {m.sources.length} source{m.sources.length > 1 ? 's' : ''}
                  </summary>
                  <ul className="mt-1 space-y-2">
                    {m.sources.map((s) => (
                      <li key={s.label} className="rounded-lg border border-slate-200 bg-white p-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-indigo-100 px-1 font-semibold text-indigo-700">
                            {s.label}
                          </span>
                          <span className="font-medium uppercase tracking-wide text-slate-500">
                            {s.type}
                          </span>
                          <a
                            href={s.link}
                            target="_blank"
                            rel="noreferrer"
                            className="truncate text-indigo-700 hover:underline"
                          >
                            {s.title}
                            {s.timestamp ? ` at ${s.timestamp}` : ''}
                          </a>
                        </div>
                        <p className="mt-1 line-clamp-2 text-slate-500">{s.snippet}</p>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          ),
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2 border-t border-slate-200 p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={hasVideos ? 'Ask a question about the video...' : 'Add a video first'}
          disabled={!hasVideos || busy}
          maxLength={1000}
          className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-indigo-500 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={!hasVideos || busy || !input.trim()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}