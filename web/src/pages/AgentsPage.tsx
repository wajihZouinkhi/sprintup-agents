import { Bot, Loader2, Wrench } from "lucide-react"
import type { AgentInfo } from "@/lib/api"
import { agentColor } from "@/components/MessageBubble"

type Props = {
  agents: AgentInfo[]
  loading: boolean
  error: string | null
}

export default function AgentsPage({ agents, loading, error }: Props) {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Agents</h1>
        <p className="mt-1 text-sm text-slate-600">
          Each agent is a tool-using LangGraph node. The orchestrator decides
          which one runs based on user role and intent.
        </p>
      </header>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}

      {loading && (
        <div className="flex items-center gap-2 text-sm text-slate-500">
          <Loader2 size={14} className="animate-spin" />
          Loading agents...
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {agents.map((a) => (
          <article
            key={a.name}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm flex flex-col"
          >
            <header className="flex items-start gap-3">
              <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 text-white grid place-items-center shrink-0">
                <Bot size={16} />
              </div>
              <div className="min-w-0">
                <div className="font-mono text-sm font-semibold text-slate-900 truncate">
                  {a.name}
                </div>
                <span
                  className={
                    "mt-1 inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-medium " +
                    agentColor(a.name)
                  }
                >
                  {prettyTone(a.name)}
                </span>
              </div>
            </header>

            <p className="mt-3 text-sm text-slate-700">{a.description}</p>

            {a.tools.length > 0 ? (
              <div className="mt-4">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 mb-1.5">
                  <Wrench size={12} />
                  Tools ({a.tools.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {a.tools.map((t) => (
                    <code
                      key={t}
                      className="inline-flex items-center rounded-md bg-slate-100 border border-slate-200 px-1.5 py-0.5 text-[11px] font-mono text-slate-700"
                    >
                      {t}
                    </code>
                  ))}
                </div>
              </div>
            ) : (
              <div className="mt-4 text-xs text-slate-400">
                No domain tools — routes only.
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  )
}

function prettyTone(name: string): string {
  switch (name) {
    case "activity_agent":
      return "generative"
    case "activity_mcp_agent":
      return "curriculum-aware"
    case "teacher_agent":
      return "review & feedback"
    case "student_agent":
      return "tutoring"
    case "admin_agent":
      return "analytics"
    case "orchestrator":
      return "router"
    case "reply":
      return "small-talk"
    default:
      return "agent"
  }
}
