import { useEffect, useState } from 'react'
import TripForm from './components/TripForm'
import RoutePanel from './components/RoutePanel'
import MapView from './components/MapView'
import Badge from './components/Badge'

const API = import.meta.env.VITE_API_URL ?? ''

export default function App() {
  const [plan, setPlan] = useState(null)
  const [selected, setSelected] = useState(1)
  const [hour, setHour] = useState(0)
  const [layer, setLayer] = useState('all')
  const [playing, setPlaying] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!playing) return
    const timer = setInterval(() => setHour((h) => (h + 1) % 49), 300)
    return () => clearInterval(timer)
  }, [playing])

  async function analyze(form) {
    setLoading(true)
    setError('')
    try {
      const res = await fetch(`${API}/api/plan/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error ?? data.detail ?? Object.entries(data).map(([k, v]) => `${k}: ${v}`).join(' '))
      setPlan(data)
      setSelected(data.recommended_id)
      setHour(0)
    } catch (e) {
      setError(`Could not analyze this trip. ${e.message}`)
    } finally {
      setLoading(false)
    }
  }

  const time = plan && new Date(new Date(plan.departure.slice(0, 16)).getTime() + hour * 3600000)

  return (
    <div className="app">
      <TripForm onSubmit={analyze} loading={loading} />
      {error && <p className="alert" role="alert">{error}</p>}
      <main>
        {plan
          ? <RoutePanel plan={plan} selected={selected} onSelect={setSelected} />
          : <aside><p>Enter your trip, then select Analyze routes.</p></aside>}
        <section>
          <MapView plan={plan} selected={selected} onSelect={setSelected} hour={hour} layer={layer} />
          {plan && (
            <div className="dock">
              <button className="primary" onClick={() => setPlaying(!playing)}>
                {playing ? 'Pause' : 'Play'}
              </button>
              <input type="range" min="0" max="48" value={hour} aria-label="Forecast hour"
                onChange={(e) => setHour(Number(e.target.value))} />
              <output>+{hour}h, {time.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false })}</output>
              <select value={layer} aria-label="Heatmap layer" onChange={(e) => setLayer(e.target.value)}>
                <option value="all">All hazards</option>
                <option value="wind">Wind</option>
                <option value="precip">Rain and snow</option>
              </select>
              <div className="legend">{[0, 1, 2, 3, 4].map((n) => <Badge key={n} level={n} />)}</div>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
