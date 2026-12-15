const canvas = document.getElementById("graphCanvas");
const ctx = canvas.getContext("2d");
const statsEl = document.getElementById("stats");
const statusEl = document.getElementById("graphStatus");
const hoverInfoEl = document.getElementById("hoverInfo");

const algorithmEl = document.getElementById("algorithm");
const showNodesEl = document.getElementById("showNodes");
const showArrowsEl = document.getElementById("showArrows");
const showAllArrowsEl = document.getElementById("showAllArrows");
const animateAlgoEl = document.getElementById("animateAlgo");

const randomBtn = document.getElementById("randomBtn");
const clearBtn = document.getElementById("clearBtn");
const resetViewBtn = document.getElementById("resetViewBtn");

const COS_PARIS = Math.cos((48.8566 * Math.PI) / 180);

let nodeIds = [];
let nodeX = new Float64Array(0);
let nodeY = new Float64Array(0);
let edges = [];
let outEdges = [];
let inEdges = [];
let idToIdx = new Map();

let bounds = { minX: 0, maxX: 1, minY: 0, maxY: 1 };
let view = { scale: 1, offsetX: 0, offsetY: 0 };

let startIdx = null;
let endIdx = null;
let hoverIdx = null;
let pathIndices = [];
let visitedIndices = [];
let revealedVisitedCount = 0;
let animFrameId = null;
let drawPending = false;

function scheduleDraw() {
  if (drawPending) return;
  drawPending = true;
  requestAnimationFrame(() => {
    drawPending = false;
    draw();
  });
}

function resizeCanvas() {
  const rect = canvas.parentElement.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.floor(rect.width * dpr));
  canvas.height = Math.max(1, Math.floor(rect.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  scheduleDraw();
}

function fitView() {
  const rect = canvas.getBoundingClientRect();
  const w = rect.width || 800;
  const h = rect.height || 500;
  const pad = 28;
  const spanX = bounds.maxX - bounds.minX || 1e-4;
  const spanY = bounds.maxY - bounds.minY || 1e-4;
  const scale = Math.min((w - 2 * pad) / spanX, (h - 2 * pad) / spanY);
  view.scale = scale;
  view.offsetX = (w - spanX * scale) / 2 - bounds.minX * scale;
  view.offsetY = (h - spanY * scale) / 2 - bounds.minY * scale;
  scheduleDraw();
}

function worldToScreen(wx, wy) {
  return [wx * view.scale + view.offsetX, wy * view.scale + view.offsetY];
}

function screenToWorld(sx, sy) {
  return [(sx - view.offsetX) / view.scale, (sy - view.offsetY) / view.scale];
}

function drawArrowhead(x1, y1, x2, y2, t = 0.72, size = 7) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 12) return;
  const ux = dx / len;
  const uy = dy / len;
  const ax = x1 + dx * t;
  const ay = y1 + dy * t;
  const backX = ax - ux * size;
  const backY = ay - uy * size;
  const perpX = -uy * (size * 0.48);
  const perpY = ux * (size * 0.48);
  ctx.moveTo(ax, ay);
  ctx.lineTo(backX + perpX, backY + perpY);
  ctx.lineTo(backX - perpX, backY - perpY);
  ctx.closePath();
}

function draw() {
  const rect = canvas.getBoundingClientRect();
  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);

  if (nodeIds.length === 0) return;

  const [wMinX, wMinY] = screenToWorld(0, 0);
  const [wMaxX, wMaxY] = screenToWorld(w, h);
  const marginX = (wMaxX - wMinX) * 0.05;
  const marginY = (wMaxY - wMinY) * 0.05;
  const cMinX = wMinX - marginX;
  const cMaxX = wMaxX + marginX;
  const cMinY = wMinY - marginY;
  const cMaxY = wMaxY + marginY;

  const drawArrows = showArrowsEl.checked;
  const drawAllArrows = showAllArrowsEl.checked;
  const arrowEdges = [];

  // 1. Arêtes double-sens
  ctx.beginPath();
  ctx.strokeStyle = "rgba(56, 189, 248, 0.32)";
  ctx.lineWidth = 1;
  for (let i = 0; i < edges.length; i++) {
    const e = edges[i];
    if (e[3] === 1) continue;
    const u = e[0];
    const v = e[1];
    const ux = nodeX[u];
    const uy = nodeY[u];
    const vx = nodeX[v];
    const vy = nodeY[v];
    if (
      (ux < cMinX && vx < cMinX) ||
      (ux > cMaxX && vx > cMaxX) ||
      (uy < cMinY && vy < cMinY) ||
      (uy > cMaxY && vy > cMaxY)
    ) {
      continue;
    }
    const sx1 = ux * view.scale + view.offsetX;
    const sy1 = uy * view.scale + view.offsetY;
    const sx2 = vx * view.scale + view.offsetX;
    const sy2 = vy * view.scale + view.offsetY;
    ctx.moveTo(sx1, sy1);
    ctx.lineTo(sx2, sy2);
    if (drawArrows && drawAllArrows && (sx2 - sx1) ** 2 + (sy2 - sy1) ** 2 > 196) {
      arrowEdges.push([sx1, sy1, sx2, sy2, 0]);
    }
  }
  ctx.stroke();

  // 2. Arêtes sens unique
  ctx.beginPath();
  ctx.strokeStyle = "rgba(245, 158, 11, 0.55)";
  ctx.lineWidth = 1.2;
  for (let i = 0; i < edges.length; i++) {
    const e = edges[i];
    if (e[3] === 0) continue;
    const u = e[0];
    const v = e[1];
    const ux = nodeX[u];
    const uy = nodeY[u];
    const vx = nodeX[v];
    const vy = nodeY[v];
    if (
      (ux < cMinX && vx < cMinX) ||
      (ux > cMaxX && vx > cMaxX) ||
      (uy < cMinY && vy < cMinY) ||
      (uy > cMaxY && vy > cMaxY)
    ) {
      continue;
    }
    const sx1 = ux * view.scale + view.offsetX;
    const sy1 = uy * view.scale + view.offsetY;
    const sx2 = vx * view.scale + view.offsetX;
    const sy2 = vy * view.scale + view.offsetY;
    ctx.moveTo(sx1, sy1);
    ctx.lineTo(sx2, sy2);
    if (drawArrows && (sx2 - sx1) ** 2 + (sy2 - sy1) ** 2 > 196) {
      arrowEdges.push([sx1, sy1, sx2, sy2, 1]);
    }
  }
  ctx.stroke();

  // 3. Flèches directionnelles quand assez zoomé
  if (arrowEdges.length > 0 && arrowEdges.length <= 6000) {
    if (drawAllArrows) {
      ctx.beginPath();
      ctx.fillStyle = "rgba(56, 189, 248, 0.8)";
      for (const [x1, y1, x2, y2, ow] of arrowEdges) {
        if (ow === 0) drawArrowhead(x1, y1, x2, y2, 0.72, 6);
      }
      ctx.fill();
    }
    ctx.beginPath();
    ctx.fillStyle = "rgba(251, 191, 36, 0.9)";
    for (const [x1, y1, x2, y2, ow] of arrowEdges) {
      if (ow === 1) drawArrowhead(x1, y1, x2, y2, 0.65, 7);
    }
    ctx.fill();
  }

  // 4. Nœuds du graphe
  if (showNodesEl.checked) {
    const nodeRadius = view.scale > 180000 ? 2.4 : view.scale > 60000 ? 1.6 : 1.1;
    ctx.fillStyle = "rgba(226, 232, 240, 0.55)";
    for (let i = 0; i < nodeIds.length; i++) {
      const wx = nodeX[i];
      const wy = nodeY[i];
      if (wx < cMinX || wx > cMaxX || wy < cMinY || wy > cMaxY) continue;
      const sx = wx * view.scale + view.offsetX;
      const sy = wy * view.scale + view.offsetY;
      ctx.fillRect(sx - nodeRadius * 0.5, sy - nodeRadius * 0.5, nodeRadius, nodeRadius);
    }
  }

  // 5. Nœuds explorés par Dijkstra / A*
  if (visitedIndices.length > 0 && revealedVisitedCount > 0) {
    const count = Math.min(revealedVisitedCount, visitedIndices.length);
    const r = view.scale > 80000 ? 3.2 : 2.2;
    ctx.fillStyle = "rgba(129, 140, 248, 0.75)";
    for (let i = 0; i < count; i++) {
      const idx = visitedIndices[i];
      const wx = nodeX[idx];
      const wy = nodeY[idx];
      if (wx < cMinX || wx > cMaxX || wy < cMinY || wy > cMaxY) continue;
      const sx = wx * view.scale + view.offsetX;
      const sy = wy * view.scale + view.offsetY;
      ctx.fillRect(sx - r * 0.5, sy - r * 0.5, r, r);
    }
  }

  // 6. Plus court chemin (seulement une fois l'animation terminée)
  if (pathIndices.length > 1 && revealedVisitedCount >= visitedIndices.length) {
    ctx.beginPath();
    ctx.strokeStyle = "#22c55e";
    ctx.lineWidth = 3.5;
    ctx.lineJoin = "round";
    for (let i = 0; i < pathIndices.length; i++) {
      const idx = pathIndices[i];
      const [sx, sy] = worldToScreen(nodeX[idx], nodeY[idx]);
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.stroke();

    // Flèches le long du plus court chemin
    ctx.beginPath();
    ctx.fillStyle = "#bbf7d0";
    for (let i = 0; i < pathIndices.length - 1; i++) {
      const [sx1, sy1] = worldToScreen(nodeX[pathIndices[i]], nodeY[pathIndices[i]]);
      const [sx2, sy2] = worldToScreen(nodeX[pathIndices[i + 1]], nodeY[pathIndices[i + 1]]);
      drawArrowhead(sx1, sy1, sx2, sy2, 0.6, 8);
    }
    ctx.fill();
  }

  // 7. Arcs entrants / sortants du nœud survolé
  if (hoverIdx !== null) {
    const [hx, hy] = worldToScreen(nodeX[hoverIdx], nodeY[hoverIdx]);

    ctx.beginPath();
    ctx.strokeStyle = "#fb7185";
    ctx.lineWidth = 2;
    for (const eIdx of inEdges[hoverIdx]) {
      const u = edges[eIdx][0];
      const [ux, uy] = worldToScreen(nodeX[u], nodeY[u]);
      ctx.moveTo(ux, uy);
      ctx.lineTo(hx, hy);
    }
    ctx.stroke();

    ctx.beginPath();
    ctx.strokeStyle = "#34d399";
    ctx.lineWidth = 2.4;
    for (const eIdx of outEdges[hoverIdx]) {
      const v = edges[eIdx][1];
      const [vx, vy] = worldToScreen(nodeX[v], nodeY[v]);
      ctx.moveTo(hx, hy);
      ctx.lineTo(vx, vy);
    }
    ctx.stroke();

    ctx.beginPath();
    ctx.fillStyle = "#34d399";
    for (const eIdx of outEdges[hoverIdx]) {
      const v = edges[eIdx][1];
      const [vx, vy] = worldToScreen(nodeX[v], nodeY[v]);
      drawArrowhead(hx, hy, vx, vy, 0.72, 9);
    }
    ctx.fill();

    ctx.beginPath();
    ctx.arc(hx, hy, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = "#f8fafc";
    ctx.fill();
  }

  // 8. Marqueurs Départ & Arrivée
  if (startIdx !== null) {
    const [sx, sy] = worldToScreen(nodeX[startIdx], nodeY[startIdx]);
    ctx.beginPath();
    ctx.arc(sx, sy, 7, 0, Math.PI * 2);
    ctx.fillStyle = "#4ade80";
    ctx.fill();
    ctx.strokeStyle = "#052e16";
    ctx.lineWidth = 2;
    ctx.stroke();
  }
  if (endIdx !== null) {
    const [ex, ey] = worldToScreen(nodeX[endIdx], nodeY[endIdx]);
    ctx.beginPath();
    ctx.arc(ex, ey, 7, 0, Math.PI * 2);
    ctx.fillStyle = "#f43f5e";
    ctx.fill();
    ctx.strokeStyle = "#4c0519";
    ctx.lineWidth = 2;
    ctx.stroke();
  }
}

function findNearestNode(sx, sy, maxDistPx = 14) {
  const [wx, wy] = screenToWorld(sx, sy);
  const maxWorld = maxDistPx / view.scale;
  let bestIdx = null;
  let bestDistSq = maxDistPx * maxDistPx;
  for (let i = 0; i < nodeIds.length; i++) {
    const dxw = nodeX[i] - wx;
    if (Math.abs(dxw) > maxWorld) continue;
    const dyw = nodeY[i] - wy;
    if (Math.abs(dyw) > maxWorld) continue;
    const dx = dxw * view.scale;
    const dy = dyw * view.scale;
    const dSq = dx * dx + dy * dy;
    if (dSq < bestDistSq) {
      bestDistSq = dSq;
      bestIdx = i;
    }
  }
  return bestIdx;
}

function stopAnimation() {
  if (animFrameId !== null) {
    cancelAnimationFrame(animFrameId);
    animFrameId = null;
  }
}

function clearRoute(keepStart = false) {
  stopAnimation();
  if (!keepStart) startIdx = null;
  endIdx = null;
  pathIndices = [];
  visitedIndices = [];
  revealedVisitedCount = 0;
  scheduleDraw();
}

async function runShortestPath() {
  if (startIdx === null || endIdx === null) return;
  stopAnimation();
  pathIndices = [];
  visitedIndices = [];
  revealedVisitedCount = 0;
  const algoLabel = algorithmEl.value === "astar" ? "A*" : "Dijkstra";
  statusEl.textContent = `Calcul (${algoLabel}) entre #${nodeIds[startIdx]} et #${nodeIds[endIdx]}…`;
  scheduleDraw();

  try {
    const response = await fetch("/api/dijkstra", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        start_id: nodeIds[startIdx],
        end_id: nodeIds[endIdx],
        algorithm: algorithmEl.value,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      statusEl.textContent = data.error || "Erreur lors du calcul.";
      return;
    }

    pathIndices = data.path.map((id) => idToIdx.get(id)).filter((idx) => idx !== undefined);
    visitedIndices = data.visited.map((id) => idToIdx.get(id)).filter((idx) => idx !== undefined);

    statusEl.textContent =
      `${algoLabel} : ${data.distance_km} km (${data.distance_m} m) · ` +
      `${pathIndices.length} nœuds sur le chemin · ` +
      `${data.explored_count.toLocaleString("fr-FR")} / ${nodeIds.length.toLocaleString("fr-FR")} nœuds explorés · ` +
      `${data.elapsed_ms} ms`;

    if (animateAlgoEl.checked && visitedIndices.length > 0) {
      const step = Math.max(1, Math.ceil(visitedIndices.length / 55));
      const animate = () => {
        revealedVisitedCount = Math.min(visitedIndices.length, revealedVisitedCount + step);
        draw();
        if (revealedVisitedCount < visitedIndices.length) {
          animFrameId = requestAnimationFrame(animate);
        } else {
          animFrameId = null;
        }
      };
      animFrameId = requestAnimationFrame(animate);
    } else {
      revealedVisitedCount = visitedIndices.length;
      scheduleDraw();
    }
  } catch {
    statusEl.textContent = "Impossible de joindre le serveur.";
  }
}

// Interactions souris (zoom, pan, survol, clic)
let isDragging = false;
let didDrag = false;
let lastMouse = { x: 0, y: 0 };

canvas.addEventListener("mousedown", (e) => {
  isDragging = true;
  didDrag = false;
  lastMouse = { x: e.clientX, y: e.clientY };
});

window.addEventListener("mouseup", (e) => {
  if (!isDragging) return;
  isDragging = false;
  if (didDrag || e.target !== canvas || nodeIds.length === 0) return;

  const rect = canvas.getBoundingClientRect();
  const sx = e.clientX - rect.left;
  const sy = e.clientY - rect.top;
  const clicked = findNearestNode(sx, sy);
  if (clicked === null) return;

  if (startIdx === null || (startIdx !== null && endIdx !== null)) {
    clearRoute(false);
    startIdx = clicked;
    statusEl.textContent = `Départ : nœud #${nodeIds[startIdx]}. Clique maintenant sur le nœud d'arrivée.`;
    scheduleDraw();
  } else {
    endIdx = clicked;
    runShortestPath();
  }
});

canvas.addEventListener("mousemove", (e) => {
  const rect = canvas.getBoundingClientRect();
  const sx = e.clientX - rect.left;
  const sy = e.clientY - rect.top;

  if (isDragging) {
    const dx = e.clientX - lastMouse.x;
    const dy = e.clientY - lastMouse.y;
    if (Math.hypot(dx, dy) > 3) didDrag = true;
    view.offsetX += dx;
    view.offsetY += dy;
    lastMouse = { x: e.clientX, y: e.clientY };
    scheduleDraw();
    return;
  }

  const nearest = findNearestNode(sx, sy, 12);
  if (nearest !== hoverIdx) {
    hoverIdx = nearest;
    if (hoverIdx !== null) {
      hoverInfoEl.hidden = false;
      hoverInfoEl.innerHTML =
        `<strong>Nœud #${nodeIds[hoverIdx]}</strong><br>` +
        `Sortants (vert) : ${outEdges[hoverIdx].length} · Entrants (rouge) : ${inEdges[hoverIdx].length}`;
    } else {
      hoverInfoEl.hidden = true;
    }
    scheduleDraw();
  }
});

canvas.addEventListener("mouseleave", () => {
  if (hoverIdx !== null) {
    hoverIdx = null;
    hoverInfoEl.hidden = true;
    scheduleDraw();
  }
});

canvas.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    const [wx, wy] = screenToWorld(sx, sy);
    const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
    const nextScale = Math.max(200, Math.min(2_500_000, view.scale * factor));
    view.scale = nextScale;
    view.offsetX = sx - wx * nextScale;
    view.offsetY = sy - wy * nextScale;
    scheduleDraw();
  },
  { passive: false }
);

algorithmEl.addEventListener("change", () => {
  if (startIdx !== null && endIdx !== null) runShortestPath();
});
showNodesEl.addEventListener("change", scheduleDraw);
showArrowsEl.addEventListener("change", scheduleDraw);
showAllArrowsEl.addEventListener("change", scheduleDraw);
resetViewBtn.addEventListener("click", fitView);
clearBtn.addEventListener("click", () => {
  clearRoute(false);
  statusEl.textContent = "Clique sur un nœud de départ, puis sur un nœud d'arrivée.";
});
randomBtn.addEventListener("click", () => {
  if (nodeIds.length < 2) return;
  clearRoute(false);
  startIdx = Math.floor(Math.random() * nodeIds.length);
  do {
    endIdx = Math.floor(Math.random() * nodeIds.length);
  } while (endIdx === startIdx);
  runShortestPath();
});

async function init() {
  resizeCanvas();
  window.addEventListener("resize", resizeCanvas);
  try {
    const response = await fetch("/api/graphe");
    const data = await response.json();
    const n = data.nodes.length;

    nodeIds = new Array(n);
    nodeX = new Float64Array(n);
    nodeY = new Float64Array(n);
    outEdges = Array.from({ length: n }, () => []);
    inEdges = Array.from({ length: n }, () => []);
    idToIdx = new Map();

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (let i = 0; i < n; i++) {
      const [id, lon, lat] = data.nodes[i];
      const wx = lon * COS_PARIS;
      const wy = -lat;
      nodeIds[i] = id;
      nodeX[i] = wx;
      nodeY[i] = wy;
      idToIdx.set(id, i);
      if (wx < minX) minX = wx;
      if (wx > maxX) maxX = wx;
      if (wy < minY) minY = wy;
      if (wy > maxY) maxY = wy;
    }

    edges = data.edges;
    for (let i = 0; i < edges.length; i++) {
      const u = edges[i][0];
      const v = edges[i][1];
      outEdges[u].push(i);
      inEdges[v].push(i);
    }

    bounds = { minX, maxX, minY, maxY };
    statsEl.textContent =
      `${data.stats.node_count.toLocaleString("fr-FR")} nœuds · ` +
      `${data.stats.edge_count.toLocaleString("fr-FR")} arêtes orientées · ` +
      `${data.stats.oneway_count.toLocaleString("fr-FR")} sens uniques`;
    fitView();
  } catch {
    statsEl.textContent = "Erreur lors du chargement du graphe.";
  }
}

init();
