import type { ReactNode } from 'react'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatValue, percent, whole } from '@/format'
import { productRanking, supplierTable, type Data } from '@/metrics'

const NUMBER = 'text-right tabular-nums'

/** A long table that scrolls inside its card. It takes focus so the arrow keys can scroll it. The height cuts a row in half to show there is more. */
function Scroll({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div
      role="region"
      aria-label={label}
      tabIndex={0}
      className="h-[21.25rem] grow overflow-y-auto rounded-md outline-none focus-visible:ring-3 focus-visible:ring-ring [&_[data-slot=table-container]]:overflow-visible [&_td]:h-[41px] [&_td]:px-2.5 [&_td]:py-0 [&_td]:font-medium [&_th]:sticky [&_th]:top-0 [&_th]:z-10 [&_th]:h-8 [&_th]:bg-[#f0f2f3] [&_th]:px-2.5 [&_th]:text-[13px] [&_th]:text-muted-foreground [&_tr]:border-foreground/12"
    >
      {children}
    </div>
  )
}

// Names repeat, so the ID is always shown beside them.
const Name = ({ id, name }: { id: string; name: string }) => (
  <TableCell>{name} <span className="text-muted-foreground">{id}</span></TableCell>
)

export function ProductTable({ data, month }: { data: Data; month: string }) {
  return (
    <Scroll label="Products by profit">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Product</TableHead><TableHead>Category</TableHead>
            <TableHead className="text-right">Revenue</TableHead><TableHead className="text-right">Profit</TableHead>
            <TableHead className="text-right">Margin</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {productRanking(data, month).map((p) => (
            <TableRow key={p.id}>
              <Name id={p.id} name={p.name} />
              <TableCell>{p.category}</TableCell>
              <TableCell className={NUMBER}>{whole(p.revenue)}</TableCell>
              <TableCell className={NUMBER}>{whole(p.profit).replace('-', '−')}</TableCell>
              <TableCell className={NUMBER}>{formatValue('rate', p.margin).replace('-', '−')}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Scroll>
  )
}

export function SupplierTable({ data, month }: { data: Data; month: string }) {
  const rows = supplierTable(data, month)
  if (!rows) return <p className="text-3xl font-medium text-muted-foreground">No data</p>
  return (
    <Scroll label="Suppliers by on-time rate">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Supplier</TableHead><TableHead>Region</TableHead>
            <TableHead className="text-right">Orders due</TableHead><TableHead className="text-right">On-time rate</TableHead>
            <TableHead className="text-right">Spend placed</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((s) => (
            <TableRow key={s.id}>
              <Name id={s.id} name={s.name} />
              <TableCell>{s.region}</TableCell>
              <TableCell className={NUMBER}>
                {s.few && <Badge variant="secondary" className="mr-2">few orders</Badge>}{s.due}
              </TableCell>
              <TableCell className={NUMBER}>{s.onTime === null ? '–' : percent(s.onTime)}</TableCell>
              <TableCell className={NUMBER}>{whole(s.spend ?? 0)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Scroll>
  )
}
