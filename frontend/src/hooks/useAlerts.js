import { useState, useCallback } from 'react'

export function useAlerts(maxHistory = 50) {
  const [alerts, setAlerts] = useState([])

  const addAlert = useCallback((alert) => {
    if (!alert?.triggered) return
    setAlerts(prev => [
      { ...alert, id: Date.now() },
      ...prev.slice(0, maxHistory - 1)
    ])
  }, [maxHistory])

  const clearAlerts = useCallback(() => setAlerts([]), [])

  return { alerts, addAlert, clearAlerts }
}
