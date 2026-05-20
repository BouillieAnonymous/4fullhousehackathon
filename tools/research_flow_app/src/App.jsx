import { useMemo, useState } from 'react';
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  MarkerType,
  Handle,
  Position,
  useReactFlow,
} from '@xyflow/react';
import graphData from './graphData.json';

function PhaseNode({ data }) {
  return (
    <div className="phase-node">
      <div>{data.label}</div>
    </div>
  );
}

function RouteNode({ data, selected }) {
  const badges = data.rankBadges?.length ? data.rankBadges : data.badge ? [data.badge] : [data.statusLabel];
  return (
    <div className={`route-node ${selected ? 'selected' : ''} status-${data.status}`}>
      <Handle type="target" position={Position.Left} />
      <div className="node-title">{data.label}</div>
      <div className="node-subtitle">{data.route}</div>
      <div className="node-badges">
        {badges.slice(0, 2).map((badge) => (
          <span key={badge}>{badge}</span>
        ))}
      </div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

const nodeTypes = {
  phase: PhaseNode,
  routeNode: RouteNode,
};

function prepareNodes(statusFilter, phaseFilter, query) {
  const normalizedQuery = query.trim().toLowerCase();
  const visibleIds = new Set(
    graphData.nodes
      .filter((node) => {
        const data = node.data;
        if (statusFilter !== 'all' && data.status !== statusFilter) return false;
        if (phaseFilter !== 'all' && data.phase !== phaseFilter) return false;
        if (!normalizedQuery) return true;
        return [data.id, data.label, data.route, data.reason, data.best_known]
          .join(' ')
          .toLowerCase()
          .includes(normalizedQuery);
      })
      .map((node) => node.id),
  );

  const adjacent = new Set(visibleIds);
  for (const edge of graphData.edges) {
    if (visibleIds.has(edge.source)) adjacent.add(edge.target);
    if (visibleIds.has(edge.target)) adjacent.add(edge.source);
  }

  const phaseIds = new Set(
    graphData.nodes
      .filter((node) => adjacent.has(node.id))
      .map((node) => `phase::${node.data.phase}`),
  );

  return [
    ...graphData.phaseNodes.filter((node) => phaseIds.has(node.id) || phaseFilter === 'all'),
    ...graphData.nodes.filter((node) => adjacent.has(node.id)),
  ];
}

function prepareEdges(nodes) {
  const ids = new Set(nodes.map((node) => node.id));
  return graphData.edges
    .filter((edge) => ids.has(edge.source) && ids.has(edge.target))
    .map((edge) => ({
      ...edge,
      animated: edge.label?.includes('selected') || edge.target === 'mybot_v_final',
      markerEnd: { type: MarkerType.ArrowClosed, color: '#7b8794' },
      labelBgPadding: [6, 3],
      labelBgBorderRadius: 4,
      style: { stroke: '#98a2b3', strokeWidth: 1.8 },
      labelStyle: { fill: '#475467', fontSize: 11, fontWeight: 600 },
    }));
}

function DetailPanel({ selectedId }) {
  const selected = graphData.nodes.find((node) => node.id === selectedId)?.data || graphData.nodes.find((node) => node.id === 'mybot_v_final')?.data;
  if (!selected) return null;

  const parentBots = selected.parents?.filter((id) => graphData.nodes.some((node) => node.id === id && node.data.kind === 'bot')) || [];
  const childBots = selected.children?.filter((id) => graphData.nodes.some((node) => node.id === id && node.data.kind === 'bot')) || [];
  const relatedTests = [...(selected.parents || []), ...(selected.children || [])].filter((id) =>
    graphData.nodes.some((node) => node.id === id && ['test', 'decision'].includes(node.data.kind)),
  );

  return (
    <aside className="detail-panel">
      <div className="detail-kicker">{selected.phaseTitle}</div>
      <h2>{selected.label}</h2>
      <p className="detail-route">{selected.route}</p>
      <div className={`status-pill status-${selected.status}`}>{selected.statusLabel}</div>

      <dl>
        <dt>Parent bots</dt>
        <dd>{parentBots.length ? parentBots.join(', ') : 'None'}</dd>
        <dt>Child bots</dt>
        <dd>{childBots.length ? childBots.join(', ') : 'None'}</dd>
        <dt>Related tests / decisions</dt>
        <dd>{relatedTests.length ? relatedTests.join(', ') : 'None'}</dd>
        <dt>Added logic</dt>
        <dd>{selected.added_logic || 'N/A'}</dd>
        <dt>Avoided logic</dt>
        <dd>{selected.avoided_logic || 'N/A'}</dd>
        <dt>Best known result</dt>
        <dd>{[...(selected.rankBadges || []), selected.best_known].filter(Boolean).join('; ') || 'N/A'}</dd>
        <dt>Decision</dt>
        <dd>{selected.reason || 'N/A'}</dd>
        <dt>Related report</dt>
        <dd>{selected.report || 'N/A'}</dd>
      </dl>
    </aside>
  );
}

function Toolbar({ query, setQuery, statusFilter, setStatusFilter, phaseFilter, setPhaseFilter }) {
  const { fitView } = useReactFlow();
  return (
    <div className="toolbar">
      <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search bot, route, status..." />
      <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
        <option value="all">All statuses</option>
        {Object.entries(graphData.statusLabels).map(([key, label]) => (
          <option key={key} value={key}>{label}</option>
        ))}
      </select>
      <select value={phaseFilter} onChange={(event) => setPhaseFilter(event.target.value)}>
        <option value="all">All phases</option>
        {graphData.phases.map((phase) => (
          <option key={phase.id} value={phase.id}>{phase.title}</option>
        ))}
      </select>
      <button onClick={() => fitView({ padding: 0.08 })}>Fit</button>
    </div>
  );
}

function FlowCanvas() {
  const [selectedId, setSelectedId] = useState('mybot_v_final');
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [phaseFilter, setPhaseFilter] = useState('all');

  const nodes = useMemo(() => prepareNodes(statusFilter, phaseFilter, query), [statusFilter, phaseFilter, query]);
  const edges = useMemo(() => prepareEdges(nodes), [nodes]);

  return (
    <div className="app-shell">
      <section className="flow-section">
        <Toolbar
          query={query}
          setQuery={setQuery}
          statusFilter={statusFilter}
          setStatusFilter={setStatusFilter}
          phaseFilter={phaseFilter}
          setPhaseFilter={setPhaseFilter}
        />
        <div className="flow-wrap">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            minZoom={0.08}
            maxZoom={1.8}
            nodesDraggable
            onNodeClick={(_, node) => {
              if (!node.id.startsWith('phase::')) setSelectedId(node.id);
            }}
          >
            <Background gap={28} size={1} color="#d8e0e8" />
            <MiniMap pannable zoomable nodeStrokeWidth={2} />
            <Controls />
          </ReactFlow>
        </div>
      </section>
      <DetailPanel selectedId={selectedId} />
    </div>
  );
}

export default function App() {
  return (
    <ReactFlowProvider>
      <header className="page-header">
        <div>
          <h1>Fullhouse Bot Research Knowledge Graph</h1>
          <p>React Flow view of bot inheritance, technical routes, tests, decisions, and objective Swiss ranking badges.</p>
        </div>
        <a href="../bot-technology-map.md">Technology table</a>
      </header>
      <FlowCanvas />
    </ReactFlowProvider>
  );
}
