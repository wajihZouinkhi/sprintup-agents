import { NavLink, useLocation } from "react-router-dom"
import {
  GraduationCap,
  Library,
  LogOut,
  MessagesSquare,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  Users,
} from "lucide-react"
import type { Health } from "@/lib/api"
import type { User } from "@/hooks/useUser"

type Props = {
  user: User | null
  health: Health | null
  healthError: string | null
  onSignOut: () => void
}

const NAV = [
  { to: "/", label: "Home", icon: Sparkles, end: true },
  { to: "/chat", label: "Chat", icon: MessagesSquare, end: false },
  { to: "/agents", label: "Agents", icon: Users, end: false },
  { to: "/library", label: "Library", icon: Library, end: false },
]

export default function Navbar({ user, health, healthError, onSignOut }: Props) {
  const loc = useLocation()
  return (
    <header className="border-b border-slate-200 bg-white/70 backdrop-blur sticky top-0 z-20">
      <div className="mx-auto max-w-6xl px-4 py-3 flex items-center gap-4">
        <NavLink to="/" className="flex items-center gap-2 shrink-0">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 grid place-items-center text-white shadow-sm">
            <Sparkles size={18} />
          </div>
          <div className="hidden sm:block">
            <div className="font-semibold leading-tight">SprintUp Agents</div>
            <div className="text-xs text-slate-500 leading-tight">
              Multi-agent platform
            </div>
          </div>
        </NavLink>

        <nav className="flex items-center gap-1 ml-2 overflow-x-auto">
          {NAV.map((item) => {
            const Icon = item.icon
            const isActive =
              item.end ? loc.pathname === item.to : loc.pathname.startsWith(item.to)
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={
                  "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition " +
                  (isActive
                    ? "bg-violet-100 text-violet-900"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900")
                }
              >
                <Icon size={15} />
                <span className="hidden sm:inline">{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="ml-auto flex items-center gap-2 text-xs">
          <HealthPill health={health} error={healthError} />
          {user ? (
            <UserChip user={user} onSignOut={onSignOut} />
          ) : null}
        </div>
      </div>
    </header>
  )
}

function HealthPill({ health, error }: { health: Health | null; error: string | null }) {
  if (error) {
    return (
      <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-red-100 text-red-700 px-2.5 py-1 border border-red-200">
        <span className="h-1.5 w-1.5 rounded-full bg-red-500" />
        offline
      </span>
    )
  }
  if (!health) {
    return (
      <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-zinc-100 text-zinc-600 px-2.5 py-1 border border-zinc-200">
        <span className="h-1.5 w-1.5 rounded-full bg-zinc-400 animate-pulse" />
        checking...
      </span>
    )
  }
  const ok = health.status === "ok" && health.openai_configured !== false
  return (
    <span
      className={
        "hidden sm:inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 border " +
        (ok
          ? "bg-emerald-100 text-emerald-700 border-emerald-200"
          : "bg-amber-100 text-amber-700 border-amber-200")
      }
      title={`models: ${Object.values(health.models).join(", ")}`}
    >
      <span
        className={
          "h-1.5 w-1.5 rounded-full " + (ok ? "bg-emerald-500" : "bg-amber-500")
        }
      />
      {ok ? "live" : "no LLM key"}
    </span>
  )
}

function UserChip({ user, onSignOut }: { user: User; onSignOut: () => void }) {
  const Icon =
    user.role === "teacher"
      ? UserIcon
      : user.role === "admin"
        ? ShieldCheck
        : GraduationCap
  const tone =
    user.role === "teacher"
      ? "bg-emerald-100 text-emerald-800 border-emerald-200"
      : user.role === "admin"
        ? "bg-amber-100 text-amber-800 border-amber-200"
        : "bg-sky-100 text-sky-800 border-sky-200"
  return (
    <div className="flex items-center gap-1.5">
      <span
        className={
          "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 " + tone
        }
        title={`Signed in as ${user.role}`}
      >
        <Icon size={13} />
        <span className="font-medium">{user.name}</span>
        <span className="text-[10px] uppercase tracking-wide opacity-70">
          {user.role}
        </span>
      </span>
      <button
        onClick={onSignOut}
        title="Sign out"
        className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 transition"
      >
        <LogOut size={14} />
      </button>
    </div>
  )
}
