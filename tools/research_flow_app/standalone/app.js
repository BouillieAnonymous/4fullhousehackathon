(function () {
  const graphData = window.FullhouseGraphData;
  const ReactFlowLib = window.ReactFlow;
  const {
    Background,
    Controls,
    Handle,
    MarkerType,
    MiniMap,
    Position,
    ReactFlow,
    ReactFlowProvider,
    useReactFlow,
  } = ReactFlowLib;
  const h = React.createElement;

  function PhaseNode({ data }) {
    return h('div', { className: 'phase-node' }, data.label);
  }

  function RouteNode({ data, selected }) {
    const badges = data.rankBadges?.length ? data.rankBadges : data.badge ? [data.badge] : [data.statusLabel];
    return h(
      'div',
      { className: `route-node ${selected ? 'selected' : ''} status-${data.status}` },
      h(Handle, { type: 'target', position: Position.Left }),
      h('div', { className: 'node-title' }, data.label),
      h('div', { className: 'node-subtitle' }, data.route),
      h(
        'div',
        { className: 'node-badges' },
        badges.slice(0, 2).map((badge) => h('span', { key: badge }, badge)),
      ),
      h(Handle, { type: 'source', position: Position.Right }),
    );
  }

  const nodeTypes = { phase: PhaseNode, routeNode: RouteNode };

  function prepareNodes(statusFilter, phaseFilter, query) {
    const normalized = query.trim().toLowerCase();
    const visibleIds = new Set(
      graphData.nodes
        .filter((node) => {
          const data = node.data;
          if (statusFilter !== 'all' && data.status !== statusFilter) return false;
          if (phaseFilter !== 'all' && data.phase !== phaseFilter) return false;
          if (!normalized) return true;
          return [data.id, data.label, data.route, data.reason, data.best_known].join(' ').toLowerCase().includes(normalized);
        })
        .map((node) => node.id),
    );
    const adjacent = new Set(visibleIds);
    for (const edge of graphData.edges) {
      if (visibleIds.has(edge.source)) adjacent.add(edge.target);
      if (visibleIds.has(edge.target)) adjacent.add(edge.source);
    }
    const phaseIds = new Set(graphData.nodes.filter((node) => adjacent.has(node.id)).map((node) => `phase::${node.data.phase}`));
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
        animated: edge.target === 'mybot_v_final',
        markerEnd: { type: MarkerType.ArrowClosed, color: '#7b8794' },
        labelBgPadding: [6, 3],
        labelBgBorderRadius: 4,
        style: { stroke: '#98a2b3', strokeWidth: 1.8 },
        labelStyle: { fill: '#475467', fontSize: 11, fontWeight: 600 },
      }));
  }

  function Toolbar({ query, setQuery, statusFilter, setStatusFilter, phaseFilter, setPhaseFilter }) {
    const { fitView } = useReactFlow();
    return h(
      'div',
      { className: 'toolbar' },
      h('input', { value: query, onChange: (event) => setQuery(event.target.value), placeholder: 'Search bot, route, status...' }),
      h(
        'select',
        { value: statusFilter, onChange: (event) => setStatusFilter(event.target.value) },
        h('option', { value: 'all' }, 'All statuses'),
        ...Object.entries(graphData.statusLabels).map(([key, label]) => h('option', { key, value: key }, label)),
      ),
      h(
        'select',
        { value: phaseFilter, onChange: (event) => setPhaseFilter(event.target.value) },
        h('option', { value: 'all' }, 'All phases'),
        ...graphData.phases.map((phase) => h('option', { key: phase.id, value: phase.id }, phase.title)),
      ),
      h('button', { onClick: () => fitView({ padding: 0.08 }) }, 'Fit'),
    );
  }

  function DetailPanel({ selectedId }) {
    const selected = graphData.nodes.find((node) => node.id === selectedId)?.data || graphData.nodes.find((node) => node.id === 'mybot_v_final')?.data;
    const isBot = (id) => graphData.nodes.some((node) => node.id === id && node.data.kind === 'bot');
    const isTest = (id) => graphData.nodes.some((node) => node.id === id && ['test', 'decision'].includes(node.data.kind));
    const parentBots = selected.parents?.filter(isBot) || [];
    const childBots = selected.children?.filter(isBot) || [];
    const tests = [...(selected.parents || []), ...(selected.children || [])].filter(isTest);
    return h(
      'aside',
      { className: 'detail-panel' },
      h('div', { className: 'detail-kicker' }, selected.phaseTitle),
      h('h2', null, selected.label),
      h('p', { className: 'detail-route' }, selected.route),
      h('div', { className: `status-pill status-${selected.status}` }, selected.statusLabel),
      h(
        'dl',
        null,
        h('dt', null, 'Parent bots'),
        h('dd', null, parentBots.length ? parentBots.join(', ') : 'None'),
        h('dt', null, 'Child bots'),
        h('dd', null, childBots.length ? childBots.join(', ') : 'None'),
        h('dt', null, 'Related tests / decisions'),
        h('dd', null, tests.length ? tests.join(', ') : 'None'),
        h('dt', null, 'Added logic'),
        h('dd', null, selected.added_logic || 'N/A'),
        h('dt', null, 'Avoided logic'),
        h('dd', null, selected.avoided_logic || 'N/A'),
        h('dt', null, 'Best known result'),
        h('dd', null, [...(selected.rankBadges || []), selected.best_known].filter(Boolean).join('; ') || 'N/A'),
        h('dt', null, 'Decision'),
        h('dd', null, selected.reason || 'N/A'),
        h('dt', null, 'Related report'),
        h('dd', null, selected.report || 'N/A'),
      ),
    );
  }

  function FlowCanvas() {
    const [selectedId, setSelectedId] = React.useState('mybot_v_final');
    const [query, setQuery] = React.useState('');
    const [statusFilter, setStatusFilter] = React.useState('all');
    const [phaseFilter, setPhaseFilter] = React.useState('all');
    const nodes = React.useMemo(() => prepareNodes(statusFilter, phaseFilter, query), [statusFilter, phaseFilter, query]);
    const edges = React.useMemo(() => prepareEdges(nodes), [nodes]);
    return h(
      'div',
      { className: 'app-shell' },
      h(
        'section',
        { className: 'flow-section' },
        h(Toolbar, { query, setQuery, statusFilter, setStatusFilter, phaseFilter, setPhaseFilter }),
        h(
          'div',
          { className: 'flow-wrap' },
          h(
            ReactFlow,
            {
              nodes,
              edges,
              nodeTypes,
              fitView: true,
              minZoom: 0.08,
              maxZoom: 1.8,
              nodesDraggable: true,
              onNodeClick: (_, node) => {
                if (!node.id.startsWith('phase::')) setSelectedId(node.id);
              },
            },
            h(Background, { gap: 28, size: 1, color: '#d8e0e8' }),
            h(MiniMap, { pannable: true, zoomable: true, nodeStrokeWidth: 2 }),
            h(Controls, null),
          ),
        ),
      ),
      h(DetailPanel, { selectedId }),
    );
  }

  function App() {
    return h(
      ReactFlowProvider,
      null,
      h(
        'header',
        { className: 'page-header' },
        h('div', null, h('h1', null, 'Fullhouse Bot Research Knowledge Graph'), h('p', null, 'React Flow view of bot inheritance, technical routes, tests, decisions, and objective Swiss ranking badges.')),
        h('a', { href: '../bot-technology-map.md' }, 'Technology table'),
      ),
      h(FlowCanvas, null),
    );
  }

  ReactDOM.createRoot(document.getElementById('root')).render(h(App));
})();
