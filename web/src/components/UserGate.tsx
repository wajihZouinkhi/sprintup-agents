// First-visit modal: pick a display name + role. Persists to localStorage
// via useUser, then renders children.

import { useState } from "react"
import { GraduationCap, ShieldCheck, Sparkles, User as UserIcon } from "lucide-react"
import type { Role } from "@/lib/api"
import { useUser, type User } from "@/hooks/useUser"

const ROLES: { value: Role; label: string; icon: typeof UserIcon; tone: string; hint: string }[] = [
  {
    value: "student",
    label: "Student",
    icon: GraduationCap,
    tone: "bg-sky-50 border-sky-200 text-sky-900",
    hint: "Get explanations, hints, practice quizzes.",
  },
  {
    value: "teacher",
    label: "Teacher",
    icon: UserIcon,
    tone: "bg-emerald-50 border-emerald-200 text-emerald-900",
    hint: "Generate activities, review submissions, write feedback.",
  },
  {
    value: "admin",
    label: "Admin",
    icon: ShieldCheck,
    tone: "bg-amber-50 border-amber-200 text-amber-900",
    hint: "Reports, analytics, content health.",
  },
]

export default function UserGate({ children }: { children: React.ReactNode }) {
  const { user, setUser } = useUser()
  if (user) return <>{children}</>
  return <SignInForm onSubmit={setUser} />
}

function SignInForm({ onSubmit }: { onSubmit: (u: User) => void }) {
  const [name, setName] = useState("")
  const [role, setRole] = useState<Role>("teacher")
  const trimmed = name.trim()
  const canSubmit = trimmed.length >= 2

  function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!canSubmit) return
    onSubmit({ name: trimmed, role })
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-violet-50 to-sky-50 grid place-items-center px-4 py-10">
      <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white shadow-xl p-6 sm:p-8">
        <div className="flex items-center gap-3 mb-5">
          <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-violet-500 to-sky-500 grid place-items-center text-white shadow">
            <Sparkles size={20} />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Welcome to SprintUp</h1>
            <p className="text-sm text-slate-500">
              Pick a profile to start chatting with the agents.
            </p>
          </div>
        </div>

        <form onSubmit={submit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Display name
            </label>
            <input
              autoFocus
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Alice Martin"
              className="w-full rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:border-violet-400 focus:outline-none focus:ring-2 focus:ring-violet-200 px-3 py-2 text-sm"
            />
            <p className="mt-1 text-xs text-slate-400">
              Stored only in your browser (localStorage). No account is created.
            </p>
          </div>

          <div>
            <div className="text-sm font-medium text-slate-700 mb-2">I am a...</div>
            <div className="grid sm:grid-cols-3 gap-2">
              {ROLES.map((r) => {
                const Icon = r.icon
                const active = role === r.value
                return (
                  <button
                    type="button"
                    key={r.value}
                    onClick={() => setRole(r.value)}
                    className={
                      "rounded-xl border p-3 text-left transition " +
                      (active
                        ? "border-violet-500 ring-2 ring-violet-200 " + r.tone
                        : "border-slate-200 bg-white hover:bg-slate-50 text-slate-700")
                    }
                  >
                    <div className="flex items-center gap-2 font-medium text-sm">
                      <Icon size={16} />
                      {r.label}
                    </div>
                    <div className="mt-1 text-xs opacity-80">{r.hint}</div>
                  </button>
                )
              })}
            </div>
          </div>

          <button
            type="submit"
            disabled={!canSubmit}
            className="w-full rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-40 text-white px-4 py-2.5 text-sm font-medium transition shadow-sm"
          >
            Continue
          </button>
        </form>
      </div>
    </div>
  )
}
