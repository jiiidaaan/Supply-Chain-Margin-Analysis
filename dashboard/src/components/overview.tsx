import { DialMetric, MetricCard } from '@/components/metric-card'
import { Panel } from '@/components/panel'
import { TrendChart } from '@/components/trend-chart'
import type { Data, MetricKey } from '@/metrics'
import { href, pageOf } from '@/pages'

export function Overview({ data, month }: { data: Data; month: string }) {
  const shared = (metric: MetricKey) => ({ metric, data, month, href: href(pageOf(metric), month) })
  const card = (metric: MetricKey) => (
    <MetricCard {...shared(metric)}><TrendChart metric={metric} data={data} month={month} showTarget preview /></MetricCard>
  )
  const dial = (metric: MetricKey, title: string) => (
    <DialMetric {...shared(metric)} title={title}>
      <TrendChart metric={metric} data={data} month={month} showTarget preview className="h-[89px]" />
    </DialMetric>
  )
  return (
    <div className="grid flex-1 grid-cols-3 gap-3.5">
      {card('revenue')}
      {card('margin')}
      <Panel title="On-time rates" className="row-span-2 gap-6">
        {dial('onTimeShipping', 'Shipping')}
        {dial('supplierOnTime', 'Supplier delivery')}
      </Panel>
      {card('cancellations')}
      {card('spend')}
    </div>
  )
}
