export const RISK = [
  { label: 'Low', color: '#15803D', bg: '#DCFCE7' },
  { label: 'Moderate', color: '#A16207', bg: '#FEF3C7' },
  { label: 'High', color: '#C2410C', bg: '#FFEDD5' },
  { label: 'Severe', color: '#B91C1C', bg: '#FEE2E2' },
  { label: 'No Travel', color: '#881337', bg: '#FFE4E6' },
]
export const duration = (min) => `${Math.floor(min / 60)}h ${min % 60}m`
export const clock = (iso) => iso.slice(11, 16)
