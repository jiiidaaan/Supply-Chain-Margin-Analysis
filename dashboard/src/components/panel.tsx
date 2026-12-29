import type { ComponentProps, ReactNode } from 'react'
import { Card } from '@/components/ui/card'
import { cn } from '@/lib/utils'

/** The frosted card everything sits on. */
export const Glass = ({ className, ...props }: ComponentProps<'div'>) => (
  <Card className={cn('rounded-[22px] border border-white/95 px-6 py-5.5 ring-0', className)} {...props} />
)

/** A frosted card with a title and an optional note on the right. */
export function Panel({ title, note, className, children }: { title: string; note?: string; className?: string; children: ReactNode }) {
  return (
    <Glass data-panel={title} className={className}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className="text-heading font-semibold">{title}</h2>
        {note && <p className="text-[13px] text-muted-foreground">{note}</p>}
      </div>
      {children}
    </Glass>
  )
}
