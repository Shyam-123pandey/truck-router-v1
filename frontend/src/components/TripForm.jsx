import { useState } from 'react'

function tomorrowAtSix() {
  const d = new Date(Date.now() + 86400000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T06:00`
}

export default function TripForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    origin: 'Chicago, IL', destination: 'Denver, CO',
    departure: tomorrowAtSix(), load_lb: 36500, interval_mi: 25,
  })
  const field = (name, label, props) => (
    <label>
      {label}
      <input required value={form[name]} {...props}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
    </label>
  )
  return (
    <form className="topbar" onSubmit={(e) => { e.preventDefault(); onSubmit(form) }}>
      <strong className="brand">AtlasRoute</strong>
      {field('origin', 'Origin')}
      {field('destination', 'Destination')}
      {field('departure', 'Departure (origin time)', { type: 'datetime-local' })}
      {field('load_lb', 'Load weight (lb)', { type: 'number', min: 0, max: 80000 })}
      <label>
        Check weather every
        <select value={form.interval_mi}
          onChange={(e) => setForm({ ...form, interval_mi: Number(e.target.value) })}>
          {[10, 25, 50].map((n) => <option key={n} value={n}>{n} miles</option>)}
        </select>
      </label>
      <button className="primary" disabled={loading}>
        {loading ? 'Analyzing…' : 'Analyze routes'}
      </button>
    </form>
  )
}
