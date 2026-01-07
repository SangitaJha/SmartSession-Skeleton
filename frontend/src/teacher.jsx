import React, { useEffect, useRef, useState } from 'react'
import { Chart, LineController, LineElement, PointElement, LinearScale, CategoryScale, TimeScale, Tooltip } from 'chart.js'

Chart.register(LineController, LineElement, PointElement, LinearScale, CategoryScale, Tooltip)

export default function Teacher() {
  const [status, setStatus] = useState({ status: 'Waiting...', color: 'gray' })
  const chartRef = useRef(null)
  const chartInstanceRef = useRef(null)
  const WS_BASE = import.meta.env.VITE_BACKEND_WS_URL || 'ws://localhost:8000'

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE}/ws/teacher`)
    ws.onopen = () => {
      // noop
    }
    ws.onmessage = (evt) => {
      const payload = JSON.parse(evt.data)
      setStatus({ status: payload.status, color: payload.color })
      const timeline = payload.timeline || []
      const labels = timeline.map(p => new Date(p.t * 1000).toLocaleTimeString())
      const points = timeline.map(p => {
        if (p.status.includes('Proctor')) return 2
        if (p.status.includes('Confused')) return 1
        return 0
      })
      const chartEl = chartRef.current
      if (!chartEl) return
      if (!chartInstanceRef.current) {
        chartInstanceRef.current = new Chart(chartEl, {
          type: 'line',
          data: {
            labels,
            datasets: [{
              label: 'Engagement Level (0=Focused,1=Confused,2=Alert)',
              data: points,
              borderColor: '#3b82f6',
              tension: 0.2,
              pointRadius: 0
            }]
          },
          options: {
            animation: false,
            scales: {
              y: { min: 0, max: 2 }
            }
          }
        })
      } else {
        chartInstanceRef.current.data.labels = labels
        chartInstanceRef.current.data.datasets[0].data = points
        chartInstanceRef.current.update()
      }
    }
    ws.onclose = () => {
      // noop
    }
    return () => ws.close()
  }, [])

  const bannerStyle = {
    padding: 12,
    marginBottom: 12,
    background: status.color === 'green' ? '#22c55e' : status.color === 'yellow' ? '#f59e0b' : status.color === 'red' ? '#ef4444' : '#9ca3af',
    color: 'white'
  }

  return (
    <div style={{ padding: 16 }}>
      <h2>Teacher Dashboard</h2>
      <div style={bannerStyle}>{status.status}</div>
      <canvas ref={chartRef} width={600} height={250} />
    </div>
  )
}
