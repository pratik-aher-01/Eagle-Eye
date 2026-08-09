import { useEffect, useRef, useState, useCallback } from 'react'

export function useWebSocket(url) {
  const ws = useRef(null)
  const reconnectTimer = useRef(null)
  const isMounted = useRef(false)
  const [status, setStatus] = useState('disconnected')
  const [lastMessage, setLastMessage] = useState(null)

  useEffect(() => {
    isMounted.current = true

    const connect = () => {
      // Don't reconnect if component is gone
      if (!isMounted.current) return

      // Clear any pending reconnect timer
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current)
        reconnectTimer.current = null
      }

      ws.current = new WebSocket(url)
      setStatus('connecting')

      ws.current.onopen = () => {
        if (isMounted.current) setStatus('connected')
      }

      ws.current.onclose = () => {
        if (!isMounted.current) return // Component gone, stop reconnecting
        setStatus('disconnected')
        reconnectTimer.current = setTimeout(connect, 3000)
      }

      ws.current.onerror = () => {
        if (isMounted.current) setStatus('error')
      }

      ws.current.onmessage = (e) => {
        if (isMounted.current) {
          try {
            setLastMessage(JSON.parse(e.data))
          } catch {
            console.warn('Eagle Eye: bad WS message', e.data)
          }
        }
      }
    }

    connect()

    return () => {
      isMounted.current = false                        // Block any reconnects
      clearTimeout(reconnectTimer.current)             // Cancel pending reconnect
      ws.current?.close()                              // Close cleanly
    }
  }, [url])

  const send = useCallback((data) => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify(data))
    }
  }, [])

  return { status, lastMessage, send }
}