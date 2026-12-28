import { percent } from '@/format'

/** Ranked bars of one rate, each with its value. Bars start at zero, so a negative rate runs left of it. */
export function BreakdownChart({ rows }: { rows: { name: string; value: number }[] }) {
  if (!rows.length) return <p className="text-3xl font-medium text-muted-foreground">No data</p>
  const values = rows.map((r) => r.value)
  const min = Math.min(0, ...values)
  const span = Math.max(0, ...values) - min || 1
  return (
    <ul className="flex flex-1 flex-col justify-between gap-3">
      {rows.map(({ name, value }) => (
        <li key={name} className="grid grid-cols-[82px_1fr_46px] items-center gap-3 text-sm font-medium">
          <span>{name}</span>
          <span
            data-bar
            aria-hidden
            className="h-2.5 rounded-r-[5px] bg-[#1b1d1f]"
            style={{ width: `${(Math.abs(value) / span) * 100}%`, marginLeft: `${((Math.min(0, value) - min) / span) * 100}%` }}
          />
          <span data-bar-value className="text-right">{percent(value)}</span>
        </li>
      ))}
    </ul>
  )
}
