import Badge from './Badge'
import { clock, duration } from '../risk'

export default function RoutePanel({ plan, selected, onSelect }) {
  const route = plan.routes.find((r) => r.id === selected)
  return (
    <aside>
      {!plan.safe_to_travel && (
        <p className="alert">Every route has No Travel conditions. Delay this trip.</p>
      )}
      {plan.routes.map((r) => (
        <button key={r.id} className={r.id === selected ? 'card active' : 'card'}
          onClick={() => onSelect(r.id)}>
          <span className="row">
            <strong>Route {r.id}</strong>
            {r.id === plan.recommended_id && <span className="pick">Recommended</span>}
            <Badge level={r.max_risk} />
          </span>
          <span>{Math.round(r.distance_mi)} mi, {duration(r.duration_min)}</span>
          <small>
            No Travel {r.no_travel_miles} mi, Severe {r.severe_miles} mi,
            High {r.high_miles} mi, average {r.avg_risk}
          </small>
        </button>
      ))}
      <table>
        <thead><tr><th>Mile</th><th>ETA</th><th>Wind</th><th>Rain / snow</th><th>Risk</th></tr></thead>
        <tbody>
          {route.checkpoints.map((c) => (
            <tr key={c.mile}>
              <td>{Math.round(c.mile)}</td>
              <td>{clock(c.eta)}</td>
              <td>{Math.round(c.wind_mph)} mph</td>
              <td>{c.rain_in_hr} / {c.snow_in_hr}</td>
              <td><Badge level={c.risk} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </aside>
  )
}
