import { useEffect, useState } from "react"
import { Navigate, Route, Routes } from "react-router-dom"
import "./App.css"
import { api, type AgentInfo, type Health } from "@/lib/api"
import { useUser } from "@/hooks/useUser"
import Navbar from "@/components/Navbar"
import UserGate from "@/components/UserGate"
import HomePage from "@/pages/HomePage"
import ChatPage from "@/pages/ChatPage"
import AgentsPage from "@/pages/AgentsPage"
import LibraryPage from "@/pages/LibraryPage"

function App() {
  const { user, signOut } = useUser()
  const [health, setHealth] = useState<Health | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)
  const [agents, setAgents] = useState<AgentInfo[]>([])
  const [agentsLoading, setAgentsLoading] = useState(true)
  const [agentsError, setAgentsError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    api
      .health()
      .then((h) => {
        if (!cancelled) setHealth(h)
      })
      .catch((e) => {
        if (!cancelled) setHealthError(String(e))
      })
    api
      .agents()
      .then((a) => {
        if (!cancelled) setAgents(a)
      })
      .catch((e) => {
        if (!cancelled) setAgentsError(String(e))
      })
      .finally(() => {
        if (!cancelled) setAgentsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <UserGate>
      <div className="min-h-screen bg-gradient-to-br from-slate-50 via-violet-50 to-sky-50 text-slate-900">
        <Navbar
          user={user}
          health={health}
          healthError={healthError}
          onSignOut={signOut}
        />
        <main className="mx-auto max-w-6xl px-4 py-6">
          <Routes>
            <Route
              path="/"
              element={<HomePage health={health} agents={agents} />}
            />
            <Route path="/chat" element={<ChatPage />} />
            <Route
              path="/agents"
              element={
                <AgentsPage
                  agents={agents}
                  loading={agentsLoading}
                  error={agentsError}
                />
              }
            />
            <Route path="/library" element={<LibraryPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <footer className="text-center text-xs text-slate-400 py-6">
          SprintUp · multi-agent demo
        </footer>
      </div>
    </UserGate>
  )
}

export default App
