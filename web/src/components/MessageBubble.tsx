import { Bot } from "lucide-react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import type { Decision } from "@/lib/api"

export type Message = {
  id: string
  side: "user" | "assistant"
  text: string
  agent?: string
  decision?: Decision
  ts: number
  streaming?: boolean
}

export function agentColor(agent?: string): string {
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
    case "error":
      return "bg-red-100 text-red-800 border-red-200"
    default:
      return "bg-zinc-100 text-zinc-700 border-zinc-200"
  }
}

export default function MessageBubble({ m }: { m: Message }) {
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
        {m.agent && (
          <span
            className={
              "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium mb-1.5 " +
              agentColor(m.agent)
            }
            title={m.decision?.reason ?? ""}
          >
            {m.agent}
            {m.streaming && (
              <span className="ml-1 inline-block h-1.5 w-1.5 rounded-full bg-current animate-pulse" />
            )}
          </span>
        )}
        <div
          className={
            "rounded-2xl rounded-tl-md px-4 py-3 text-sm break-words " +
            (isError
              ? "bg-red-50 border border-red-200 text-red-900"
              : "bg-slate-50 border border-slate-200 text-slate-800")
          }
        >
          {isError ? (
            <span className="whitespace-pre-wrap">{m.text}</span>
          ) : (
            <Markdown text={m.text || (m.streaming ? "..." : "")} />
          )}
        </div>
      </div>
    </div>
  )
}

function Markdown({ text }: { text: string }) {
  return (
    <div className="prose prose-sm max-w-none prose-pre:bg-slate-900 prose-pre:text-slate-100 prose-code:text-violet-700 prose-headings:mb-2 prose-headings:mt-3 prose-p:my-2 prose-ul:my-2 prose-li:my-0">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
    </div>
  )
}
