import { useMemo } from 'react'
import { BreakdownChart } from '@/components/breakdown-chart'
import { MetricCard } from '@/components/metric-card'
import { Panel } from '@/components/panel'
import { ProductTable, SupplierTable } from '@/components/ranking-tables'
import { TrendChart } from '@/components/trend-chart'
import { shortMonth } from '@/format'
import { breakdown, filterData, lastTwelve, LAST_SUPPLIER_MONTH, METRICS, type Data, type Filters } from '@/metrics'
import { DETAIL, type DetailKey } from '@/pages'

export function DetailPage({ page, data, month, filters }: { page: DetailKey; data: Data; month: string; filters: Filters }) {
  const { metrics, extras } = DETAIL[page]
  const filtered = Object.keys(filters).length > 0
  const shown = useMemo(() => filterData(data, filters), [data, filters])
  const table = page === 'suppliers' ? 'purchases' : 'orders'

  const period = `${shortMonth(lastTwelve(month)[0])}–${shortMonth(month)}`
  const bars = (title: string, field: string, metric: keyof typeof METRICS) => (
    <Panel title={title} note={period}><BreakdownChart rows={breakdown(shown, table, field, metric, month)} /></Panel>
  )
  const card = (metric: keyof typeof METRICS) => ({ metric, data: shown, month, filtered })

  return (
    <>
      <section aria-label="Headline numbers" className="grid grid-cols-3 gap-3.5">
        {metrics.map((k) => (
          <MetricCard key={k} {...card(k)}><TrendChart metric={k} data={shown} month={month} showTarget={!filtered} /></MetricCard>
        ))}
        <div className="grid gap-3.5">{extras.map((k) => <MetricCard key={k} {...card(k)} />)}</div>
      </section>

      <section aria-label="Last 12 months" className="-mt-1 grid flex-1 grid-cols-3 gap-3.5">
        {page === 'sales' && (
          <>
            {bars('Margin by category', 'category', 'margin')}
            <Panel title="Products by profit, lowest first" note={period} className="col-span-2">
              <ProductTable data={shown} month={month} />
            </Panel>
          </>
        )}
        {page === 'orders' && (
          <>
            {bars('On-time rate by carrier', 'carrier', 'onTimeShipping')}
            {bars('On-time rate by shipping mode', 'mode', 'onTimeShipping')}
            {bars('Cancellation rate by country', 'country', 'cancellations')}
          </>
        )}
        {page === 'suppliers' && (
          <>
            {bars('On-time rate by region', 'region', 'supplierOnTime')}
            <Panel title="Suppliers by on-time rate, lowest first" note={period} className="col-span-2">
              <SupplierTable data={shown} month={month} />
              {month <= LAST_SUPPLIER_MONTH && (
                <p className="text-[13px] text-muted-foreground">
                  “Few orders” means fewer than 5 due. They are listed last, because one late delivery moves their rate too much.
                </p>
              )}
            </Panel>
          </>
        )}
      </section>
    </>
  )
}
