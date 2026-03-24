const boardEl = document.getElementById("board");
const turnBadgeEl = document.getElementById("turnBadge");
const maxScoreEl = document.getElementById("maxScore");
const minScoreEl = document.getElementById("minScore");
const evaluationEl = document.getElementById("evaluation");
const bestMoveEl = document.getElementById("bestMove");
const statusLineEl = document.getElementById("statusLine");
const resultBoxEl = document.getElementById("resultBox");
const pruningGraphEl = document.getElementById("pruningGraph");
const graphSummaryEl = document.getElementById("graphSummary");
const resetBtn = document.getElementById("resetBtn");
const agentBtn = document.getElementById("agentBtn");
const autoBtn = document.getElementById("autoBtn");
const SVG_NS = "http://www.w3.org/2000/svg";

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Request failed: ${response.status}`);
  }
  return data;
}

function setBusy(isBusy) {
  for (const button of [resetBtn, agentBtn, autoBtn]) {
    button.disabled = isBusy;
  }
}

function render(state) {
  turnBadgeEl.textContent = state.turn;
  maxScoreEl.textContent = state.max_score;
  minScoreEl.textContent = state.min_score;
  evaluationEl.textContent = state.evaluation >= 0 ? `+${state.evaluation}` : `${state.evaluation}`;
  bestMoveEl.textContent = state.best_move || "-";

  const statusBits = [];
  if (state.last_action) {
    statusBits.push(state.last_action);
  }
  if (state.is_terminal) {
    statusBits.push(state.winner === "Draw" ? "Game finished as a draw." : `${state.winner} wins.`);
  } else {
    statusBits.push(`${state.turn} to move.`);
  }
  statusLineEl.textContent = statusBits.join(" ");

  resultBoxEl.textContent = [
    `turn        ${state.turn}`,
    `evaluation  ${state.evaluation >= 0 ? `+${state.evaluation}` : state.evaluation}`,
    `best_move   ${state.best_move || "-"}`,
    `winner      ${state.winner || "-"}`,
    state.move_history.length ? `history      ${state.move_history.join(" | ")}` : "history      -",
  ].join("\n");

  const legalMoves = new Set(state.legal_moves);
  boardEl.innerHTML = "";
  state.board.forEach((value, index) => {
    const cell = document.createElement("button");
    cell.className = `cell ${value > 0 ? "" : "empty"} ${legalMoves.has(index) && !state.is_terminal ? "playable" : ""}`.trim();
    cell.type = "button";
    cell.disabled = !legalMoves.has(index) || state.is_terminal;
    cell.innerHTML = `
      <span class="cell-index">cell ${index}</span>
      <span class="cell-value">${value}</span>
    `;
    cell.addEventListener("click", () => playMove(index));
    boardEl.appendChild(cell);
  });

  renderPruningGraph(state);
}

function renderPruningGraph(state) {
  const rawGraph = state.pruning_graph || null;
  pruningGraphEl.innerHTML = "";

  if (!rawGraph || !rawGraph.children || !rawGraph.children.length) {
    const empty = svgEl("text", { x: 40, y: 50, class: "graph-empty" });
    empty.textContent = "No pruning graph available for this position.";
    pruningGraphEl.appendChild(empty);
    return;
  }

  const graph = normalizeGraphForDisplay(rawGraph);
  const layout = computeTreeLayout(graph);
  const width = 960;
  const height = 560;
  pruningGraphEl.setAttribute("viewBox", `0 0 ${width} ${height}`);
  pruningGraphEl.setAttribute("preserveAspectRatio", "xMidYMid meet");
  pruningGraphEl.style.width = "100%";
  pruningGraphEl.style.height = "auto";
  graphSummaryEl.textContent = buildGraphSummary(graph);
  drawTree(layout.root, width, height);

  function drawEdge(x1, y1, x2, y2, extraClass = "") {
    const edge = svgEl("line", {
      x1,
      y1,
      x2,
      y2,
      class: `graph-edge ${extraClass}`.trim(),
    });
    pruningGraphEl.appendChild(edge);
  }

  function drawPruneMark(x, y) {
    pruningGraphEl.appendChild(svgEl("line", { x1: x - 8, y1: y - 8, x2: x + 8, y2: y + 8, class: "graph-x" }));
    pruningGraphEl.appendChild(svgEl("line", { x1: x + 8, y1: y - 8, x2: x - 8, y2: y + 8, class: "graph-x" }));
  }

  function drawTree(rootNode, svgWidth, svgHeight) {
    const leftPad = 78;
    const topPad = 44;
    const usableWidth = svgWidth - leftPad - 30;
    const usableHeight = svgHeight - topPad - 34;
    const scaleX = usableWidth / Math.max(rootNode.width, 1);
    const scaleY = usableHeight / Math.max(rootNode.height, 1);
    const group = svgEl("g", { transform: `translate(${leftPad} ${topPad}) scale(${scaleX} ${scaleY})` });
    pruningGraphEl.appendChild(group);

    const levelBand = svgEl("g", {});
    group.appendChild(levelBand);
    for (let depth = 0; depth <= rootNode.maxDepth; depth += 1) {
      const y = depth * rootNode.verticalGap + 12;
      const label = svgEl("text", { x: 0, y, class: "level-label" });
      label.textContent = depth === rootNode.maxDepth ? "Leaves" : `Depth ${depth}`;
      levelBand.appendChild(label);
    }

    rootNode.edges.forEach((edge) => {
      const line = svgEl("path", {
        d: `M ${edge.from.x} ${edge.from.y} C ${edge.from.x} ${(edge.from.y + edge.to.y) / 2}, ${edge.to.x} ${(edge.from.y + edge.to.y) / 2}, ${edge.to.x} ${edge.to.y}`,
        class: `graph-edge ${edge.kind}`.trim(),
      });
      group.appendChild(line);
      if (edge.kind === "pruned") {
        drawPruneMark((edge.from.x + edge.to.x) / 2, (edge.from.y + edge.to.y) / 2);
      }
    });

    rootNode.nodes.forEach((node) => {
      const isBox = node.pruned || node.terminal;
      if (isBox) {
        const rect = svgEl("rect", {
          x: node.x - 22,
          y: node.y - 18,
          width: 44,
          height: 36,
          rx: 6,
          class: `node-circle ${node.role}`,
        });
        group.appendChild(rect);
      } else {
        const circle = svgEl("circle", {
          cx: node.x,
          cy: node.y,
          r: node.depth === 0 ? 28 : 24,
          class: `node-circle ${node.role}`,
        });
        group.appendChild(circle);
      }

      const text = svgEl("text", {
        x: node.x,
        y: node.y,
        class: "node-text",
      });
      text.textContent = node.shortLabel;
      group.appendChild(text);

      if (node.score !== null && node.score !== undefined) {
        const score = svgEl("text", {
          x: node.x + (node.depth === 0 ? 34 : 30),
          y: node.y + 4,
          class: "node-score",
        });
        score.textContent = compactScore(node.score);
        group.appendChild(score);
      }

      if (node.alpha !== null && node.alpha !== undefined && node.beta !== null && node.beta !== undefined && !node.pruned && node.depth < 2) {
        const windowText = svgEl("text", {
          x: node.x + (node.depth === 0 ? 34 : 30),
          y: node.y + 20,
          class: "node-window",
        });
        windowText.textContent = `${compactScore(node.alpha)}/${compactScore(node.beta)}`;
        group.appendChild(windowText);
      }
    });
  }
}

function normalizeGraphForDisplay(graph) {
  const MAX_ROOT_CHILDREN = 3;
  const MAX_EXPLORED_CHILDREN = 2;
  const MAX_PRUNED_CHILDREN = 2;

  function cloneNode(node, depth = 0) {
    const children = Array.isArray(node.children) ? node.children : [];
    const explored = children.filter((child) => !child.pruned);
    const pruned = children.filter((child) => child.pruned);

    let chosenExplored = explored;
    if (depth === 0 && explored.length > MAX_ROOT_CHILDREN) {
      const best = explored.filter((child) => child.best_path);
      const others = explored.filter((child) => !child.best_path).slice(0, MAX_ROOT_CHILDREN - best.length);
      chosenExplored = [...best, ...others].slice(0, MAX_ROOT_CHILDREN);
      const hidden = explored.length - chosenExplored.length;
      if (hidden > 0) {
        chosenExplored.push(makeSummaryNode(`+${hidden} more root branches`, "pruned", depth + 1));
      }
    } else if (depth > 0 && explored.length > MAX_EXPLORED_CHILDREN) {
      const best = explored.filter((child) => child.best_path);
      const others = explored.filter((child) => !child.best_path).slice(0, Math.max(0, MAX_EXPLORED_CHILDREN - best.length));
      chosenExplored = [...best, ...others].slice(0, MAX_EXPLORED_CHILDREN);
      const hidden = explored.length - chosenExplored.length;
      if (hidden > 0) {
        chosenExplored.push(makeSummaryNode(`+${hidden} explored`, node.role === "max" ? "min" : "max", depth + 1));
      }
    }

    let chosenPruned = pruned;
    if (pruned.length > MAX_PRUNED_CHILDREN) {
      chosenPruned = pruned.slice(0, MAX_PRUNED_CHILDREN);
      chosenPruned.push(makeSummaryNode(`+${pruned.length - MAX_PRUNED_CHILDREN} pruned`, "pruned", depth + 1));
    }

    return {
      ...node,
      children: [...chosenExplored.map((child) => cloneNode(child, depth + 1)), ...chosenPruned.map((child) => cloneNode(child, depth + 1))],
    };
  }

  return cloneNode(graph);
}

function makeSummaryNode(label, role, depth) {
  return {
    label,
    move: label,
    role,
    depth,
    score: null,
    alpha: null,
    beta: null,
    pruned: role === "pruned",
    terminal: false,
    children: [],
  };
}

function computeTreeLayout(graph) {
  const horizontalGap = 82;
  const verticalGap = 116;
  const nodes = [];
  const edges = [];

  function leafCount(node) {
    if (!node.children || !node.children.length) {
      return 1;
    }
    return node.children.reduce((sum, child) => sum + leafCount(child), 0);
  }

  function walk(node, depth, startX, parent = null) {
    const leaves = leafCount(node);
    const width = leaves * horizontalGap;
    const x = startX + width / 2;
    const y = depth * verticalGap + 12;
    const viewNode = {
      x,
      y,
      depth,
      role: node.role || "pruned",
      score: node.score,
      alpha: node.alpha,
      beta: node.beta,
      pruned: Boolean(node.pruned),
      terminal: Boolean(node.terminal),
      moveLabel: compactMoveLabel(node.label || node.move || "ROOT"),
      shortLabel: makeNodeToken(node, depth),
    };
    nodes.push(viewNode);
    let cursor = startX;
    let maxDepth = depth;
    if (parent) {
      edges.push({
        from: parent,
        to: viewNode,
        kind: node.pruned ? "pruned" : node.best_path ? "best" : "",
      });
    }
    (node.children || []).forEach((child) => {
      const childLeaves = leafCount(child);
      const childResult = walk(child, depth + 1, cursor, viewNode);
      cursor += childLeaves * horizontalGap;
      maxDepth = Math.max(maxDepth, childResult.maxDepth);
    });
    return { width, maxDepth };
  }

  const result = walk(graph, 0, 0);
  return {
    width: Math.max(result.width + 40, 760),
    height: (result.maxDepth + 1) * verticalGap,
    root: { nodes, edges, maxDepth: result.maxDepth, width: Math.max(result.width + 40, 760), height: (result.maxDepth + 1) * verticalGap, verticalGap },
  };
}

function svgEl(tag, attrs) {
  const el = document.createElementNS(SVG_NS, tag);
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, String(value)));
  return el;
}

function roleClass(turn) {
  return turn === "MAX" ? "max" : "min";
}

function formatScore(score) {
  return score > 0 ? `+${score}` : `${score}`;
}

function compactMoveLabel(label) {
  if (label === "ROOT") {
    return "ROOT";
  }
  if (label.startsWith("+")) {
    return label;
  }
  const match = /CLAIM\[(\d),(\d)\]=(\d+)/.exec(label);
  if (!match) {
    return label;
  }
  return `${match[1]}${match[2]}:${match[3]}`;
}

function makeNodeToken(node, depth) {
  if (depth === 0) {
    return "A";
  }
  if ((node.label || "").startsWith("+")) {
    return "+";
  }
  if (node.pruned) {
    const valueMatch = /=(\d+)/.exec(node.label || node.move || "");
    return valueMatch ? valueMatch[1] : "X";
  }
  const moveMatch = /\[(\d),(\d)\]/.exec(node.label || node.move || "");
  if (moveMatch) {
    return depth === 1 ? `${moveMatch[1]}${moveMatch[2]}` : `${moveMatch[2]}`;
  }
  return depth > 2 ? "T" : "N";
}

function compactScore(score) {
  if (score === null || score === undefined) {
    return "";
  }
  if (Math.abs(score) >= 1000) {
    return `${Math.round(score / 100) / 10}k`;
  }
  return `${score > 0 ? "+" : ""}${score}`;
}

function buildGraphSummary(graph) {
  const top = (graph.children || []).map((child) => child.label).slice(0, 3);
  return top.length ? `Visible branches: ${top.join(" | ")}` : "Visible branches: none";
}

async function refresh() {
  const state = await request("/api/state");
  render(state);
}

async function playMove(index) {
  await withAction(async () => {
    const state = await request("/api/move", {
      method: "POST",
      body: JSON.stringify({ index }),
    });
    render(state);
  });
}

async function runAgentMove() {
  await withAction(async () => {
    const state = await request("/api/agent-move", { method: "POST" });
    render(state);
  });
}

async function resetGame() {
  await withAction(async () => {
    const state = await request("/api/reset", { method: "POST" });
    render(state);
  });
}

async function autoFinish() {
  await withAction(async () => {
    const state = await request("/api/autoplay", { method: "POST" });
    render(state);
  });
}

async function withAction(action) {
  try {
    setBusy(true);
    await action();
  } catch (error) {
    statusLineEl.textContent = error.message;
  } finally {
    setBusy(false);
  }
}

resetBtn.addEventListener("click", resetGame);
agentBtn.addEventListener("click", runAgentMove);
autoBtn.addEventListener("click", autoFinish);

refresh().catch((error) => {
  statusLineEl.textContent = error.message;
});
