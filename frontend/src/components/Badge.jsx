import { RISK } from '../risk'

export default function Badge({ level }) {
  const { label, color, bg } = RISK[level]
  return <span className="badge" style={{ color, background: bg }}>{label}</span>
}
