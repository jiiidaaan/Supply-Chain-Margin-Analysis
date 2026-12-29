import { Bar, BarChart, Cell, ReferenceLine, XAxis, YAxis } from 'recharts'
import { ChartContainer, ChartTooltip, ChartTooltipContent } from '@/components/ui/chart'
import { formatValue, longMonth, monthName } from '@/format'
import { cn } from '@/lib/utils'
import { lastTwelve, METRICS, type Data, type Metric, type MetricKey } from '@/metrics'

type Props = { metric: MetricKey; data: Data; month: string; showTarget: boolean; preview?: boolean; className?: string }

/** Grows from its set height to fill the card. A bar per month for the 12 months to `month`, which is black. `preview` has no tooltip, because the card over it is a link. */
export function TrendChart({ metric, data, month, showTarget, preview = false, className }: Props) {
  const m: Metric = METRICS[metric]
  const points = lastTwelve(month).map((x) => ({ month: x, value: m.measure(data, [x]) }))
  const values = [0, ...points.map((p) => p.value ?? 0), showTarget ? m.target! : 0] // bars must start at zero
  return (
    <ChartContainer
      config={{ value: { label: m.label, color: 'var(--chart-1)' } }}
      className={cn('aspect-auto h-40 w-full grow', className)}
      aria-hidden={preview || undefined}
    >
      <BarChart
        data={points}
        barCategoryGap="30%" // bars widen with the card
        margin={{ top: 4, right: -9, bottom: 0, left: -9 }} // the first and last bars line up with the card's text
        accessibilityLayer={!preview}
        title={preview ? undefined : `${m.label}, 12 months to ${longMonth(month)}`}
      >
        <XAxis
          dataKey="month" interval={0} height={22} tickLine={false} axisLine={false}
          tick={({ x, y, payload }) => (
            <text x={x} y={Number(y) + 8} textAnchor="middle" data-month-letter className={payload.value === month ? 'fill-foreground font-bold' : 'fill-[#5b5e62]'}>
              {monthName(payload.value)[0]}
            </text>
          )}
        />
        <YAxis hide domain={[Math.min(...values), Math.max(...values) || 1]} />
        {!preview && (
          <ChartTooltip
            content={
              <ChartTooltipContent
                labelFormatter={(_, items) => longMonth(items[0].payload.month)}
                formatter={(v) => <span className="font-medium">{formatValue(m.unit, Number(v))}</span>}
              />
            }
          />
        )}
        <Bar dataKey="value" radius={4} isAnimationActive={false}>
          {points.map((p) => <Cell key={p.month} fill={p.month === month ? 'var(--chart-1)' : 'var(--chart-2)'} />)}
        </Bar>
        {showTarget && <ReferenceLine y={m.target} stroke="#55585c" strokeWidth={1.25} strokeDasharray="4 4" />}
      </BarChart>
    </ChartContainer>
  )
}
