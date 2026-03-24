import type { GameStateResponse } from '~/lib/types'
import { formatScore } from '~/lib/utils'
import { PanelShell } from '~/components/panel-shell'

export function FeaturePanel({ state }: { state: GameStateResponse }) {
  const evaluation = state.analysis.evaluation

  return (
    <PanelShell title="Evaluation" subtitle="How the position score is assembled">
      <div className="grid gap-3">
        {evaluation.heuristic_contributions.map((item) => (
          <div key={item.feature} className="rounded-2xl border border-white/10 bg-white/5 p-4">
            <div className="flex items-center justify-between gap-4">
              <p className="font-semibold text-white">{item.feature}</p>
              <p className="text-cyan-200">{formatScore(item.contribution)}</p>
            </div>
            <p className="mt-2 text-sm text-slate-400">
              weight {item.weight}, value {item.feature_value}
            </p>
          </div>
        ))}
      </div>
    </PanelShell>
  )
}
