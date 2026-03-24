export type LegalMove = {
  index: number
  notation: string
  value: number
}

export type SearchStep = {
  kind: string
  node_id: string
  parent_id: string | null
  depth: number
  alpha: number | null
  beta: number | null
  score: number | null
  move: string | null
  message: string
  pruned_moves: string[]
}

export type SearchTreeNode = {
  id: string
  label: string
  role: 'max' | 'min' | 'pruned' | 'root'
  depth: number
  alpha: number | null
  beta: number | null
  score: number | null
  move: string | null
  best_path: boolean
  pruned: boolean
  terminal: boolean
  expanded: boolean
  cutoff: boolean
  children: SearchTreeNode[]
}

export type SearchOptions = {
  max_depth: number
  use_alpha_beta: boolean
  auto_play_limit: number
  include_tree: boolean
}

export type EvaluationPayload = {
  score: number
  features: Record<string, number>
  perspective: string
  heuristic_contributions: Array<{
    feature: string
    weight: number
    feature_value: number
    contribution: number
  }>
  rule_applications: Array<{
    rule: string
    feature: string
    feature_value: number
    active: boolean
    delta: number
  }>
}

export type PlanPayload = {
  goal: string
  strategy: string[]
  memory_state: Record<string, unknown>
  outcome: Record<string, unknown>
}

export type GameStateResponse = {
  board: number[]
  max_score: number
  min_score: number
  is_max_turn: boolean
  turn: 'MAX' | 'MIN'
  is_terminal: boolean
  legal_moves: LegalMove[]
  move_history: string[]
  winner: string | null
  last_action?: string | null
  auto_play_moves?: string[]
  knowledge_path: string
  analysis: {
    best_move: string | null
    score: number
    evaluation: EvaluationPayload
    search: {
      algorithm: string
      best_move: string | null
      best_score: number
      metrics: Record<string, number>
      steps: SearchStep[]
      tree: SearchTreeNode
    }
    plan: PlanPayload
  }
  explanation: {
    summary: string
    best_move: string | null
    why_pruned: Array<{
      node_id: string
      message: string
      pruned_moves: string[]
    }>
    evaluation: EvaluationPayload
    memory: {
      loaded_files: string[]
      last_best_move: string | null
      recent_explanations: string[]
    }
    plan: PlanPayload
  }
}

export type KnowledgeResponse = {
  knowledge_path: string
  heuristics: Record<string, number>
  constraints: Record<string, string>
  rules: string[]
  sections: Record<string, string[]>
  raw_markdown: string
  tooltips: Array<{
    type: string
    label: string
    description: string
  }>
}
