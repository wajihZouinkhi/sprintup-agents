import { useEffect, useRef, useState } from "react"
import {
  Loader2,
  RotateCcw,
  Send,
  Sparkles,
  Square,
  Zap,
  ZapOff,
} from "lucide-react"
import {
  api,
  streamChat,
  type Decision,
  type Role,
} from "@/lib/api"
import { useUser } from "@/hooks/useUser"
import MessageBubble, { type Message } from "@/components/MessageBubble"

const QUICK_PROMPTS: Record<Role, string[]> = {
  student: [
    "Explain fractions in simple terms",
    "Give me a practice quiz on photosynthesis",
    "I'm stuck on long division — can you walk me through it?",
  ],
  teacher: [
    "Generate 2 grade-6 fraction exercises, difficulty 3",
    "Draft feedback for a student who confused mean and median",
    "Make a 30-min lesson plan on the water cycle",
  ],
  admin: [
    "Show enrollment numbers per grade",
    "Which units have low completion rates?",
    "List the top 5 most-used activities this term",
  ],
}

const ROLES: { value: Role; label: string }[] = [
  { value: "student", label: "Student" },
  { value: "teacher", label: "Teacher" },
  { value: "admin", label: "Admin" },
]

function shortId(): string {
  return Math.random().toString(36).slice(2, 9)
}

export default function ChatPage() {
  const { user, setRole } = useUser()
  const role: Role = user?.role ?? "student"
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [streaming, setStreaming] = useState(true)
  const scrollRef = useRef<HTMLDivElement>(null)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    })
  }, [messages, loading])

  async function send(prompt?: string) {
    const text = (prompt ?? input).trim()
    if (!text || loading) return
    const userMsg: Message = { id: shortId(), side: "user", text, ts: Date.now() }
    setMessages((prev) => [...prev, userMsg])
    setInput("")
    setLoading(true)

    if (streaming) {
      await sendStreaming(text)
    } else {
      await sendBlocking(text)
    }
    setLoading(false)
  }

  async function sendBlocking(text: string) {
    try {
      const data = await api.chat({
        message: text,
        user_role: role,
        session_id: sessionId,
      })
      setSessionId(data.session_id ?? sessionId)
      const m: Message = {
        id: shortId(),
        side: "assistant",
        text: data.response ?? "(empty response)",
        agent: data.agent_used,
        decision: data.decision,
        ts: Date.now(),
      }
      setMessages((prev) => [...prev, m])
    } catch (err) {
      pushError((err as Error).message)
    }
  }

  async function sendStreaming(text: string) {
    const assistantId = shortId()
    let agent: string | undefined
    let decision: Decision = null
    setMessages((prev) => [
      ...prev,
      {
        id: assistantId,
        side: "assistant",
        text: "",
        agent: undefined,
        decision: null,
        ts: Date.now(),
        streaming: true,
      },
    ])
    const abort = new AbortController()
    abortRef.current = abort
    await streamChat(
      { message: text, user_role: role, session_id: sessionId },
      {
        onText: (delta) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, text: m.text + delta } : m,
            ),
          )
        },
        onAgent: (info) => {
          if (info.current_agent) {
            agent = info.current_agent
            decision = info.decision ?? decision
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId ? { ...m, agent, decision } : m,
              ),
            )
          }
        },
        onFinish: () => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, streaming: false } : m,
            ),
          )
        },
        onError: (err) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId
                ? {
                    ...m,
                    streaming: false,
                    agent: "error",
                    text: `**Error:** ${err.message}`,
                  }
                : m,
            ),
          )
        },
        signal: abort.signal,
      },
    )
    abortRef.current = null
  }

  function pushError(detail: string) {
    setMessages((prev) => [
      ...prev,
      {
        id: shortId(),
        side: "assistant",
        text: `**Error:** ${detail}`,
        agent: "error",
        ts: Date.now(),
      },
    ])
  }

  function newSession() {
    abortRef.current?.abort()
    setSessionId(null)
    setMessages([])
  }

  function stopStream() {
    abortRef.current?.abort()
    abortRef.current = null
    setLoading(false)
    setMessages((prev) =>
      prev.map((m) => (m.streaming ? { ...m, streaming: false } : m)),
    )
  }

  return (
    <div className="grid lg:grid-cols-[260px_1fr] gap-4 min-h-[calc(100vh-180px)]">
      <aside className="space-y-4">
        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-700 mb-2">Active role</h2>
          <div className="grid grid-cols-3 lg:grid-cols-1 gap-2">
            {ROLES.map((r) => {
              const active = role === r.value
              return (
                <button
                  key={r.value}
                  onClick={() => setRole(r.value)}
                  disabled={!user}
                  className={
                    "rounded-lg border px-3 py-2 text-sm transition disabled:opacity-50 " +
                    (active
                      ? "border-violet-500 bg-violet-50 text-violet-900 shadow-sm"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50")
                  }
                >
                  {r.label}
                </button>
              )
            })}
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Override your active role just for the chat.
          </p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-700 mb-2">Try it</h2>
          <div className="space-y-2">
            {QUICK_PROMPTS[role].map((p) => (
              <button
                key={p}
                onClick={() => send(p)}
                disabled={loading}
                className="w-full text-left text-sm rounded-lg border border-dashed border-slate-300 bg-slate-50 hover:bg-slate-100 disabled:opacity-50 px-3 py-2 transition"
              >
                {p}
              </button>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-700 mb-2">Session</h2>
          <div className="flex items-center justify-between gap-2 text-xs text-slate-600">
            <code className="truncate">{sessionId ?? "(not started)"}</code>
            <button
              onClick={newSession}
              title="New session"
              className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 transition shrink-0"
            >
              <RotateCcw size={13} />
            </button>
          </div>
          <button
            onClick={() => setStreaming((s) => !s)}
            className={
              "mt-3 w-full inline-flex items-center justify-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition " +
              (streaming
                ? "border-violet-200 bg-violet-50 text-violet-900"
                : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50")
            }
          >
            {streaming ? <Zap size={12} /> : <ZapOff size={12} />}
            Streaming: {streaming ? "on" : "off"}
          </button>
        </section>
      </aside>

      <section className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
          {messages.length === 0 && <EmptyState role={role} />}
          {messages.map((m) => (
            <MessageBubble key={m.id} m={m} />
          ))}
          {loading && messages.every((m) => !m.streaming) && (
            <div className="flex items-center gap-2 text-slate-500 text-sm">
              <Loader2 size={14} className="animate-spin" />
              Thinking...
            </div>
          )}
        </div>

        <Composer
          value={input}
          onChange={setInput}
          onSend={() => send()}
          onStop={stopStream}
          loading={loading}
          streaming={streaming}
        />
      </section>
    </div>
  )
}

function EmptyState({ role }: { role: Role }) {
  return (
    <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 py-16">
      <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-violet-500 to-sky-500 grid place-items-center text-white mb-4 shadow">
        <Sparkles size={22} />
      </div>
      <div className="text-base font-medium text-slate-700">
        Ask anything. The orchestrator routes to the right agent.
      </div>
      <div className="text-sm mt-1">
        Currently chatting as <span className="font-medium">{role}</span> · try a
        quick prompt on the left.
      </div>
    </div>
  )
}

function Composer({
  value,
  onChange,
  onSend,
  onStop,
  loading,
  streaming,
}: {
  value: string
  onChange: (v: string) => void
  onSend: () => void
  onStop: () => void
  loading: boolean
  streaming: boolean
}) {
  return (
    <div className="border-t border-slate-200 bg-white p-3">
      <div className="flex items-end gap-2">
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault()
              onSend()
            }
          }}
          placeholder="Type a message... (Shift+Enter for newline)"
          rows={2}
          disabled={loading}
          className="flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:border-violet-400 focus:outline-none focus:ring-2 focus:ring-violet-200 px-3 py-2 text-sm disabled:opacity-50"
        />
        {loading && streaming ? (
          <button
            onClick={onStop}
            className="h-10 rounded-xl bg-red-600 hover:bg-red-700 text-white px-4 inline-flex items-center gap-2 text-sm font-medium transition shadow-sm"
          >
            <Square size={14} />
            Stop
          </button>
        ) : (
          <button
            onClick={onSend}
            disabled={loading || !value.trim()}
            className="h-10 rounded-xl bg-slate-900 hover:bg-slate-800 text-white px-4 inline-flex items-center gap-2 text-sm font-medium disabled:opacity-40 transition shadow-sm"
          >
            {loading ? (
              <Loader2 size={14} className="animate-spin" />
            ) : (
              <Send size={14} />
            )}
            Send
          </button>
        )}
      </div>
    </div>
  )
}
