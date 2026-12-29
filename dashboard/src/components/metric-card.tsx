import { Check, TriangleAlert, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { Glass } from '@/components/panel'
import { Badge } from '@/components/ui/badge'
import { formatChange, formatTarget, formatValue } from '@/format'
import { METRICS, statusOf, yearBefore, type Data, type Metric, type MetricKey, type Status } from '@/metrics'
import { cn } from '@/lib/utils'

const STATUS = {
  'On track': { Icon: Check, look: 'bg-[#e3f3ea] text-[#17693f]' },
  Watch: { Icon: TriangleAlert, look: 'bg-[#fbf0d9] text-[#855300]' },
  'Off track': { Icon: X, look: 'bg-[#fbe7e5] text-[#b3261e]' },
}

function StatusBadge({ status }: { status: Status }) {
  const { Icon, look } = STATUS[status]
  return (
    <Badge className={cn('h-7 gap-1.5 pr-2.75 pl-2.25 text-[13px] font-semibold [&>svg]:size-3.5!', look)}>
      <Icon aria-hidden strokeWidth={2.5} />{status}
    </Badge>
  )
}

type Props = {
  metric: MetricKey
  data: Data
  month: string
  filtered?: boolean
  href?: string
  children?: ReactNode
}

/** The metric's name and status. With `href` the name is a link that covers the whole surrounding `relative` box. */
function Heading({ metric, data, month, filtered, href, title }: Props & { title?: string }) {
  const m: Metric = METRICS[metric]
  const status = filtered ? null : statusOf(m, m.measure(data, [month]))
  return (
    <div className="flex h-7 items-center justify-between gap-3">
      <h2 className="text-heading font-semibold">
        {href ? (
          <a href={href} aria-label={title && `${title}, on-time rate`} className="outline-none after:absolute after:inset-0 after:z-10">
            {title ?? m.label}
          </a>
        ) : m.label}
      </h2>
      {status && <StatusBadge status={status} />}
    </div>
  )
}

/** Target, note and change from last year, in small print beside the value. */
function Facts({ metric, data, month, filtered }: Props) {
  const m: Metric = METRICS[metric]
  const change = formatChange(m.unit, m.measure(data, [month]), m.measure(data, [yearBefore(month)]), month)
  return (
    <div className="flex flex-col gap-0.5 text-[13px] leading-[1.4] text-muted-foreground">
      {m.target !== undefined && !filtered && <p data-target>Target {formatTarget(m)}</p>}
      {m.note && <p>{m.note}</p>}
      {change && <p data-change>{change}</p>}
    </div>
  )
}

const FOCUS = 'relative has-[:focus-visible]:ring-3 has-[:focus-visible]:ring-ring'

export function MetricCard(props: Props) {
  const m: Metric = METRICS[props.metric]
  const value = m.measure(props.data, [props.month])
  return (
    <Glass
      data-metric={props.metric}
      data-main={m.target === undefined ? undefined : ''}
      className={cn(FOCUS, 'has-[a:hover]:bg-white/80')}
    >
      <Heading {...props} />
      <div className="mt-auto flex h-12 items-end justify-between gap-4">
        <p
          data-value
          className={cn('leading-none font-medium tracking-[-0.03em] whitespace-nowrap', value === null ? 'text-3xl text-muted-foreground' : 'text-5xl')}
        >
          {formatValue(m.unit, value)}
        </p>
        <Facts {...props} />
      </div>
      {props.children}
    </Glass>
  )
}

const R = 58
const ROUND = 2 * Math.PI * R

/** A rate as a ring that fills clockwise from the top, with a tick at the target. An unknown value leaves the ring empty. */
function Dial({ metric, data, month }: Props) {
  const m: Metric = METRICS[metric]
  const value = m.measure(data, [month])
  return (
    <div data-dial className="@container relative w-[clamp(136px,min(10.6vw,19vh),240px)] flex-none">
      <svg viewBox="0 0 140 140" fill="none" strokeWidth="8" aria-hidden className="block w-full">
        <g transform="rotate(-90 70 70)">
          <circle cx="70" cy="70" r={R} stroke="#d3d6d9" />
          {value !== null && (
            <circle data-arc cx="70" cy="70" r={R} stroke="var(--chart-1)" strokeLinecap={value ? 'round' : 'butt'} strokeDasharray={`${value * ROUND} ${ROUND}`} />
          )}
        </g>
        <path d="M70 21V2" stroke="var(--chart-1)" strokeWidth="2.5" transform={`rotate(${m.target! * 360} 70 70)`} />
      </svg>
      <p
        data-value
        className={cn('absolute inset-0 flex items-center justify-center font-medium', value === null ? 'text-[14.5cqw] text-muted-foreground' : 'text-[22cqw] tracking-[-0.03em]')}
      >
        {formatValue(m.unit, value)}
      </p>
    </div>
  )
}

export function DialMetric(props: Props & { title: string; href: string }) {
  return (
    <section data-metric={props.metric} className={cn(FOCUS, '-m-2 flex flex-1 flex-col gap-3.5 rounded-2xl p-2 has-[a:hover]:bg-white/50')}>
      <Heading {...props} />
      <div className="flex items-center gap-5.5">
        <Dial {...props} />
        <Facts {...props} />
      </div>
      {props.children}
    </section>
  )
}
