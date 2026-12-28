import { useMemo } from 'react'
import { ListFilterIcon } from 'lucide-react'
import { FilterSelect } from '@/components/filter-select'
import { Button } from '@/components/ui/button'
import { Popover, PopoverClose, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import type { Data, Filters } from '@/metrics'
import { DETAIL, type DetailKey } from '@/pages'

type Props = { page: DetailKey; data: Data; filters: Filters; onChange: (filters: Filters) => void }

export function FilterMenu({ page, data, filters, onChange }: Props) {
  const controls = DETAIL[page].filters
  const on = Object.keys(filters).length
  const options = useMemo(() => {
    const rows = data[page === 'suppliers' ? 'purchases' : 'orders'] as unknown as Record<string, string>[]
    return DETAIL[page].filters.map(({ field }) => [...new Set(rows.map((r) => r[field]))].sort())
  }, [data, page])

  const setFilter = (field: string, value: string) => {
    const { [field]: _, ...rest } = filters
    onChange(value === 'all' ? rest : { ...rest, [field]: value })
  }

  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          aria-label={on ? `Filters, ${on} on` : 'Filters'}
          title="Filters"
          className="relative size-11 rounded-full border-white bg-white/70 p-0 hover:bg-white aria-expanded:bg-white"
        >
          <ListFilterIcon />
          {on > 0 && (
            <span className="absolute -top-1 -right-1 flex size-5 items-center justify-center rounded-full bg-[#1b1d1f] text-xs font-semibold text-white">{on}</span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" aria-label="Filters" className="grid w-60 gap-2 rounded-3xl p-3 [&_[data-slot=select-trigger]]:w-full [&_[data-slot=select-trigger]]:border-border">
        {controls.map(({ field, label, all }, i) => (
          <FilterSelect
            key={field}
            label={label}
            value={filters[field] ?? 'all'}
            options={[{ value: 'all', label: all }, ...options[i].map((v) => ({ value: v, label: v }))]}
            onChange={(v) => setFilter(field, v)}
          />
        ))}
        {on > 0 && (
          <PopoverClose asChild>
            <Button variant="ghost" className="h-11 rounded-full px-4 text-[15px]" onClick={() => onChange({})}>Clear filters</Button>
          </PopoverClose>
        )}
      </PopoverContent>
    </Popover>
  )
}
