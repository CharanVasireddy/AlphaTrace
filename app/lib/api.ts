import type { GameStateResponse, KnowledgeResponse, SearchOptions } from '~/lib/types'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    ...init,
  })
  if (!response.ok) {
    const payload = await response.text()
    throw new Error(payload || `Request failed: ${response.status}`)
  }
  return response.json() as Promise<T>
}

export function fetchState(search: SearchOptions): Promise<GameStateResponse> {
  const query = new URLSearchParams({
    max_depth: String(search.max_depth),
    use_alpha_beta: String(search.use_alpha_beta),
  })
  return request<GameStateResponse>(`/api/state?${query.toString()}`)
}

export function resetGame(search: SearchOptions): Promise<GameStateResponse> {
  return request<GameStateResponse>('/api/reset', {
    method: 'POST',
    body: JSON.stringify(search),
  })
}

export function playMove(index: number, search: SearchOptions): Promise<GameStateResponse> {
  return request<GameStateResponse>('/api/move', {
    method: 'POST',
    body: JSON.stringify({ index, search }),
  })
}

export function agentMove(search: SearchOptions): Promise<GameStateResponse> {
  return request<GameStateResponse>('/api/agent-move', {
    method: 'POST',
    body: JSON.stringify(search),
  })
}

export function autoPlay(search: SearchOptions): Promise<GameStateResponse> {
  return request<GameStateResponse>('/api/auto', {
    method: 'POST',
    body: JSON.stringify({ search }),
  })
}

export function fetchKnowledge(): Promise<KnowledgeResponse> {
  return request<KnowledgeResponse>('/api/knowledge')
}
