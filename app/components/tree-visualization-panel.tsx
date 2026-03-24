import { useMemo } from 'react'
import { Background, Controls, ReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { GameStateResponse } from '~/lib/types'
import { highlightedNodeIdFromSteps, searchTreeToFlow } from '~/lib/tree'
import { PanelShell } from '~/components/panel-shell'

type TreeVisualizationPanelProps = {
  state: GameStateResponse
  stepIndex: number
}

export function TreeVisualizationPanel({ state, stepIndex }: TreeVisualizationPanelProps) {
  const steps = state.analysis.search.steps
  const highlightedNodeId = highlightedNodeIdFromSteps(steps, stepIndex)
  const flow = useMemo(
    () => searchTreeToFlow(state.analysis.search.tree, highlightedNodeId),
    [state.analysis.search.tree, highlightedNodeId],
  )
  const activeStep = steps[stepIndex]

  return (
    <PanelShell
      title="Search Tree"
      subtitle={activeStep ? activeStep.message : 'Step through expansion, propagation, and pruning'}
      className="min-h-[640px]"
    >
      <div className="h-[560px] overflow-hidden rounded-[28px] border border-white/10 bg-slate-950/70">
        <ReactFlow nodes={flow.nodes} edges={flow.edges} fitView minZoom={0.2} maxZoom={1.3}>
          <Background color="#14314a" gap={28} />
          <Controls position="bottom-right" />
        </ReactFlow>
      </div>
      <div className="grid gap-3 md:grid-cols-4">
        <LegendChip label="MAX" color="bg-amber-400" />
        <LegendChip label="MIN" color="bg-sky-400" />
        <LegendChip label="Best Path" color="bg-emerald-400" />
        <LegendChip label="Pruned" color="bg-slate-500" />
      </div>
    </PanelShell>
  )
}

function LegendChip({ label, color }: { label: string; color: string }) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-200">
      <span className={`h-3 w-3 rounded-full ${color}`} />
      {label}
    </div>
  )
}
