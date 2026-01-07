import React, { useEffect, useRef, useState } from 'react'

export default function Student() {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const wsRef = useRef(null)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState('')

  const WS_BASE = import.meta.env.VITE_BACKEND_WS_URL || 'ws://localhost:8000'

  useEffect(() => {
    let sendLoop

    async function startCamera() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false })
        if (videoRef.current) {
          videoRef.current.srcObject = stream
          await videoRef.current.play()
        }
      } catch (e) {
        setError('Camera access denied or unavailable')
      }
    }

    function connect() {
      try {
        const ws = new WebSocket(`${WS_BASE}/ws/student`)
        wsRef.current = ws
        ws.onopen = () => {
          setConnected(true)
          setError('')
        }
        ws.onerror = () => {
          setError('WebSocket error')
        }
        ws.onclose = () => {
          setConnected(false)
          // retry after short delay
          setTimeout(connect, 2000)
        }
        sendLoop = setInterval(() => {
          if (!wsRef.current || wsRef.current.readyState !== 1) return
          const canvas = canvasRef.current
          const video = videoRef.current
          if (!canvas || !video) return
          const w = 320
          const h = 240
          canvas.width = w
          canvas.height = h
          const ctx = canvas.getContext('2d')
          ctx.drawImage(video, 0, 0, w, h)
          const dataUrl = canvas.toDataURL('image/jpeg', 0.6)
          wsRef.current.send(JSON.stringify({ frame: dataUrl }))
        }, 200) // ~5 FPS
      } catch (e) {
        setError('Failed to open WebSocket')
      }
    }

    startCamera()
    connect()

    return () => {
      if (sendLoop) clearInterval(sendLoop)
      if (wsRef.current && wsRef.current.readyState === 1) wsRef.current.close()
    }
  }, [])

  return (
    <div style={{ padding: 16 }}>
      <h2>Student Portal</h2>
      <p>Status: {connected ? 'Connected' : 'Disconnected'}</p>
      {error && <p style={{ color: 'red' }}>{error}</p>}
      <video ref={videoRef} style={{ width: 480 }} muted playsInline />
      <canvas ref={canvasRef} style={{ display: 'none' }} />
    </div>
  )
}
