// Persisted "simulated login" — stores role + display name in localStorage.
// No real auth; the backend doesn't require it. Used to personalise the UI.

import { useEffect, useState } from "react"
import type { Role } from "@/lib/api"

const STORAGE_KEY = "sprintup.user.v1"

export type User = {
  name: string
  role: Role
}

function read(): User | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<User>
    if (
      typeof parsed.name === "string" &&
      parsed.name.trim().length > 0 &&
      (parsed.role === "student" ||
        parsed.role === "teacher" ||
        parsed.role === "admin")
    ) {
      return { name: parsed.name.trim(), role: parsed.role }
    }
  } catch {
    // ignore
  }
  return null
}

function write(u: User | null): void {
  try {
    if (u === null) {
      localStorage.removeItem(STORAGE_KEY)
    } else {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(u))
    }
  } catch {
    // ignore (e.g. private mode)
  }
}

export function useUser(): {
  user: User | null
  setUser: (u: User | null) => void
  setRole: (r: Role) => void
  signOut: () => void
} {
  const [user, setUserState] = useState<User | null>(() => read())

  useEffect(() => {
    function onStorage(e: StorageEvent) {
      if (e.key === STORAGE_KEY) setUserState(read())
    }
    window.addEventListener("storage", onStorage)
    return () => window.removeEventListener("storage", onStorage)
  }, [])

  function setUser(u: User | null) {
    write(u)
    setUserState(u)
  }

  function setRole(r: Role) {
    if (!user) return
    const next = { ...user, role: r }
    write(next)
    setUserState(next)
  }

  function signOut() {
    write(null)
    setUserState(null)
  }

  return { user, setUser, setRole, signOut }
}
