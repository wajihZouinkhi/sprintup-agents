import { useEffect, useState } from "react"
import {
  BookOpen,
  ChevronRight,
  GraduationCap,
  Layers,
  Loader2,
  Target,
} from "lucide-react"
import {
  api,
  type Activity,
  type SyllabusDetail,
  type SyllabusSummary,
  type Unit,
} from "@/lib/api"

export default function LibraryPage() {
  const [syllabi, setSyllabi] = useState<SyllabusSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)

  useEffect(() => {
    api
      .syllabi()
      .then((rows) => {
        setSyllabi(rows)
        if (rows.length > 0) setSelectedId((cur) => cur ?? rows[0].id)
      })
      .catch((e) => setError(String(e)))
  }, [])

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Library</h1>
        <p className="mt-1 text-sm text-slate-600">
          Browse the seeded curriculum: syllabi, units, and activities exposed
          by the backend.
        </p>
      </header>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}

      {!syllabi && !error && (
        <div className="flex items-center gap-2 text-sm text-slate-500">
          <Loader2 size={14} className="animate-spin" />
          Loading syllabi...
        </div>
      )}

      {syllabi && syllabi.length === 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          No syllabi seeded yet. Run{" "}
          <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">
            poetry run python -m src.database.seed
          </code>{" "}
          on the backend to populate the library.
        </div>
      )}

      {syllabi && syllabi.length > 0 && (
        <div className="grid lg:grid-cols-[280px_1fr] gap-4">
          <SyllabusList
            syllabi={syllabi}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />
          {selectedId ? (
            <SyllabusDetailView id={selectedId} />
          ) : (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
              Pick a syllabus.
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function SyllabusList({
  syllabi,
  selectedId,
  onSelect,
}: {
  syllabi: SyllabusSummary[]
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  return (
    <aside className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden h-fit">
      <div className="px-4 py-3 border-b border-slate-100 text-xs font-semibold text-slate-500 uppercase tracking-wide">
        Syllabi · {syllabi.length}
      </div>
      <ul>
        {syllabi.map((s) => {
          const active = selectedId === s.id
          return (
            <li key={s.id}>
              <button
                onClick={() => onSelect(s.id)}
                className={
                  "w-full text-left px-4 py-3 border-b border-slate-100 last:border-0 transition flex items-center gap-3 " +
                  (active ? "bg-violet-50" : "hover:bg-slate-50")
                }
              >
                <div
                  className={
                    "h-8 w-8 shrink-0 rounded-lg grid place-items-center " +
                    (active
                      ? "bg-gradient-to-br from-violet-500 to-sky-500 text-white"
                      : "bg-slate-100 text-slate-500")
                  }
                >
                  <BookOpen size={14} />
                </div>
                <div className="min-w-0">
                  <div
                    className={
                      "text-sm font-medium truncate " +
                      (active ? "text-violet-900" : "text-slate-900")
                    }
                  >
                    {s.title}
                  </div>
                  <div className="text-xs text-slate-500 truncate">
                    {s.subject}
                  </div>
                </div>
                <ChevronRight
                  size={14}
                  className={"ml-auto " + (active ? "text-violet-500" : "text-slate-300")}
                />
              </button>
            </li>
          )
        })}
      </ul>
    </aside>
  )
}

function SyllabusDetailView({ id }: { id: string }) {
  const [data, setData] = useState<SyllabusDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    setError(null)
    setData(null)
    api
      .syllabus(id)
      .then((d) => setData(d))
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500 flex items-center gap-2">
        <Loader2 size={14} className="animate-spin" />
        Loading syllabus...
      </div>
    )
  }
  if (error) {
    return (
      <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
        {error}
      </div>
    )
  }
  if (!data) return null

  const audience = (data.audience ?? {}) as Record<string, unknown>
  const grade = typeof audience.grade_level === "string" ? audience.grade_level : null

  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-start justify-between gap-3 flex-wrap">
          <div className="min-w-0">
            <h2 className="text-lg font-semibold text-slate-900">{data.title}</h2>
            <p className="mt-1 text-sm text-slate-600">{data.description}</p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            <Pill icon={GraduationCap} text={data.subject} />
            {grade && <Pill icon={GraduationCap} text={grade} />}
            {data.duration_hours != null && (
              <Pill icon={Layers} text={`${data.duration_hours} h`} />
            )}
          </div>
        </div>
        {data.target_outcome && (
          <div className="mt-3 rounded-xl bg-slate-50 border border-slate-100 px-3 py-2 text-xs text-slate-700">
            <Target size={12} className="inline mr-1 text-violet-500" />
            <span className="font-semibold">Target outcome: </span>
            {data.target_outcome}
          </div>
        )}
      </section>

      {data.units.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 text-sm text-slate-500">
          No units in this syllabus.
        </div>
      ) : (
        <div className="space-y-3">
          {data.units.map((u, idx) => (
            <UnitCard key={u.id} unit={u} index={idx} />
          ))}
        </div>
      )}
    </div>
  )
}

function UnitCard({ unit, index }: { unit: Unit; index: number }) {
  const [open, setOpen] = useState(index === 0)
  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition text-left"
      >
        <div className="h-8 w-8 shrink-0 rounded-lg bg-gradient-to-br from-violet-500 to-sky-500 text-white grid place-items-center text-xs font-semibold">
          {unit.order || index + 1}
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-semibold text-slate-900 truncate">
            {unit.title}
          </div>
          <div className="text-xs text-slate-500 truncate">
            {unit.description || `${unit.activities.length} activities`}
          </div>
        </div>
        <ChevronRight
          size={16}
          className={"text-slate-400 transition " + (open ? "rotate-90" : "")}
        />
      </button>
      {open && (
        <div className="px-4 pb-4 space-y-3 border-t border-slate-100 pt-3">
          {unit.learning_objectives.length > 0 && (
            <div>
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">
                Learning objectives
              </div>
              <ul className="text-sm text-slate-700 list-disc pl-5 space-y-0.5">
                {unit.learning_objectives.map((o) => (
                  <li key={o}>{o}</li>
                ))}
              </ul>
            </div>
          )}
          <div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">
              Activities ({unit.activities.length})
            </div>
            {unit.activities.length === 0 ? (
              <div className="text-xs text-slate-400">
                No activities yet — generate some via the chat (
                <code>activity_mcp_agent</code>).
              </div>
            ) : (
              <ul className="space-y-2">
                {unit.activities.map((a) => (
                  <ActivityRow key={a.id} activity={a} />
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

function ActivityRow({ activity }: { activity: Activity }) {
  const [open, setOpen] = useState(false)
  return (
    <li className="rounded-xl border border-slate-200 bg-slate-50">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full px-3 py-2 flex items-center gap-2 text-left hover:bg-slate-100 transition rounded-xl"
      >
        <span className="text-xs font-mono px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-600 uppercase">
          {activity.activity_type}
        </span>
        <span className="text-sm font-medium text-slate-900 truncate">
          {activity.title}
        </span>
        <span className="ml-auto text-[11px] text-slate-500 shrink-0">
          difficulty {activity.difficulty}/5
        </span>
      </button>
      {open && (
        <div className="px-3 pb-3 space-y-2 text-sm text-slate-700">
          {activity.description && (
            <p className="text-slate-600 italic">{activity.description}</p>
          )}
          <pre className="whitespace-pre-wrap rounded-lg bg-white border border-slate-200 p-2 text-xs">
            {activity.content}
          </pre>
          {activity.learning_objectives.length > 0 && (
            <div className="text-xs">
              <span className="font-semibold text-slate-600">Objectives: </span>
              {activity.learning_objectives.join(" · ")}
            </div>
          )}
        </div>
      )}
    </li>
  )
}

function Pill({
  icon: Icon,
  text,
}: {
  icon: typeof GraduationCap
  text: string
}) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 border border-slate-200 px-2 py-0.5 text-[11px] font-medium text-slate-700">
      <Icon size={11} />
      {text}
    </span>
  )
}
