import { clsx } from 'clsx'

export function cn(...values: Array<string | false | null | undefined>) {
  return clsx(values)
}

export function formatScore(value: number | null | undefined) {
  if (value === null || value === undefined) return 'n/a'
  return value > 0 ? `+${value}` : String(value)
}
