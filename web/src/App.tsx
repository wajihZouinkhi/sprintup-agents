import { useEffect, useRef, useState } from "react"
import {
  Bot,
  GraduationCap,
  ServerCog,
  Send,
  ShieldCheck,
  Sparkles,
  User,
  Loader2,
} from "lucide-react"
import "./App.css"

const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "")

type Role = "student" | "teacher" | "admin"

type Message = {
  id: string
  side: "user" | "assistant"
  text: string
  agent?: string
  decision?: { action?: string; reason?: string } | null
  ts: number
}

type Health = {
  status: string
  agents: number
  openai_configured: boolean
  models: Record<string, string>
}

const ROLES: { value: Role; label: string; icon: typeof User }[] = [
  { value: "student", label: "Student", icon: GraduationCap },
  { value: "teacher", label: "Teacher", icon: User },
  { value: "admin", label: "Admin", icon: ShieldCheck },
]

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

function shortId(): string {
  return Math.random().toString(36).slice(2, 9)
}

function agentColor(agent?: string): string {
  switch (agent) {
    case "activity_agent":
      return "bg-violet-100 text-violet-800 border-violet-200"
    case "activity_mcp_agent":
      return "bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200"
    case "teacher_agent":
      return "bg-emerald-100 text-emerald-800 border-emerald-200"
    case "student_agent":
      return "bg-sky-100 text-sky-800 border-sky-200"
    case "admin_agent":
      return "bg-amber-100 text-amber-800 border-amber-200"
    case "reply":
      return "bg-zinc-100 text-zinc-700 border-zinc-200"
    default:
      return "bg-zinc-100 text-zinc-700 border-zinc-200"
  }
}

function App() {
  const [role, setRole] = useState<Role>("teacher")
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!API_URL) {
      setHealthError("VITE_API_URL is not configured")
      return
    }
    fetch(`${API_URL}/health`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status}`))))
      .then((d: Health) => setHealth(d))
      .catch((e) => setHealthError(String(e)))
  }, [])

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    })
  }, [messages, loading])

  async function send(prompt?: string) {
    const text = (prompt ?? input).trim()
    if (!text || loading) return

    const userMsg: Message = {
      id: shortId(),
      side: "user",
      text,
      ts: Date.now(),
    }
    setMessages((prev) => [...prev, userMsg])
    setInput("")
    setLoading(true)

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          user_role: role,
          session_id: sessionId,
        }),
      })
      if (!res.ok) {
        const detail = await res.text()
        throw new Error(`HTTP ${res.status}: ${detail.slice(0, 200)}`)
      }
      const data = await res.json()
      setSessionId(data.session_id ?? sessionId)
      const assistantMsg: Message = {
        id: shortId(),
        side: "assistant",
        text: data.response ?? "(empty response)",
        agent: data.agent_used,
        decision: data.decision ?? null,
        ts: Date.now(),
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      const msg: Message = {
        id: shortId(),
        side: "assistant",
        text: `**Error:** ${(err as Error).message}`,
        agent: "error",
        ts: Date.now(),
      }
      setMessages((prev) => [...prev, msg])
    } finally {
      setLoading(false)
    }
  }

  function newSession() {
    setSessionId(null)
    setMessages([])
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-violet-50 to-sky-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white/70 backdrop-blur sticky top-0 z-10">
        <div className="mx-auto max-w-5xl px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 grid place-items-center text-white shadow-sm">
              <Sparkles size={18} />
            </div>
            <div>
              <div className="font-semibold leading-tight">SprintUp Agents</div>
              <div className="text-xs text-slate-500 leading-tight">
                Multi-agent backend playground
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <HealthBadge health={health} error={healthError} />
            <button
              onClick={newSession}
              className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-slate-700 hover:bg-slate-50 transition"
            >
              New session
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-6 grid lg:grid-cols-[260px_1fr] gap-6">
        <aside className="space-y-4">
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-700 mb-3">
              I am a...
            </h2>
            <div className="grid grid-cols-3 gap-2 lg:grid-cols-1">
              {ROLES.map((r) => {
                const active = role === r.value
                const Icon = r.icon
                return (
                  <button
                    key={r.value}
                    onClick={() => setRole(r.value)}
                    className={
                      "flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition " +
                      (active
                        ? "border-violet-500 bg-violet-50 text-violet-900 shadow-sm"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50")
                    }
                  >
                    <Icon size={16} />
                    {r.label}
                  </button>
                )
              })}
            </div>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-700 mb-2">
              Try it
            </h2>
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

          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm text-xs text-slate-500">
            <div className="flex items-center gap-2 mb-2 text-slate-700">
              <ServerCog size={14} />
              <span className="font-semibold">API</span>
            </div>
            <code className="break-all text-[11px] text-slate-600">
              {API_URL || "(unset)"}
            </code>
            {sessionId && (
              <div className="mt-3">
                <div className="font-semibold text-slate-700">Session</div>
                <code className="text-[11px] text-slate-600">{sessionId}</code>
              </div>
            )}
          </section>
        </aside>

        <section className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden min-h-[70vh]">
          <div
            ref={scrollRef}
            className="flex-1 overflow-y-auto px-4 py-6 space-y-4"
          >
            {messages.length === 0 && <EmptyState role={role} />}
            {messages.map((m) => (
              <MessageBubble key={m.id} m={m} />
            ))}
            {loading && (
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
            loading={loading}
            disabled={!API_URL}
          />
        </section>
      </main>

      <footer className="text-center text-xs text-slate-400 py-6">
        SprintUp · multi-agent demo
      </footer>
    </div>
  )
}

function HealthBadge({
  health,
  error,
}: {
  health: Health | null
  error: string | null
}) {
  if (error) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-red-100 text-red-700 px-2.5 py-1 border border-red-200">
        <span className="h-1.5 w-1.5 rounded-full bg-red-500" />
        offline
      </span>
    )
  }
  if (!health) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-zinc-100 text-zinc-600 px-2.5 py-1 border border-zinc-200">
        <span className="h-1.5 w-1.5 rounded-full bg-zinc-400 animate-pulse" />
        checking...
      </span>
    )
  }
  const ok = health.status === "ok" && health.openai_configured
  return (
    <span
      className={
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 border " +
        (ok
          ? "bg-emerald-100 text-emerald-700 border-emerald-200"
          : "bg-amber-100 text-amber-700 border-amber-200")
      }
      title={`models: ${Object.values(health.models).join(", ")}`}
    >
      <span
        className={
          "h-1.5 w-1.5 rounded-full " +
          (ok ? "bg-emerald-500" : "bg-amber-500")
        }
      />
      {ok ? "live" : "no LLM key"}
    </span>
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
        Currently chatting as <span className="font-medium">{role}</span> · try a quick prompt on the left.
      </div>
    </div>
  )
}

function MessageBubble({ m }: { m: Message }) {
  if (m.side === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl rounded-br-md bg-slate-900 text-white px-4 py-2.5 text-sm whitespace-pre-wrap shadow-sm">
          {m.text}
        </div>
      </div>
    )
  }
  const isError = m.agent === "error"
  return (
    <div className="flex gap-3">
      <div
        className={
          "h-8 w-8 shrink-0 rounded-full grid place-items-center " +
          (isError
            ? "bg-red-100 text-red-700"
            : "bg-gradient-to-br from-violet-500 to-sky-500 text-white")
        }
      >
        <Bot size={16} />
      </div>
      <div className="flex-1 min-w-0">
        {!isError && m.agent && (
          <span
            className={
              "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium mb-1.5 " +
              agentColor(m.agent)
            }
            title={m.decision?.reason ?? ""}
          >
            {m.agent}
          </span>
        )}
        <div
          className={
            "rounded-2xl rounded-tl-md px-4 py-2.5 text-sm whitespace-pre-wrap break-words " +
            (isError
              ? "bg-red-50 border border-red-200 text-red-900"
              : "bg-slate-50 border border-slate-200 text-slate-800")
          }
        >
          {m.text}
        </div>
      </div>
    </div>
  )
}

function Composer({
  value,
  onChange,
  onSend,
  loading,
  disabled,
}: {
  value: string
  onChange: (v: string) => void
  onSend: () => void
  loading: boolean
  disabled: boolean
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
          placeholder={
            disabled
              ? "Set VITE_API_URL to enable chat"
              : "Type a message... (Shift+Enter for newline)"
          }
          rows={2}
          disabled={disabled || loading}
          className="flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:border-violet-400 focus:outline-none focus:ring-2 focus:ring-violet-200 px-3 py-2 text-sm disabled:opacity-50"
        />
        <button
          onClick={onSend}
          disabled={disabled || loading || !value.trim()}
          className="h-10 rounded-xl bg-slate-900 hover:bg-slate-800 text-white px-4 inline-flex items-center gap-2 text-sm font-medium disabled:opacity-40 transition shadow-sm"
        >
          {loading ? (
            <Loader2 size={14} className="animate-spin" />
          ) : (
            <Send size={14} />
          )}
          Send
        </button>
      </div>
    </div>
  )
}

export default App
