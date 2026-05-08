// Typed API client for SprintUp backend
// Base URL comes from VITE_API_URL (set in .env / .env.example).

export const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "")

export type Role = "student" | "teacher" | "admin"

export type Health = {
  status: string
  agents: number
  openai_configured?: boolean
  openai_base_url?: string | null
  models: Record<string, string>
}

export type AgentInfo = {
  name: string
  description: string
  tools: string[]
}

export type ChatRequest = {
  message: string
  user_role: Role
  session_id: string | null
}

export type Decision = {
  action?: string
  reason?: string
  agent?: string
  next_agent?: string
} | null

export type ChatResponse = {
  session_id: string
  response: string
  agent_used: string
  decision: Decision
}

export type SyllabusSummary = {
  id: string
  title: string
  subject: string
  description: string
}

export type Activity = {
  id: string
  unit_id: string
  title: string
  description: string
  activity_type: string
  content: string
  difficulty: number
  duration_min: number | null
  bloom_level: string | null
  learning_objectives: string[]
  prerequisites: string[]
  key_terms: string[]
  mcqs: unknown[]
}

export type Unit = {
  id: string
  syllabus_id: string
  title: string
  description: string
  order: number
  learning_objectives: string[]
  prerequisites: string[]
  activities: Activity[]
}

export type SyllabusDetail = SyllabusSummary & {
  audience: Record<string, unknown>
  duration_hours: number | null
  target_outcome: string | null
  constraints: string[]
  units: Unit[]
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`)
  if (!res.ok) {
    const detail = await res.text().catch(() => "")
    throw new Error(`HTTP ${res.status}: ${detail.slice(0, 200)}`)
  }
  return (await res.json()) as T
}

export const api = {
  health: () => getJson<Health>("/health"),
  agents: () => getJson<AgentInfo[]>("/agents"),
  syllabi: () => getJson<SyllabusSummary[]>("/library/syllabi"),
  syllabus: (id: string) => getJson<SyllabusDetail>(`/library/syllabi/${id}`),
  activity: (id: string) => getJson<Activity>(`/library/activities/${id}`),
  chat: async (req: ChatRequest): Promise<ChatResponse> => {
    const res = await fetch(`${API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    })
    if (!res.ok) {
      const detail = await res.text().catch(() => "")
      throw new Error(`HTTP ${res.status}: ${detail.slice(0, 200)}`)
    }
    return (await res.json()) as ChatResponse
  },
}

// SSE streaming helper for /chat/stream.
// Calls onText for every text-delta chunk, onAgent for routing events,
// and onFinish when the server emits the final 'finish' event.
export type StreamCallbacks = {
  onText: (delta: string) => void
  onAgent: (info: { node?: string; current_agent?: string; decision?: Decision }) => void
  onFinish: () => void
  onError: (err: Error) => void
  signal?: AbortSignal
}

export async function streamChat(
  req: ChatRequest,
  cb: StreamCallbacks,
): Promise<void> {
  try {
    const res = await fetch(`${API_URL}/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify(req),
      signal: cb.signal,
    })
    if (!res.ok || !res.body) {
      const detail = await res.text().catch(() => "")
      throw new Error(`HTTP ${res.status}: ${detail.slice(0, 200)}`)
    }
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ""
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const events = buffer.split(/\n\n/)
      buffer = events.pop() ?? ""
      for (const raw of events) {
        const event = parseSSE(raw)
        if (!event) continue
        if (event.event === "text-delta") {
          cb.onText(event.data)
        } else if (event.event === "data-agent") {
          const parsed = parsePyDictLike(event.data)
          cb.onAgent(parsed)
        } else if (event.event === "finish") {
          cb.onFinish()
        }
      }
    }
    cb.onFinish()
  } catch (err) {
    if ((err as Error).name === "AbortError") return
    cb.onError(err as Error)
  }
}

function parseSSE(raw: string): { event: string; data: string } | null {
  const lines = raw.split(/\n/)
  let event = "message"
  const dataLines: string[] = []
  for (const line of lines) {
    if (line.startsWith("event:")) {
      event = line.slice(6).trim()
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trimStart())
    }
  }
  if (dataLines.length === 0) return null
  return { event, data: dataLines.join("\n") }
}

// Backend currently emits data-agent payloads as Python repr (str(dict)).
// Try JSON.parse first, then fall back to a tolerant regex parse for the
// fields we care about.
function parsePyDictLike(s: string): {
  node?: string
  current_agent?: string
  decision?: Decision
} {
  try {
    return JSON.parse(s)
  } catch {
    // ignore
  }
  const grab = (key: string): string | undefined => {
    const re = new RegExp(`'${key}':\\s*'([^']*)'`)
    const m = s.match(re)
    return m?.[1]
  }
  return {
    node: grab("node"),
    current_agent: grab("current_agent"),
    decision: null,
  }
}
