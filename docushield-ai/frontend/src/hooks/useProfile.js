import { useSyncExternalStore } from 'react'

// Local display-name profile only. This is NOT authentication.
const KEY = 'docushield.profile'
const listeners = new Set()

const read = () => {
  try {
    return JSON.parse(localStorage.getItem(KEY))
  } catch {
    return null
  }
}
let current = read()

const emit = () => listeners.forEach((l) => l())

export function useProfile() {
  const profile = useSyncExternalStore(
    (cb) => {
      listeners.add(cb)
      return () => listeners.delete(cb)
    },
    () => current,
  )
  return {
    profile,
    setProfile: (p) => {
      current = p
      if (p) localStorage.setItem(KEY, JSON.stringify(p))
      else localStorage.removeItem(KEY)
      emit()
    },
  }
}
