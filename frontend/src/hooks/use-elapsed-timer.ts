import { useEffect, useRef, useState } from 'react'

export function useElapsedTimer(running: boolean) {
  const startRef = useRef(0)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    if (!running) {
      setElapsed(0)
      return
    }

    startRef.current = Date.now()
    setElapsed(0)

    const id = setInterval(() => {
      setElapsed((Date.now() - startRef.current) / 1000)
    }, 100)

    return () => clearInterval(id)
  }, [running])

  return elapsed
}
