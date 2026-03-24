import type { ReactNode } from 'react'
import { cn } from '~/lib/utils'

type PanelShellProps = {
  title: string
  subtitle?: string
  children: ReactNode
  className?: string
}

export function PanelShell({ title, subtitle, children, className }: PanelShellProps) {
  return (
    <section className={cn('panel-glass flex flex-col gap-4', className)}>
      <header className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.28em] text-slate-400">{title}</p>
          {subtitle ? <h2 className="mt-2 text-lg font-semibold text-white">{subtitle}</h2> : null}
        </div>
      </header>
      {children}
    </section>
  )
}
