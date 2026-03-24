import { BrainCircuit } from 'lucide-react'
import type { GameStateResponse } from '~/lib/types'
import { PanelShell } from '~/components/panel-shell'

export function ExplanationPanel({ state, stepIndex }: { state: GameStateResponse; stepIndex: number }) {
  const step = state.analysis.search.steps[stepIndex]

  return (
    <PanelShell title="Agent Explanation" subtitle="Natural-language tutoring from the ADK agent">
      <div className="rounded-[28px] border border-cyan-400/20 bg-cyan-300/8 p-5 text-slate-100">
        <div className="flex items-center gap-2 text-cyan-100">
          <BrainCircuit size={18} />
          <span className="text-sm font-semibold uppercase tracking-[0.22em]">Decision Summary</span>
        </div>
        <p className="mt-4 text-base leading-7 text-slate-100">{state.explanation.summary}</p>
      </div>

      <div className="grid gap-3">
        {step ? (
          <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
            <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Replay Step</p>
            <p className="mt-2 text-sm text-slate-200">{step.message}</p>
          </div>
        ) : null}
        {state.explanation.why_pruned.map((item) => (
          <div key={item.node_id} className="rounded-2xl border border-slate-500/30 bg-slate-500/10 p-4">
            <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Pruning Reason</p>
            <p className="mt-2 text-sm text-slate-200">{item.message}</p>
            {item.pruned_moves.length ? (
              <p className="mt-2 text-xs text-slate-400">Skipped: {item.pruned_moves.join(', ')}</p>
            ) : null}
          </div>
        ))}
      </div>
    </PanelShell>
  )
}
