import type { Edge, Node } from '@xyflow/react'
import type { SearchStep, SearchTreeNode } from '~/lib/types'

type TreePayload = {
  nodes: Node[]
  edges: Edge[]
}

function roleColor(role: SearchTreeNode['role']) {
  if (role === 'max') return '#ff8d3a'
  if (role === 'min') return '#53a7ff'
  if (role === 'pruned') return '#8492a6'
  return '#36f3c8'
}

export function searchTreeToFlow(tree: SearchTreeNode, highlightedNodeId?: string): TreePayload {
  const nodes: Node[] = []
  const edges: Edge[] = []
  const layerIndex = new Map<number, number>()

  const visit = (node: SearchTreeNode, parentId?: string) => {
    const currentIndex = layerIndex.get(node.depth) ?? 0
    layerIndex.set(node.depth, currentIndex + 1)
    nodes.push({
      id: node.id,
      position: { x: node.depth * 230, y: currentIndex * 145 },
      data: {
        label: node.label,
        role: node.role,
        alpha: node.alpha,
        beta: node.beta,
        score: node.score,
        depth: node.depth,
      },
      style: {
        borderRadius: 18,
        border: `1px solid ${roleColor(node.role)}`,
        background: highlightedNodeId === node.id ? 'rgba(54,243,200,0.18)' : 'rgba(8,17,31,0.9)',
        color: '#ecf4ff',
        width: 184,
        boxShadow: node.best_path ? '0 0 28px rgba(54,243,200,0.25)' : 'none',
      },
    })

    if (parentId) {
      edges.push({
        id: `${parentId}-${node.id}`,
        source: parentId,
        target: node.id,
        animated: node.best_path,
        style: {
          stroke: node.pruned ? '#73839d' : node.best_path ? '#36f3c8' : '#6c85a4',
          strokeDasharray: node.pruned ? '6 6' : undefined,
          strokeWidth: node.best_path ? 2.8 : 1.4,
        },
      })
    }

    for (const child of node.children) {
      visit(child, node.id)
    }
  }

  visit(tree)
  return { nodes, edges }
}

export function highlightedNodeIdFromSteps(steps: SearchStep[], index: number): string | undefined {
  return steps[index]?.node_id
}
