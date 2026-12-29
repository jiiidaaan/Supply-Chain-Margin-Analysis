import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { DetailPage } from '@/components/detail-page'
import { FilterMenu } from '@/components/filter-menu'
import { FilterSelect } from '@/components/filter-select'
import { Overview } from '@/components/overview'
import raw from './data.json?raw'
import { longMonth, monthName } from './format'
import { DEFAULT_MONTH, LAST_SUPPLIER_MONTH, load, MONTHS, type Filters } from './metrics'
import { href, NAV, type PageKey } from './pages'

const data = load(raw)

// The page and month live in the address (#/sales?month=2024-03), so links, refresh and the back button all work.
function useRoute() {
  const hash = useSyncExternalStore(
    (changed) => {
      window.addEventListener('hashchange', changed)
      return () => window.removeEventListener('hashchange', changed)
    },
    () => window.location.hash,
  )
  const [path, query] = hash.replace(/^#\/?/, '').split('?')
  const month = new URLSearchParams(query).get('month') ?? ''
  return {
    page: Object.hasOwn(NAV, path) ? (path as PageKey) : 'overview',
    month: MONTHS.includes(month) ? month : DEFAULT_MONTH,
  }
}

export default function App() {
  const { page, month } = useRoute()
  const heading = useRef<HTMLHeadingElement>(null)
  const shown = useRef(page)
  const [filters, setFilters] = useState<Filters>({})
  const [filtersFor, setFiltersFor] = useState(page)
  if (filtersFor !== page) { // each page has its own filters, so changing page clears them
    setFiltersFor(page)
    setFilters({})
  }
  const year = month.slice(0, 4)
  const monthsIn = (y: string) => MONTHS.filter((m) => m.startsWith(y))
  const goTo = (m: string) => { window.location.hash = href(page, m) }
  // 2024 stops at August, so a later month moves to the last one there is.
  const goToYear = (y: string) => goTo(monthsIn(y).find((m) => m.slice(5) === month.slice(5)) ?? monthsIn(y).at(-1)!)

  useEffect(() => {
    document.title = `${NAV[page]} · Supply Chain Health`
    if (shown.current !== page) {
      heading.current?.focus() // tells keyboard and screen reader users that the page changed
      window.scrollTo(0, 0)
    }
    shown.current = page
  }, [page])

  return (
    <div className="flex min-h-screen flex-col gap-4.5 px-7 pt-5 pb-4.5">
      <header className="grid grid-cols-[1fr_auto_1fr] items-center gap-5">
        <span className="text-[clamp(34px,2.95vw,48px)] leading-[1.1] font-semibold tracking-[-0.025em] whitespace-nowrap">Supply Chain Health</span>
        <nav aria-label="Pages" className="flex gap-1 rounded-full bg-[#1b1d1f] p-1.25">
          {(Object.keys(NAV) as PageKey[]).map((p) => (
            <a
              key={p}
              href={href(p, month)}
              aria-current={p === page ? 'page' : undefined}
              className="flex h-11 items-center rounded-full px-4.5 text-[15px] font-medium whitespace-nowrap text-[#e8eaeb] outline-none hover:bg-white/15 focus-visible:ring-3 focus-visible:ring-ring aria-[current=page]:bg-white aria-[current=page]:text-foreground"
            >
              {NAV[p]}
            </a>
          ))}
        </nav>
        <div className="flex justify-end gap-2">
          {page !== 'overview' && <FilterMenu key={page} page={page} data={data} filters={filters} onChange={setFilters} />}
          <FilterSelect label="Month" value={month} options={monthsIn(year).map((m) => ({ value: m, label: monthName(m) }))} onChange={goTo} />
          <FilterSelect
            label="Year"
            value={year}
            options={[...new Set(MONTHS.map((m) => m.slice(0, 4)))].map((y) => ({ value: y, label: y }))}
            onChange={goToYear}
          />
        </div>
      </header>
      <main className="flex flex-1 flex-col gap-4.5">
        <h1 ref={heading} tabIndex={-1} className="sr-only">
          {NAV[page]}, {longMonth(month)}
        </h1>
        {page === 'overview' ? (
          <Overview data={data} month={month} />
        ) : (
          <DetailPage key={page} page={page} data={data} month={month} filters={filters} />
        )}
      </main>
      <div className="flex justify-between gap-5 text-[13px] text-muted-foreground">
        <footer>Synthetic data. Targets are made up.</footer>
        <p role="status">
          {Object.keys(filters).length > 0 && 'Targets are for the whole company, so they are hidden while a filter is on. '}
          {page === 'suppliers' && month > LAST_SUPPLIER_MONTH && `Purchase order data is complete only up to ${longMonth(LAST_SUPPLIER_MONTH)}.`}
        </p>
      </div>
    </div>
  )
}
