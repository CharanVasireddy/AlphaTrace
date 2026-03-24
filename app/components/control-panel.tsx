import type { ReactNode } from 'react'
import { Bot, Play, RotateCcw, Sparkles, Split } from 'lucide-react'
import type { SearchOptions } from '~/lib/types'
import { PanelShell } from '~/components/panel-shell'

type ControlPanelProps = {
  search: SearchOptions
  speedMs: number
  onSpeedChange: (value: number) => void
  onSearchChange: (next: SearchOptions) => void
  onReset: () => void
  onAgentMove: () => void
  onAutoPlay: () => void
  onStepChange: (value: number) => void
  currentStep: number
  maxStep: number
  pending?: boolean
}

export function ControlPanel(props: ControlPanelProps) {
  const { search, speedMs, onSpeedChange, onSearchChange, onReset, onAgentMove, onAutoPlay, onStepChange, currentStep, maxStep, pending } = props

  return (
    <PanelShell title="Controls" subtitle="Tune depth, mode, and replay">
      <div className="grid gap-3 md:grid-cols-2">
        <ActionButton icon={<RotateCcw size={16} />} label="Reset" onClick={onReset} pending={pending} />
        <ActionButton icon={<Bot size={16} />} label="Agent Move" onClick={onAgentMove} pending={pending} />
        <ActionButton icon={<Play size={16} />} label="Auto Play" onClick={onAutoPlay} pending={pending} />
        <ActionButton
          icon={<Split size={16} />}
          label={search.use_alpha_beta ? 'Alpha-Beta On' : 'Minimax Mode'}
          onClick={() => onSearchChange({ ...search, use_alpha_beta: !search.use_alpha_beta })}
          pending={pending}
        />
      </div>

      <label className="space-y-3">
        <div className="flex items-center justify-between text-sm text-slate-300">
          <span>Search Depth</span>
          <span className="rounded-full border border-cyan-400/30 px-3 py-1 text-cyan-200">{search.max_depth}</span>
        </div>
        <input
          type="range"
          min={1}
          max={10}
          value={search.max_depth}
          onChange={(event) => onSearchChange({ ...search, max_depth: Number(event.target.value) })}
          className="range-input"
        />
      </label>

      <label className="space-y-3">
        <div className="flex items-center justify-between text-sm text-slate-300">
          <span>Replay Step</span>
          <span className="rounded-full border border-white/10 px-3 py-1 text-slate-200">
            {Math.min(currentStep + 1, maxStep)}/{Math.max(maxStep, 1)}
          </span>
        </div>
        <input
          type="range"
          min={0}
          max={Math.max(maxStep - 1, 0)}
          value={Math.min(currentStep, Math.max(maxStep - 1, 0))}
          onChange={(event) => onStepChange(Number(event.target.value))}
          className="range-input"
        />
      </label>

      <label className="space-y-3">
        <div className="flex items-center justify-between text-sm text-slate-300">
          <span>Visualization Speed</span>
          <span className="rounded-full border border-white/10 px-3 py-1 text-slate-200">{speedMs} ms</span>
        </div>
        <input
          type="range"
          min={120}
          max={1400}
          step={40}
          value={speedMs}
          onChange={(event) => onSpeedChange(Number(event.target.value))}
          className="range-input"
        />
      </label>

      <div className="rounded-2xl border border-amber-400/20 bg-amber-400/8 p-4 text-sm text-amber-100">
        <div className="flex items-center gap-2 font-semibold">
          <Sparkles size={16} />
          Teaching mode
        </div>
        <p className="mt-2 text-amber-50/80">
          Turn pruning off to compare raw minimax expansion versus alpha-beta cutoffs on the same position.
        </p>
      </div>
    </PanelShell>
  )
}

function ActionButton({
  icon,
  label,
  onClick,
  pending,
}: {
  icon: ReactNode
  label: string
  onClick: () => void
  pending?: boolean
}) {
  return (
    <button
      type="button"
      disabled={pending}
      onClick={onClick}
      className="flex items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/[0.06] px-4 py-3 text-sm font-semibold text-white transition hover:border-cyan-400/50 hover:bg-cyan-300/10 disabled:opacity-50"
    >
      {icon}
      {label}
    </button>
  )
}
