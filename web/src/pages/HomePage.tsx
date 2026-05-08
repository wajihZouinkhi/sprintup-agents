import { Link } from "react-router-dom"
import {
  ArrowRight,
  Bot,
  Cpu,
  Library,
  MessagesSquare,
  Network,
  ServerCog,
  Sparkles,
  Users,
} from "lucide-react"
import { API_URL, type AgentInfo, type Health } from "@/lib/api"

type Props = {
  health: Health | null
  agents: AgentInfo[]
}

export default function HomePage({ health, agents }: Props) {
  const liveModels = health
    ? Array.from(new Set(Object.values(health.models)))
    : []
  return (
    <div className="space-y-10">
      <Hero />
      <Stats health={health} agents={agents} />
      <Features />
      <AgentsTeaser agents={agents} />
      <ApiPanel models={liveModels} />
    </div>
  )
}

function Hero() {
  return (
    <section className="rounded-3xl border border-slate-200 bg-gradient-to-br from-white via-violet-50 to-sky-50 p-8 sm:p-12 shadow-sm overflow-hidden relative">
      <div className="absolute -top-12 -right-12 h-48 w-48 rounded-full bg-gradient-to-br from-violet-300 to-sky-300 opacity-30 blur-3xl" />
      <div className="relative">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-white border border-slate-200 px-3 py-1 text-xs font-medium text-slate-600 shadow-sm">
          <Sparkles size={12} className="text-violet-500" />
          Multi-agent platform · LangGraph · MCP
        </div>
        <h1 className="mt-4 text-3xl sm:text-4xl font-bold tracking-tight text-slate-900">
          Six specialised agents,
          <br className="hidden sm:block" />
          one orchestrator.
        </h1>
        <p className="mt-3 max-w-2xl text-slate-600">
          SprintUp routes each message to the right agent — activity generation,
          curriculum-aware authoring, teacher review, student tutoring, or admin
          analytics. Built on LangGraph with three MCP servers backing the
          domain.
        </p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Link
            to="/chat"
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white px-4 py-2.5 text-sm font-medium shadow-sm transition"
          >
            <MessagesSquare size={15} />
            Try the chat
            <ArrowRight size={14} />
          </Link>
          <Link
            to="/agents"
            className="inline-flex items-center gap-1.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-800 px-4 py-2.5 text-sm font-medium transition"
          >
            <Users size={15} />
            See the agents
          </Link>
          <Link
            to="/library"
            className="inline-flex items-center gap-1.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-800 px-4 py-2.5 text-sm font-medium transition"
          >
            <Library size={15} />
            Browse library
          </Link>
        </div>
      </div>
    </section>
  )
}

function Stats({ health, agents }: { health: Health | null; agents: AgentInfo[] }) {
  const cards = [
    {
      label: "Specialist agents",
      value: agents.length || (health?.agents ?? "—"),
      icon: Bot,
      tone: "from-violet-500 to-fuchsia-500",
    },
    {
      label: "MCP servers",
      value: 3,
      icon: ServerCog,
      tone: "from-sky-500 to-cyan-500",
    },
    {
      label: "Routing graph",
      value: "LangGraph",
      icon: Network,
      tone: "from-emerald-500 to-teal-500",
    },
    {
      label: "LLM model",
      value:
        health && Object.values(health.models).length > 0
          ? Array.from(new Set(Object.values(health.models)))[0]
          : "—",
      icon: Cpu,
      tone: "from-amber-500 to-orange-500",
    },
  ]
  return (
    <section className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {cards.map((c) => {
        const Icon = c.icon
        return (
          <div
            key={c.label}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <div className="flex items-center gap-2 text-slate-500 text-xs font-medium">
              <span
                className={`h-6 w-6 rounded-md bg-gradient-to-br ${c.tone} grid place-items-center text-white`}
              >
                <Icon size={13} />
              </span>
              {c.label}
            </div>
            <div className="mt-1 text-xl font-semibold text-slate-900 truncate">
              {c.value}
            </div>
          </div>
        )
      })}
    </section>
  )
}

function Features() {
  const items = [
    {
      title: "Smart routing",
      body: "An orchestrator inspects every message and picks the right specialist (activity, teacher, student, admin) with a hop cap to avoid loops.",
      icon: Network,
    },
    {
      title: "MCP-aware tools",
      body: "Three MCP servers — curriculum, student-data, analytics — expose typed tools that agents can call to read/write the domain.",
      icon: ServerCog,
    },
    {
      title: "Streaming + observability",
      body: "Token-by-token responses through SSE plus an agent_runs table that records every routing decision for replay.",
      icon: Sparkles,
    },
  ]
  return (
    <section>
      <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-3">
        Why SprintUp
      </h2>
      <div className="grid sm:grid-cols-3 gap-3">
        {items.map((it) => {
          const Icon = it.icon
          return (
            <div
              key={it.title}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 text-white grid place-items-center mb-3">
                <Icon size={16} />
              </div>
              <div className="font-semibold text-slate-900">{it.title}</div>
              <p className="mt-1 text-sm text-slate-600">{it.body}</p>
            </div>
          )
        })}
      </div>
    </section>
  )
}

function AgentsTeaser({ agents }: { agents: AgentInfo[] }) {
  if (agents.length === 0) return null
  return (
    <section>
      <div className="flex items-end justify-between mb-3">
        <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide">
          Meet the agents
        </h2>
        <Link
          to="/agents"
          className="text-xs font-medium text-violet-700 hover:text-violet-900 inline-flex items-center gap-1"
        >
          See all
          <ArrowRight size={12} />
        </Link>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {agents.slice(0, 6).map((a) => (
          <div
            key={a.name}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <div className="font-mono text-sm font-semibold text-slate-900">
              {a.name}
            </div>
            <p className="mt-1 text-xs text-slate-600 line-clamp-3">
              {a.description}
            </p>
            <div className="mt-2 text-[10px] text-slate-400">
              {a.tools.length} tool{a.tools.length === 1 ? "" : "s"}
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}

function ApiPanel({ models }: { models: string[] }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-slate-900 text-slate-100 p-5 shadow-sm">
      <div className="flex items-center gap-2 mb-2 text-xs uppercase tracking-wide text-slate-400">
        <ServerCog size={13} />
        API
      </div>
      <code className="block break-all text-xs sm:text-sm text-emerald-300">
        {API_URL || "(VITE_API_URL not set)"}
      </code>
      {models.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {models.map((m) => (
            <span
              key={m}
              className="inline-flex items-center rounded-md bg-slate-800 border border-slate-700 px-2 py-0.5 text-[11px] font-mono text-slate-200"
            >
              {m}
            </span>
          ))}
        </div>
      )}
    </section>
  )
}
