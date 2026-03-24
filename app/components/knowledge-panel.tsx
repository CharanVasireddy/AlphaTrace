import { useMemo } from 'react'
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import type { GameStateResponse, KnowledgeResponse } from '~/lib/types'
import { PanelShell } from '~/components/panel-shell'

export function KnowledgePanel({
  knowledge,
  state,
}: {
  knowledge: KnowledgeResponse
  state: GameStateResponse
}) {
  const html = useMemo(() => DOMPurify.sanitize(marked.parse(knowledge.raw_markdown) as string), [knowledge.raw_markdown])
  const activeRules = state.analysis.evaluation.rule_applications.filter((rule) => rule.active)

  return (
    <PanelShell title="Knowledge Base" subtitle="Markdown-driven heuristics, constraints, and teaching copy">
      <div className="grid gap-4">
        <div className="flex flex-wrap gap-2">
          {activeRules.map((rule) => (
            <span key={rule.rule} className="rounded-full border border-cyan-400/30 bg-cyan-300/10 px-3 py-1 text-xs text-cyan-100">
              Active: {rule.feature} ({rule.delta > 0 ? `+${rule.delta}` : rule.delta})
            </span>
          ))}
        </div>
        <article
          className="knowledge-doc max-h-[480px] overflow-auto rounded-[28px] border border-white/10 bg-slate-950/60 p-6"
          dangerouslySetInnerHTML={{ __html: html }}
        />
      </div>
    </PanelShell>
  )
}
