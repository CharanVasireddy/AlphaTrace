import { motion } from 'framer-motion'
import type { GameStateResponse } from '~/lib/types'
import { cn } from '~/lib/utils'
import { PanelShell } from '~/components/panel-shell'

type GameBoardPanelProps = {
  state: GameStateResponse
  onMove: (index: number) => void
  pending?: boolean
}

function bestMoveIndex(bestMove: string | null) {
  if (!bestMove) return -1
  const match = bestMove.match(/\[(\d),(\d)\]/)
  if (!match) return -1
  const row = Number(match[1])
  const column = Number(match[2])
  return row * 4 + column
}

export function GameBoardPanel({ state, onMove, pending }: GameBoardPanelProps) {
  const highlightedBestMove = bestMoveIndex(state.analysis.best_move)

  return (
    <PanelShell title="Game Board" subtitle={`${state.turn} to move`}>
      <div className="grid grid-cols-4 gap-3">
        {state.board.map((value, index) => {
          const isLegal = state.legal_moves.some((move) => move.index === index)
          const isBest = highlightedBestMove === index
          return (
            <motion.button
              key={`${index}-${value}`}
              whileHover={isLegal ? { y: -4, scale: 1.02 } : undefined}
              whileTap={isLegal ? { scale: 0.96 } : undefined}
              disabled={!isLegal || pending || state.is_terminal}
              onClick={() => onMove(index)}
              className={cn(
                'group relative aspect-square overflow-hidden rounded-2xl border text-left transition',
                isLegal ? 'border-cyan-400/30 bg-slate-950/70 hover:border-cyan-300 hover:bg-slate-900' : 'border-slate-800 bg-slate-950/40 opacity-60',
                isBest ? 'shadow-neon ring-1 ring-cyan-300/60' : '',
              )}
            >
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(83,167,255,0.14),transparent_55%)]" />
              <div className="relative flex h-full flex-col justify-between p-4">
                <span className="text-xs uppercase tracking-[0.24em] text-slate-500">Cell {index + 1}</span>
                <span className="font-display text-4xl font-bold text-white">{value}</span>
                <span className="text-sm text-slate-400">{isBest ? 'Best move' : isLegal ? 'Playable' : 'Claimed'}</span>
              </div>
            </motion.button>
          )
        })}
      </div>

      <div className="grid grid-cols-2 gap-3 text-sm text-slate-300 sm:grid-cols-4">
        <Stat label="MAX" value={state.max_score} />
        <Stat label="MIN" value={state.min_score} />
        <Stat label="Eval" value={state.analysis.evaluation.score} />
        <Stat label="Winner" value={state.winner ?? 'Active'} />
      </div>
    </PanelShell>
  )
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-2xl border border-white/8 bg-white/5 px-4 py-3">
      <p className="text-xs uppercase tracking-[0.22em] text-slate-500">{label}</p>
      <p className="mt-2 text-lg font-semibold text-white">{value}</p>
    </div>
  )
}
