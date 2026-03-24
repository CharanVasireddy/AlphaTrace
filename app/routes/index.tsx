import { startTransition, useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createRoute } from '@tanstack/react-router'
import { agentMove, autoPlay, fetchKnowledge, fetchState, playMove, resetGame } from '~/lib/api'
import type { SearchOptions } from '~/lib/types'
import { ControlPanel } from '~/components/control-panel'
import { ExplanationPanel } from '~/components/explanation-panel'
import { FeaturePanel } from '~/components/feature-panel'
import { GameBoardPanel } from '~/components/game-board-panel'
import { KnowledgePanel } from '~/components/knowledge-panel'
import { MetricsStrip } from '~/components/metrics-strip'
import { TreeVisualizationPanel } from '~/components/tree-visualization-panel'
import { rootRoute } from '~/routes/__root'

const defaultSearch: SearchOptions = {
  max_depth: 6,
  use_alpha_beta: true,
  auto_play_limit: 16,
  include_tree: true,
}

export const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/',
  component: IndexPage,
})

function IndexPage() {
  const [search, setSearch] = useState<SearchOptions>(defaultSearch)
  const [stepIndex, setStepIndex] = useState(0)
  const [speedMs, setSpeedMs] = useState(560)
  const queryClient = useQueryClient()

  const stateQuery = useQuery({
    queryKey: ['state', search],
    queryFn: () => fetchState(search),
    retry: false,
  })

  const knowledgeQuery = useQuery({
    queryKey: ['knowledge'],
    queryFn: fetchKnowledge,
    retry: false,
  })

  useEffect(() => {
    setStepIndex(0)
  }, [stateQuery.data?.analysis.search.steps.length, search.max_depth, search.use_alpha_beta])

  useEffect(() => {
    const stepCount = stateQuery.data?.analysis.search.steps.length ?? 0
    if (stepCount <= 1 || stepIndex >= stepCount - 1) {
      return
    }
    const timer = window.setTimeout(() => {
      setStepIndex((current) => Math.min(current + 1, stepCount - 1))
    }, speedMs)
    return () => window.clearTimeout(timer)
  }, [speedMs, stateQuery.data?.analysis.search.steps.length, stepIndex])

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['state'] })
  }

  const mutation = useMutation({
    mutationFn: async (action: () => Promise<unknown>) => action(),
    onSuccess: () => refresh(),
  })

  const state = stateQuery.data
  const knowledge = knowledgeQuery.data
  const pageError =
    stateQuery.error instanceof Error
      ? stateQuery.error.message
      : knowledgeQuery.error instanceof Error
        ? knowledgeQuery.error.message
        : mutation.error instanceof Error
          ? mutation.error.message
          : null

  if (pageError) {
    return (
      <main className="min-h-screen bg-base text-white">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(83,167,255,0.18),transparent_35%),radial-gradient(circle_at_top_right,rgba(255,141,58,0.18),transparent_32%),linear-gradient(180deg,#06111f,#040913)]" />
        <div className="relative mx-auto flex min-h-screen max-w-5xl items-center justify-center px-4 py-10">
          <div className="panel-glass w-full max-w-2xl">
            <p className="text-xs uppercase tracking-[0.3em] text-rose-200/80">Connection Error</p>
            <h1 className="mt-4 font-display text-3xl font-bold text-white">The tutor UI could not load its backend data.</h1>
            <p className="mt-4 text-sm leading-7 text-slate-300">{pageError}</p>
            <div className="mt-6 rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-300">
              <p>Check that the backend is running at <code>http://127.0.0.1:8000</code>.</p>
              <p className="mt-2">Try opening <code>http://127.0.0.1:8000/health</code> in your browser.</p>
              <p className="mt-2">After fixing the backend, refresh this page.</p>
            </div>
          </div>
        </div>
      </main>
    )
  }

  if (stateQuery.isLoading || knowledgeQuery.isLoading || !state || !knowledge) {
    return (
      <main className="min-h-screen bg-base text-white">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(83,167,255,0.18),transparent_35%),radial-gradient(circle_at_top_right,rgba(255,141,58,0.18),transparent_32%),linear-gradient(180deg,#06111f,#040913)]" />
        <div className="relative mx-auto flex min-h-screen max-w-5xl items-center justify-center px-4 py-10">
          <div className="panel-glass w-full max-w-2xl">
            <p className="text-xs uppercase tracking-[0.3em] text-cyan-200/80">Loading</p>
            <h1 className="mt-4 font-display text-3xl font-bold text-white">Loading tutor platform...</h1>
            <p className="mt-4 text-sm leading-7 text-slate-300">
              The frontend is requesting the current board state and markdown knowledge from the backend.
            </p>
          </div>
        </div>
      </main>
    )
  }

  const stepsLength = state.analysis.search.steps.length

  return (
    <main className="min-h-screen bg-base text-white">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(83,167,255,0.18),transparent_35%),radial-gradient(circle_at_top_right,rgba(255,141,58,0.18),transparent_32%),linear-gradient(180deg,#06111f,#040913)]" />
      <div className="pointer-events-none absolute inset-0 bg-grid bg-[size:26px_26px] opacity-[0.08]" />

      <div className="relative mx-auto flex max-w-[1680px] flex-col gap-6 px-4 py-8 md:px-8">
        <header className="grid gap-4 xl:grid-cols-[1.4fr_0.8fr]">
          <div className="panel-glass">
            <p className="text-xs uppercase tracking-[0.34em] text-cyan-200/70">Alpha-Beta Tutor Platform</p>
            <h1 className="mt-4 max-w-4xl font-display text-4xl font-bold leading-tight text-white md:text-6xl">
              Intelligent search, vivid pruning traces, and an agent that teaches every cutoff.
            </h1>
            <p className="mt-4 max-w-3xl text-base leading-7 text-slate-300 md:text-lg">
              Explore the numerical board as a living search tree. Flip between minimax and alpha-beta pruning, replay
              every expansion, and ground the evaluation in a markdown knowledge base the agent can explain.
            </p>
          </div>
          <ControlPanel
            search={search}
            speedMs={speedMs}
            onSpeedChange={setSpeedMs}
            onSearchChange={(next) => startTransition(() => setSearch(next))}
            onReset={() => mutation.mutate(() => resetGame(search))}
            onAgentMove={() => mutation.mutate(() => agentMove(search))}
            onAutoPlay={() => mutation.mutate(() => autoPlay(search))}
            onStepChange={setStepIndex}
            currentStep={stepIndex}
            maxStep={stepsLength}
            pending={mutation.isPending}
          />
        </header>

        <MetricsStrip state={state} />

        <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
          <div className="grid gap-6">
            <GameBoardPanel state={state} onMove={(index) => mutation.mutate(() => playMove(index, search))} pending={mutation.isPending} />
            <ExplanationPanel state={state} stepIndex={stepIndex} />
            <FeaturePanel state={state} />
          </div>
          <TreeVisualizationPanel state={state} stepIndex={stepIndex} />
        </div>

        <KnowledgePanel knowledge={knowledge} state={state} />
      </div>
    </main>
  )
}
