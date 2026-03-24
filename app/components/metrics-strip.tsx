import type { GameStateResponse } from '~/lib/types'
import { formatScore } from '~/lib/utils'

export function MetricsStrip({ state }: { state: GameStateResponse }) {
  const metrics = state.analysis.search.metrics
  const items = [
    ['Algorithm', state.analysis.search.algorithm],
    ['Best Score', formatScore(state.analysis.search.best_score)],
    ['Nodes', metrics.nodes_explored],
    ['Pruned', metrics.pruned_nodes],
    ['Cutoffs', metrics.cutoffs],
    ['Time', `${metrics.elapsed_ms} ms`],
  ]

  return (
    <div className="grid gap-3 md:grid-cols-6">
      {items.map(([label, value]) => (
        <div key={label} className="rounded-2xl border border-white/8 bg-white/5 px-4 py-3">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{label}</p>
          <p className="mt-2 text-lg font-semibold text-white">{value}</p>
        </div>
      ))}
    </div>
  )
}
