const glyph = {
  overview:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/></svg>',
  identity:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 22v-1a3 3 0 0 0-3-3H5a3 3 0 0 0-3 3v1"/><path d="M22 16v-1a3 3 0 0 0-3-3h-4"/><circle cx="16" cy="5" r="3"/><circle cx="8" cy="11" r="3"/></svg>',
  incidents:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M13 5v2"/><path d="M13 17v2"/><path d="M13 11v2"/></svg>',
  problems:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="8" height="8" x="3" y="3" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/><rect width="8" height="8" x="13" y="13" rx="2"/></svg>',
  ai: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/></svg>',
  integration:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 19a1 1 0 0 1-1-1v-2a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2a1 1 0 0 1-1 1z"/><path d="M17 21v-2"/><path d="M19 14V6.5a1 1 0 0 0-7 0v11a1 1 0 0 1-7 0V10"/><path d="M21 21v-2"/><path d="M3 5V3"/><path d="M4 10a2 2 0 0 1-2-2V6a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2a2 2 0 0 1-2 2z"/><path d="M7 5V3"/></svg>',
  system:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/></svg>',
  explorer:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m7 11 2-2-2-2"/><path d="M11 13h4"/><rect width="18" height="18" x="3" y="3" rx="2" ry="2"/></svg>',
  activity:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>',
  settings:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/><circle cx="12" cy="12" r="3"/></svg>',
  search:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/></svg>',
  refresh:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/></svg>',
  user: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/></svg>',
  arrow:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 7h10v10"/><path d="M7 17 17 7"/></svg>',
  lock: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>',
  layers:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/></svg>',
  clock:
    '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/></svg>',
  bolt: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/></svg>',
  logo: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.341 6.484A10 10 0 0 1 10.266 21.85"/><path d="M3.659 17.516A10 10 0 0 1 13.74 2.152"/><circle cx="12" cy="12" r="3"/><circle cx="19" cy="5" r="2"/><circle cx="5" cy="19" r="2"/></svg>',
  plus: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="M12 5v14"/></svg>',
  menu: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16"/><path d="M4 12h16"/><path d="M4 19h16"/></svg>',
};
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const groups = [
  {
    id: 'identity',
    icon: '♙',
    name: 'Identity & access',
    summary: 'Register users, verify email and request access.',
    steps: ['register', 'verify-email', 'access-request', 'token', 'identity/verify'],
  },
  {
    id: 'incidents',
    icon: '◉',
    name: 'Incidents',
    summary: 'Describe an issue and review its AI routing.',
    steps: ['incidents'],
  },
  {
    id: 'problems',
    icon: '◇',
    name: 'Problems & RCA',
    summary: 'Find recurring issues and review root causes.',
    steps: [
      'problems/analyze',
      'candidates/submit',
      'candidates/pending',
      'approve',
      'execute',
      'reconcile',
    ],
  },
  {
    id: 'ai',
    icon: '✦',
    name: 'AI services',
    summary: 'Test predictions and issue classification.',
    steps: [],
  },
  {
    id: 'integration',
    icon: '⇄',
    name: 'Integrations',
    summary: 'Inspect ServiceNow callbacks and payloads.',
    steps: [],
  },
  {
    id: 'system',
    icon: '◫',
    name: 'System & health',
    summary: 'Check service health and system readiness.',
    steps: [],
  },
];

let state = {
  view: 'overview',
  spec: null,
  operations: [],
  selected: null,
  filter: '',
  global: '',
  connected: false,
  loading: true,
  backend: 'http://127.0.0.1:8000',
  token: '',
  refreshToken: '',
  activity: [],
  lastResult: null,
  requestBusy: false,
  error: '',
};
const verbs = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options'];
const isRead = (m) => ['GET', 'HEAD', 'OPTIONS'].includes(m);
const secretName = (k) =>
  /password|secret|token(?!_type$)|api[_-]?key|authorization|credential|verification[_-]?code|otp|cookie|signature|private_key|passphrase|session_id/i.test(
    k,
  );
const authRoute = (op, name) => op.path.replace(/\/$/, '').endsWith('/auth/' + name);
const endpoint = (name) =>
  state.operations.find((o) => authRoute(o, name) && o.method === (name === 'me' ? 'GET' : 'POST'));
function schemes(op) {
  return (op.security || []).flatMap((x) =>
    Object.keys(x).map((k) => state.spec?.components?.securitySchemes?.[k] || { type: k }),
  );
}
function needsBearer(op) {
  if (
    op.group === 'integration' ||
    authRoute(op, 'refresh') ||
    authRoute(op, 'token') ||
    authRoute(op, 'login') ||
    /\/health\/?$/.test(op.path)
  )
    return false;
  return (
    schemes(op).some((x) => /oauth|bearer|openid/i.test(x.type + ' ' + x.scheme)) ||
    ['incidents', 'problems'].includes(op.group) ||
    authRoute(op, 'me') ||
    authRoute(op, 'logout')
  );
}
function policy(op) {
  if (op.group === 'integration') return 'Developer callback · Webhook key';
  if (authRoute(op, 'refresh')) return 'Refresh token only';
  if (needsBearer(op)) return 'Bearer token required';
  return op.security.length ? 'Custom authentication' : 'No Bearer token required';
}
function syncAuth(op) {
  const box = $('use-token');
  if (!box) return;
  const required = needsBearer(op);
  box.checked = required && !!state.token;
  box.disabled = !state.token || state.view !== 'explorer' || op.group === 'integration';
  $('auth-hint').textContent = required
    ? state.token
      ? 'Your session is included automatically.'
      : 'Sign in before sending this request.'
    : op.group === 'integration'
      ? 'Use the integration key configured for this webhook.'
      : 'Your access token stays in this tab.';
  $('runner-session').textContent = state.token ? 'Account' : 'Sign in';
}
function groupOf(path, op) {
  const s = path.toLowerCase();
  if (/\/callback(?:\/|$)|\/webhook(?:\/|$)|\/resolution(?:\/|$)|\/servicenow(?:\/|$)/.test(s))
    return 'integration';
  if (/\/auth(?:\/|$)|\/identity(?:\/|$)|\/verification(?:\/|$)/.test(s)) return 'identity';
  if (/\/problems?(?:\/|$)/.test(s)) return 'problems';
  if (/\/incidents?(?:\/|$)/.test(s)) return 'incidents';
  if (/\/ai(?:\/|$)/.test(s)) return 'ai';
  return 'system';
}
function resolve(obj, depth = 0) {
  if (!obj || typeof obj !== 'object' || depth > 12) return obj || {};
  if (obj.$ref && obj.$ref.startsWith('#/')) {
    const ref = obj.$ref
      .slice(2)
      .split('/')
      .reduce((a, k) => a?.[k.replace(/~1/g, '/').replace(/~0/g, '~')], state.spec);
    if (!ref) return {};
    const { $ref, ...siblings } = obj;
    return { ...resolve(ref, depth + 1), ...siblings };
  }
  if (obj.allOf) {
    let out = { ...obj, properties: {}, required: [] };
    for (const item of obj.allOf) {
      const sub = resolve(item, depth + 1);
      out = {
        ...out,
        ...sub,
        properties: { ...out.properties, ...sub.properties },
        required: [...new Set([...out.required, ...(sub.required || [])])],
      };
    }
    return out;
  }
  return obj;
}
function normalize(raw) {
  const s = resolve(raw);
  const variants = s.anyOf || s.oneOf;
  if (variants?.length) {
    const first = variants.find((v) => resolve(v).type !== 'null') || variants[0];
    return { ...s, ...resolve(first) };
  }
  return s;
}
function summarize(s) {
  s = normalize(s);
  return s.enum ? 'one of ' + s.enum.join(', ') : s.type === 'array' ? 'array' : s.type || 'value';
}
function operationsFrom(spec) {
  const result = [];
  for (const [p, group] of Object.entries(spec.paths || {}))
    for (const v of verbs) {
      if (!group[v]) continue;
      const op = group[v];
      const params = new Map();
      for (const item of [...(group.parameters || []), ...(op.parameters || [])]) {
        const x = resolve(item);
        params.set(x.in + ':' + x.name, x);
      }
      result.push({
        id: v + ' ' + p,
        path: p,
        method: v.toUpperCase(),
        name:
          p === '/health'
            ? 'Health check · Root'
            : p.endsWith('/health')
              ? 'Health check · Versioned API'
              : op.summary || op.operationId || p,
        description: op.description || '',
        group: groupOf(p, op),
        params: [...params.values()],
        body: resolve(op.requestBody || {}),
        raw: op,
        security: op.security ?? spec.security ?? [],
      });
    }
  return result;
}
function nav() {
  const btn = (v, l) =>
    '<button class="tab ' +
    (v === state.view ? 'current' : '') +
    '" data-view="' +
    v +
    '">' +
    l +
    '</button>';
  $('nav').innerHTML =
    btn('overview', 'Home') +
    btn('incidents', 'Incidents') +
    btn('problems', 'Problems & RCA') +
    btn('identity', 'Access');
  $('tools-nav').innerHTML =
    '<details id="more"><summary>Tools</summary><div>' +
    btn('explorer', 'API explorer') +
    btn('activity', 'Request history') +
    btn('system', 'System health') +
    btn('integration', 'Integrations') +
    btn('settings', 'Settings') +
    '</div></details>';
  document.querySelectorAll('[data-view]').forEach((b) => (b.onclick = () => go(b.dataset.view)));
}
function go(view, selected = null) {
  state.method = '';
  state.view = view;
  state.lastResult = null;
  window.scrollTo(0, 0);
  state.selected = selected;
  state.filter = '';
  state.global = '';
  $('global-search').value = '';
  $('sidebar').classList.remove('open');
  render();
}

function setConnection() {
  const b = $('connection-badge');
  b.className = 'connection ' + (state.connected ? 'online' : state.loading ? '' : 'offline');
  b.innerHTML =
    '<i></i>' + esc(state.connected ? 'API connected' : state.loading ? 'Connecting' : 'API offline');
  $('backend-label').textContent = state.backend.replace(/^https?:\/\//, '');
  $('session-btn').innerHTML = state.token ? 'Account' : 'Sign in';
  $('session-btn').title = state.user?.username || 'Manage session';
}
function toast(msg) {
  $('toast').textContent = msg;
  $('toast').hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => ($('toast').hidden = true), 3400);
}
async function load() {
  if (state.requestBusy) return toast('Wait for the request to finish.');
  state.loading = true;
  state.error = '';
  setConnection();
  try {
    const config = await fetch('/workspace/config').then((r) => r.json());
    state.backend = config.backend;
    const response = await fetch('/bridge/openapi.json');
    if (!response.ok) throw Error('OpenAPI returned HTTP ' + response.status);
    const spec = await response.json();
    if (!spec.paths || typeof spec.paths !== 'object') throw Error('Invalid OpenAPI response');
    state.spec = spec;
    state.operations = operationsFrom(spec);
    state.connected = true;
  } catch (e) {
    state.connected = false;
    state.error = e.message;
    state.spec = null;
    state.operations = [];
  }
  state.loading = false;
  setConnection();
  render();
  if (state.view === 'settings')
    toast(
      state.connected
        ? 'OpenAPI loaded · ' + state.operations.length + ' operations'
        : 'Could not load OpenAPI',
    );
}
const head = (label, desc, actions = '') =>
  '<div class="crumb">Workspace <span>›</span> <span>' +
  esc(label) +
  '</span></div><div class="page-head"><div><h1>' +
  esc(label) +
  '</h1><p>' +
  esc(desc) +
  '</p></div>' +
  actions +
  '</div>';
const mTag = (m) => '<span class="method ' + esc(m) + '">' + esc(m) + '</span>';
function statusChip(n) {
  return (
    '<span class="chip ' +
    (n >= 200 && n < 300 ? 'ok' : n ? 'bad' : 'warn') +
    '">' +
    esc(n || 'Network') +
    '</span>'
  );
}
function offlineNotice() {
  return !state.connected
    ? '<div class="alert ' +
        (state.loading ? 'info' : '') +
        '">' +
        (state.loading
          ? 'Loading the backend contract…'
          : 'Backend not connected. Start your existing FastAPI server, then select Refresh. ' +
            esc(state.error)) +
        '</div>'
    : '';
}
function overview() {
  const items = [
    [
      'incidents',
      'Report an incident',
      'Describe what went wrong and review the incident created in ServiceNow.',
      'New incident',
    ],
    [
      'problems',
      'Investigate a problem',
      'Find patterns across recurring incidents and review possible root causes.',
      'Explore problems',
    ],
    [
      'identity',
      'Manage access',
      'Register an account, verify your email or request access to the platform.',
      'Manage access',
    ],
  ];
  $('content').innerHTML =
    `<section class="banner"><div class="bound splash"><div class="lead"><h1>Report an issue.<br><em>Find the cause.</em></h1><p>Bring incident reporting, root cause analysis and access requests together in one ServiceNow workspace.</p><div class="actions"><button id="create">Report an incident ${glyph.arrow}</button><button id="investigate">Analyze problems</button></div></div><img src="/flow.svg" alt="Incident ticket, root cause investigation and resolution"></div></section>
 <section class="bound catalog">${offlineNotice()}<h2>Service catalog</h2><div class="choices">${items.map(([id, title, desc, action]) => `<button data-service="${id}"><span class="lineicon">${glyph[id]}</span><strong>${title}</strong><span class="explain">${desc}</span><span class="openlink">${action} ${glyph.arrow}</span></button>`).join('')}</div></section>
 <footer class="bound"><span>Independent project by Ansh Taank</span><button id="apiLink">API explorer ${glyph.arrow}</button></footer>`;
  const choose = (id) => {
    const op = state.operations.find(
      (o) =>
        o.group === id &&
        o.method === 'POST' &&
        (id === 'incidents'
          ? /\/incidents?(\/create)?\/?$/.test(o.path)
          : id === 'problems'
            ? /\/analy[sz]e\/?$/.test(o.path)
            : /\/register\/?$/.test(o.path)),
    );
    go(id, op?.id);
  };
  $('create').onclick = () => choose('incidents');
  $('investigate').onclick = () => choose('problems');
  $('apiLink').onclick = () => go('explorer');
  document
    .querySelectorAll('[data-service]')
    .forEach((b) => (b.onclick = () => choose(b.dataset.service)));
}
function filtered() {
  const q = (state.global || state.filter).trim().toLowerCase();
  return state.operations.filter(
    (o) =>
      (state.view === 'explorer' || o.group === state.view) &&
      (!state.method || state.method === o.method) &&
      (!q || [o.method, o.path, o.name, o.description].join(' ').toLowerCase().includes(q)),
  );
}
function renderList() {
  const rows = filtered(),
    root = $('route-body');
  if (!root) return;
  if (!rows.some((o) => o.id === state.selected)) {
    state.selected = rows[0]?.id || null;
    state.lastResult = null;
    renderRunner();
  }
  root.innerHTML = rows.length
    ? rows
        .map(
          (o) =>
            '<button class="route-row ' +
            (state.selected === o.id ? 'active' : '') +
            '" data-route="' +
            esc(o.id) +
            '">' +
            mTag(o.method) +
            '<div class="route-copy"><strong>' +
            esc(o.name) +
            '</strong><small>' +
            esc(o.path) +
            '</small></div></button>',
        )
        .join('')
    : '<div class="empty">' +
      (state.connected ? 'No matching operations.' : 'Start the backend to discover operations.') +
      '</div>';
  $('route-count').textContent = rows.length + (rows.length === 1 ? ' operation' : ' operations');
  root.querySelectorAll('[data-route]').forEach(
    (b) =>
      (b.onclick = () => {
        state.selected = b.dataset.route;
        state.lastResult = null;
        renderList();
        renderRunner();
      }),
  );
}
function operationPage() {
  const g = groups.find((x) => x.id === state.view),
    label = g?.name || 'API explorer',
    rows = filtered();
  if (!rows.some((x) => x.id === state.selected)) state.selected = rows[0]?.id || null;
  $('content').innerHTML =
    head(
      label,
      g?.summary || 'Search and run operations from the connected API.',
      '<button class="secondary" id="op-refresh">↻ Refresh</button>',
    ) +
    offlineNotice() +
    '<div class="operation-grid"><section class="card route-list"><div class="route-filter"><input id="route-search" aria-label="Filter operations" placeholder="Filter operations…" value="' +
    esc(state.filter) +
    '"></div><div class="route-filter muted small" id="route-count">0 operations</div><div class="route-body" id="route-body"></div></section><section class="card runner" id="runner"></section></div>';
  if (!g) {
    const select = document.createElement('select');
    select.id = 'method-filter';
    select.setAttribute('aria-label', 'Filter by HTTP method');
    select.add(new Option('All methods', ''));
    for (const v of new Set(state.operations.map((o) => o.method))) select.add(new Option(v, v));
    select.value = state.method || '';
    select.onchange = () => {
      state.method = select.value;
      renderList();
    };
    $('route-search').after(select);
  }
  $('op-refresh').onclick = load;
  $('route-search').oninput = (e) => {
    state.filter = e.target.value;
    state.global = '';
    $('global-search').value = '';
    renderList();
  };
  renderList();
  renderRunner();
  if (g && rows.length === 1) document.querySelector('.operation-grid').classList.add('single');
}
function schemaExample(raw, key = '', depth = 0) {
  if (depth > 7) return null;
  const s = normalize(raw);
  if (secretName(key)) return '';
  if (s.default !== undefined) return s.default;
  if (s.example !== undefined && typeof s.example !== 'object') return s.example;
  if (s.enum) return s.enum[0];
  if (s.type === 'boolean') return false;
  if (s.type === 'integer' || s.type === 'number') return s.minimum ?? 0;
  if (s.type === 'array') return [];
  if (s.type === 'object' || s.properties) {
    const o = {};
    for (const [k, v] of Object.entries(s.properties || {})) {
      if ((s.required || []).includes(k) || normalize(v).default !== undefined)
        o[k] = schemaExample(v, k, depth + 1);
    }
    return o;
  }
  return '';
}
function fieldHtml(d, i) {
  const s = normalize(d.schema || {}),
    t = s.type || (s.properties ? 'object' : 'string'),
    id = 'field-' + i,
    opt = !d.required,
    def = secretName(d.name) ? undefined : s.default;
  const wide =
    ['object', 'array'].includes(t) ||
    d.name === 'issue' ||
    d.name === 'justification' ||
    d.name === 'description';
  let input;
  if (s.enum)
    input =
      '<select id="' +
      id +
      '"' +
      (d.required ? ' required' : '') +
      '>' +
      (opt ? '<option value="">Not provided</option>' : '') +
      s.enum
        .map(
          (x) =>
            '<option value="' +
            esc(x) +
            '"' +
            (def === x ? ' selected' : '') +
            '>' +
            esc(x) +
            '</option>',
        )
        .join('') +
      '</select>';
  else if (t === 'boolean')
    input =
      '<select id="' +
      id +
      '"' +
      (d.required ? ' required' : '') +
      '>' +
      (opt ? '<option value="">Not provided</option>' : '') +
      '<option value="true"' +
      (def === true ? ' selected' : '') +
      '>True</option><option value="false"' +
      (def === false ? ' selected' : '') +
      '>False</option></select>';
  else if (['object', 'array'].includes(t))
    input =
      '<textarea id="' +
      id +
      '" class="json-input" placeholder="' +
      esc(t === 'array' ? '[]' : '{}') +
      '" ' +
      (d.required ? 'required' : '') +
      '>' +
      esc(def !== undefined ? JSON.stringify(def, null, 2) : '') +
      '</textarea>';
  else if (wide)
    input =
      '<textarea id="' +
      id +
      '" placeholder="' +
      esc(s.example || d.description || 'Enter value') +
      '" ' +
      (d.required ? 'required' : '') +
      '>' +
      esc(def ?? '') +
      '</textarea>';
  else {
    const type =
      t === 'number' || t === 'integer'
        ? 'number'
        : s.format === 'password' || secretName(d.name)
          ? 'password'
          : s.format === 'binary'
            ? 'file'
            : s.format === 'email'
              ? 'email'
              : 'text';
    input =
      '<input id="' +
      id +
      '" type="' +
      type +
      '" ' +
      (type === 'number' ? 'step="' + (t === 'integer' ? '1' : 'any') + '" ' : '') +
      (d.required ? 'required ' : '') +
      (type === 'file' ? '' : 'value="' + esc(def ?? '') + '" ') +
      (s.minimum !== undefined ? 'min="' + esc(s.minimum) + '" ' : '') +
      (s.maximum !== undefined ? 'max="' + esc(s.maximum) + '" ' : '') +
      (s.maxLength ? 'maxlength="' + esc(s.maxLength) + '" ' : '') +
      'placeholder="' +
      esc(
        s.format === 'uuid'
          ? 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx'
          : s.example && !secretName(d.name)
            ? s.example
            : '',
      ) +
      '" autocomplete="off">';
  }
  return (
    '<div class="field ' +
    (wide ? 'wide' : '') +
    '"><label for="' +
    id +
    '">' +
    esc(d.name.replace(/_/g, ' ')) +
    (d.required ? ' <span class="req">*</span>' : '') +
    '</label>' +
    input +
    '<small>' +
    esc(d.description || s.description || summarize(s)) +
    '</small></div>'
  );
}
function renderRunner() {
  const root = $('runner'),
    op = state.operations.find((x) => x.id === state.selected);
  if (!op && state.connected) {
    root.innerHTML = '<h2>No matching operations</h2><p>Try a different search or method.</p>';
    return;
  }
  if (!op) {
    root.innerHTML =
      '<h2>Operation workspace</h2><div class="empty">Select an API operation after connecting to the running backend. No API requests have been sent.</div>';
    return;
  }
  const media = Object.keys(op.body.content || {});
  const preferred = media.includes('application/json')
    ? 'application/json'
    : media.includes('application/x-www-form-urlencoded')
      ? 'application/x-www-form-urlencoded'
      : media[0] || '';
  root.innerHTML =
    '<h2 class="op-title">' +
    esc(op.name) +
    '</h2><div class="route-path">' +
    mTag(op.method) +
    ' ' +
    esc(op.path) +
    '</div><p class="summary">' +
    esc(op.description || 'Configure the request using the live OpenAPI contract.') +
    '</p><div class="button-row"><span class="chip ' +
    (isRead(op.method) ? 'ok' : 'warn') +
    '">' +
    (isRead(op.method) ? 'Read request' : 'Explicit confirmation required') +
    '</span><span class="chip">' +
    esc(policy(op)) +
    '</span></div>' +
    (op.group === 'integration'
      ? '<div class="alert">Integration callbacks may create or update records and send emails. Use only authorized test payloads and the required callback authentication; platform login alone may not authorize these routes.</div>'
      : '') +
    '<form id="operation-form"><div id="param-fields"></div>' +
    (media.length
      ? '<div class="form-section"><h3>Request details</h3><div class="field" ' +
        (media.length === 1 ? ' hidden' : '') +
        '><label for="media">Content type</label><select id="media">' +
        media
          .map(
            (m) =>
              '<option value="' +
              esc(m) +
              '"' +
              (m === preferred ? ' selected' : '') +
              '>' +
              esc(m) +
              '</option>',
          )
          .join('') +
        '</select></div><div id="body-fields"></div></div>'
      : '') +
    '<div class="form-section"><h3>Authentication</h3><label class="check"><input type="checkbox" id="use-token"> Include session Bearer token</label><small id="auth-hint" class="muted"></small><details class="advanced-options"><summary>Advanced request headers</summary><div class="field spaced"><label for="custom-headers">Additional headers (optional JSON)</label><textarea id="custom-headers" class="json-input" placeholder=\'{"X-Example-Header": "value"}\' rows="2"></textarea><small>Header values are sent only to your local configured backend and are not retained in request history.</small></div></details></div>' +
    '<div class="runner-actions"><span class="small muted" id="request-status">Ready to send</span><div class="right"><button type="button" id="runner-session" class="secondary">Session</button><button id="run" class="primary" type="submit">Run request →</button></div></div></form><div id="result-slot"></div>';
  if (state.view !== 'explorer') {
    const details = document.createElement('details');
    details.className = 'technical';
    details.innerHTML = '<summary>API details</summary>';
    root.querySelector('.op-title').after(details);
    details.append(root.querySelector('.route-path'), root.querySelector('.summary'));
    if (op.group === 'incidents' && op.method === 'POST') $('run').textContent = 'Review incident';
  }
  let pdesc = op.params
    .filter((x) => ['path', 'query', 'header'].includes(x.in))
    .map((x) => ({
      name: x.name,
      required: x.required || x.in === 'path',
      schema: x.schema || {},
      description: x.description,
      in: x.in,
    }));
  syncAuth(op);
  for (const key of schemes(op).filter((x) => x.type === 'apiKey' && x.in === 'header')) {
    if (!pdesc.some((d) => d.name.toLowerCase() === key.name.toLowerCase()))
      pdesc.push({ in: 'header', name: key.name, required: true, schema: { format: 'password' } });
  }
  if (op.group === 'integration') {
    if (!pdesc.some((d) => d.in === 'header' && /key|secret|signature/i.test(d.name)))
      pdesc.push({ in: 'header', name: 'X-API-Key', required: true, schema: { format: 'password' } });
    for (const d of pdesc) if (d.in === 'header' && secretName(d.name)) d.required = true;
    $('run').disabled = true;
    $('operation-form').insertAdjacentHTML(
      'afterbegin',
      '<label class="check"><input id="unlock" type="checkbox" required> Enable developer testing for this callback</label>',
    );
    $('unlock').onchange = () => {
      $('run').disabled = !$('unlock').checked;
    };
  }
  $('param-fields').innerHTML = pdesc.length
    ? '<div class="form-section"><h3>Parameters</h3><div class="form-grid">' +
      pdesc.map(fieldHtml).join('') +
      '</div></div>'
    : '';
  let bdesc = [],
    rawMode = false,
    bodySchema = {};
  function renderBody() {
    if (!media.length) return;
    const type = $('media').value;
    bodySchema = normalize(op.body.content[type]?.schema || {});
    bdesc = Object.entries(bodySchema.properties || {}).map(([name, schema]) => ({
      name,
      schema,
      required: (bodySchema.required || []).includes(name),
      in: 'body',
    }));
    rawMode =
      !bdesc.length ||
      !['application/json', 'application/x-www-form-urlencoded', 'multipart/form-data'].includes(type);
    if (type === 'multipart/form-data' && !bdesc.length) rawMode = true;
    const sample = JSON.stringify(schemaExample(bodySchema), null, 2);
    $('body-fields').innerHTML =
      '<div class="spaced">' +
      (!rawMode && type === 'application/json'
        ? '<div class="button-row"><button type="button" id="toggle-body" class="secondary small">Edit raw JSON</button></div>'
        : '') +
      '<div id="body-inputs" class="form-grid spaced">' +
      (rawMode
        ? '<div class="field wide"><label for="raw-body">Request body</label><textarea id="raw-body" class="json-input" ' +
          (op.body.required ? 'required' : '') +
          '>' +
          esc(type.includes('json') ? sample : '') +
          '</textarea></div>'
        : bdesc.map((d, i) => fieldHtml(d, pdesc.length + i)).join('')) +
      '</div></div>';
    const inputFor = (name) => {
      const i = bdesc.findIndex((d) => d.name === name);
      return i < 0 ? null : $('field-' + (pdesc.length + i));
    };
    const action = inputFor('action');
    if (op.group === 'integration' && action && inputFor('servicenow_user_sys_id')) {
      action.onchange = () => {
        for (const [k, v] of [
          ['servicenow_user_sys_id', 'approved'],
          ['reason', 'rejected'],
          ['rejection_reason', 'rejected'],
        ]) {
          const field = inputFor(k);
          if (!field) continue;
          field.disabled = field.closest('.field').hidden = action.value !== v;
          field.required =
            !field.disabled && (v === 'approved' || bdesc.find((d) => d.name === k).required);
          if (field.disabled) field.value = '';
          if (v === 'approved')
            field.closest('.field').querySelector('small').textContent = 'Required for approval';
        }
      };
      action.onchange();
    }
    if (inputFor('justification') && authRoute(op, 'access-request')) {
      const el = inputFor('justification');
      el.required = true;
      el.placeholder = 'Explain why you need platform access';
      el.closest('.field').querySelector('small').textContent = 'Required for access requests';
    }
    if (
      inputFor('refresh_token') &&
      state.refreshToken &&
      (authRoute(op, 'refresh') || authRoute(op, 'logout'))
    ) {
      const field = inputFor('refresh_token');
      field.disabled = true;
      field.required = false;
      field.placeholder = 'Using the current session automatically';
      if ($('toggle-body')) $('toggle-body').remove();
    }
    if ((op.group === 'integration' || bdesc.some((d) => secretName(d.name))) && $('toggle-body'))
      $('toggle-body').remove();
    if ($('toggle-body'))
      $('toggle-body').onclick = () => {
        if (!rawMode) {
          let values = {};
          try {
            values = collectBodyFields(bdesc, pdesc.length);
          } catch {
            values = schemaExample(bodySchema);
          }
          rawMode = true;
          $('body-inputs').innerHTML =
            '<div class="field wide"><label for="raw-body">JSON body</label><textarea id="raw-body" class="json-input">' +
            esc(JSON.stringify(values, null, 2)) +
            '</textarea></div>';
          $('toggle-body').textContent = 'Use generated fields';
        } else renderBody();
      };
  }
  if (media.length) {
    renderBody();
    $('media').onchange = renderBody;
  }
  $('runner-session').onclick = openSession;
  $('operation-form').onsubmit = async (e) => {
    e.preventDefault();
    if (state.requestBusy) return;
    try {
      if (needsBearer(op) && !state.token && state.view !== 'explorer')
        throw Error('Sign in to continue. Your form will stay here.');
      let target = op.path;
      const query = new URLSearchParams(),
        headers = {};
      for (let i = 0; i < pdesc.length; i++) {
        const d = pdesc[i],
          value = fieldValue(d, i);
        if (value === undefined) {
          if (d.required) throw Error('Required parameter: ' + d.name);
          continue;
        }
        if (d.in === 'path')
          target = target.replace('{' + d.name + '}', encodeURIComponent(String(value)));
        else if (d.in === 'query') {
          if (Array.isArray(value)) value.forEach((x) => query.append(d.name, String(x)));
          else query.set(d.name, typeof value === 'object' ? JSON.stringify(value) : String(value));
        } else if (d.in === 'header') headers[d.name] = String(value);
      }
      if (/\{[^}]+\}/.test(target)) throw Error('Fill every path parameter.');
      if (query.size) target += '?' + query.toString();
      const extra = $('custom-headers').value.trim();
      if (extra) {
        const parsed = JSON.parse(extra);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed))
          throw Error('Additional headers must be a JSON object.');
        for (const [k, v] of Object.entries(parsed)) {
          if (typeof v !== 'string') throw Error('Header values must be strings.');
          if (/^authorization$/i.test(k) && op.group === 'integration')
            throw Error('Use the webhook key for callbacks.');
          if (Object.keys(headers).some((x) => x.toLowerCase() === k.toLowerCase()))
            throw Error('Header already set in parameters.');
          headers[k] = v;
        }
      }
      if (
        $('use-token').checked &&
        state.token &&
        !Object.keys(headers).some((k) => k.toLowerCase() === 'authorization')
      )
        headers.Authorization = 'Bearer ' + state.token;
      let body;
      if (media.length) {
        const type = $('media').value;
        if (rawMode) {
          const raw = $('raw-body').value;
          if (raw || op.body.required) {
            if (type.includes('json')) body = JSON.stringify(JSON.parse(raw));
            else body = raw;
            headers['Content-Type'] = type;
          }
        } else {
          const values = collectBodyFields(bdesc, pdesc.length);
          if (type === 'application/x-www-form-urlencoded') {
            body = new URLSearchParams(Object.entries(values).map(([k, v]) => [k, String(v)]));
            headers['Content-Type'] = type;
          } else if (type === 'multipart/form-data') {
            body = new FormData();
            for (const [k, v] of Object.entries(values))
              body.append(
                k,
                v instanceof File ? v : typeof v === 'object' ? JSON.stringify(v) : String(v),
              );
          } else {
            body = JSON.stringify(values);
            headers['Content-Type'] = type;
          }
        }
      }
      if (authRoute(op, 'logout') && state.token && !headers.Authorization)
        throw Error('Select the current Bearer token to sign out.');
      if (!isRead(op.method) && !(await confirmWrite(op.method + ' ' + target.split('?')[0]))) return;
      const form = e.target;
      state.requestBusy = true;
      $('run').disabled = true;
      $('request-status').textContent = 'Waiting for backend…';
      $('result-slot').innerHTML =
        '<div class="loading">Sending the authorized request. AI operations can take a little longer.</div>';
      const result = await send(op, target, headers, body);
      if (!form.isConnected) {
        if (result.ended || result.captured || state.view === 'activity') render();
        if (result.note) toast(result.note);
        return;
      }
      if (result.ended || result.captured) renderRunner();
      state.lastResult = { op: op.id, ...result };
      if (state.selected === op.id && $('result-slot')) showResult(state.lastResult);
      if ($('request-status'))
        $('request-status').textContent = result.status
          ? 'Completed · HTTP ' + result.status
          : 'Request failed';
      if (result.ended) toast(result.note);
      else if (result.status >= 200 && result.status < 300)
        toast(result.note || 'Request completed successfully');
    } catch (err) {
      if ($('result-slot'))
        $('result-slot').innerHTML = '<div class="alert error">' + esc(err.message) + '</div>';
      if ($('request-status')) $('request-status').textContent = 'Check request inputs';
    } finally {
      state.requestBusy = false;
      if (e.target.isConnected && $('run')) $('run').disabled = !!$('unlock') && !$('unlock').checked;
      e.target.querySelectorAll('input[type=password],#custom-headers').forEach((x) => (x.value = ''));
    }
  };
  if (state.lastResult?.op === op.id) showResult(state.lastResult);
}
function fieldValue(d, i) {
  const s = normalize(d.schema || {}),
    el = $('field-' + i),
    v = el?.value;
  if (el?.disabled) return d.name === 'refresh_token' ? state.refreshToken : undefined;
  if (s.format === 'binary') return el.files[0] || undefined;
  if (v === undefined || v === '') return undefined;
  if (s.type === 'integer' || s.type === 'number') {
    const n = Number(v);
    if (!Number.isFinite(n) || (s.type === 'integer' && !Number.isInteger(n)))
      throw Error('Invalid number: ' + d.name);
    return n;
  }
  if (s.type === 'boolean') return v === 'true';
  if (s.type === 'array' || s.type === 'object' || s.properties) return JSON.parse(v);
  if (s.enum) {
    const exact = s.enum.find((x) => String(x) === v);
    return exact ?? v;
  }
  return v;
}
function collectBodyFields(desc, offset) {
  const obj = {};
  desc.forEach((d, i) => {
    const v = fieldValue(d, offset + i);
    if (v === undefined) {
      if (d.required) throw Error('Required field: ' + d.name);
    } else obj[d.name] = v;
  });
  return obj;
}
function confirmWrite(route) {
  return new Promise((resolve) => {
    $('confirm-route').textContent = route;
    const d = $('confirm-dialog');
    d.returnValue = 'cancel';
    d.addEventListener('close', () => resolve(d.returnValue === 'run'), { once: true });
    d.showModal();
  });
}
function redact(value) {
  if (Array.isArray(value)) return value.map(redact);
  if (value && typeof value === 'object')
    return Object.fromEntries(
      Object.entries(value).map(([k, v]) => [
        k,
        secretName(k) ||
        (k === 'code' && /^\d{4,10}$/.test(String(v))) ||
        /^(input|ctx|raw_body|headers|request_body)$/i.test(k)
          ? '[redacted]'
          : redact(v),
      ]),
    );
  if (typeof value === 'string')
    return value
      .replace(/Bearer\s+[^\s",]+|eyJ[\w-]+\.[\w-]+\.[\w-]+/gi, '[redacted]')
      .replace(
        /((?:password|refresh_token|access_token|api[_-]?key|secret)\s*[:=]\s*)[^\s,&]+/gi,
        '$1[redacted]',
      );
  return value;
}
function clearSession() {
  Object.assign(state, { token: '', refreshToken: '', user: null, lastResult: null, activity: [] });
  setConnection();
}
function acceptTokens(data, refresh) {
  const x = [data, data?.data, data?.token, data?.tokens].find(
    (v) => typeof v?.access_token === 'string' && v.access_token,
  );
  if (!x) return false;
  if (!refresh) clearSession();
  state.token = x.access_token;
  if (typeof x.refresh_token === 'string' && x.refresh_token) state.refreshToken = x.refresh_token;
  setConnection();
  return true;
}
function sessionPayload(op, values = {}) {
  const content = op.body.content || {};
  const type = Object.keys(content).find((x) =>
    ['application/json', 'application/x-www-form-urlencoded'].includes(x),
  );
  const headers = {};
  if (needsBearer(op)) headers.Authorization = 'Bearer ' + state.token;
  let body;
  if (type) {
    const schema = normalize(content[type].schema);
    if (schema.properties?.refresh_token) {
      if (!state.refreshToken && schema.required?.includes('refresh_token'))
        throw Error('This operation requires a refresh token. Sign in again.');
      if (state.refreshToken) values.refresh_token = state.refreshToken;
    }
    headers['Content-Type'] = type;
    body = type === 'application/json' ? JSON.stringify(values) : new URLSearchParams(values);
  }
  return [op, op.path, headers, body];
}
async function request(op, target, headers, body) {
  try {
    const response = await fetch('/bridge' + target, {
      method: op.method,
      headers,
      body: isRead(op.method) ? undefined : body,
    });
    const text = await response.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
    return { status: response.status, data, ok: response.ok };
  } catch {
    return {
      status: 0,
      data: { detail: 'Unable to reach the workspace. Check the local server.' },
      ok: false,
    };
  }
}
async function profile() {
  const op = endpoint('me');
  if (!op || !state.token) return;
  const r = await request(...sessionPayload(op));
  if (r.ok) {
    state.user = redact(r.data?.data || r.data);
    setConnection();
  }
  if (r.status === 401) clearSession();
}
async function send(op, target, headers = {}, body) {
  const start = performance.now(),
    refresh = authRoute(op, 'refresh'),
    logout = authRoute(op, 'logout');
  const login = authRoute(op, 'token') || authRoute(op, 'login');
  const own = !!state.token && headers.Authorization === 'Bearer ' + state.token;
  let r = await request(op, target, headers, body);
  let note = '',
    ended = false,
    captured = false;
  if (r.status === 401 && own && !logout && !refresh && !login) {
    const renew = endpoint('refresh');
    if (renew && state.refreshToken) {
      const next = await request(...sessionPayload(renew));
      if (next.ok && acceptTokens(next.data, true)) {
        if (isRead(op.method)) {
          r = await request(op, target, { ...headers, Authorization: 'Bearer ' + state.token }, body);
          note = 'Session renewed. Read request retried once.';
          if (r.status === 401) ended = true;
        } else
          note = 'Session renewed. The write was not repeated. Review the request before sending again.';
      } else if ([400, 401, 403, 422].includes(next.status)) ended = true;
      else note = 'Could not renew the session. Check the connection or sign in again.';
    } else ended = true;
  }
  if (r.ok && (login || refresh)) {
    captured = acceptTokens(r.data, refresh);
    if (captured) {
      await profile();
      ended = !state.token;
      note = refresh
        ? 'Session refreshed. The latest tokens are in use.'
        : 'Signed in. Open Account to manage your session.';
    } else note = 'The server returned no access token.';
  }
  if (
    refresh &&
    [400, 401, 403].includes(r.status) &&
    state.refreshToken &&
    String(body).includes(state.refreshToken)
  )
    ended = true;
  if (logout && (r.ok || (own && r.status === 401))) ended = true;
  if (ended) {
    clearSession();
    note =
      logout && r.ok
        ? 'Signed out. Session and history cleared.'
        : 'Session expired. Please sign in again.';
  }
  if (authRoute(op, 'me') && own && r.ok) {
    state.user = redact(r.data?.data || r.data);
    setConnection();
  }
  if (r.status === 403 && !ended && !note)
    note = 'Access denied. Check the permissions for this operation.';
  const safeData = redact(r.data);
  const result = {
    path: op.path,
    status: r.status,
    data: safeData,
    duration: Math.round(performance.now() - start),
    captured,
    ended,
    note,
  };
  if (!ended) {
    let output = JSON.stringify(result.data, null, 2);
    if (typeof r.data === 'string')
      output = r.data ? 'Plain text is omitted from history for privacy.' : '(No response body)';
    if (output.length > 65536)
      output = output.slice(0, 65536) + '\n… Preview truncated at 64K characters.';
    state.activity.unshift({
      method: op.method,
      path: op.path,
      name: op.name,
      status: r.status,
      duration: result.duration,
      time: new Date().toLocaleTimeString(),
      output,
    });
    state.activity.length = Math.min(50, state.activity.length);
  }
  return result;
}
function showResult(result) {
  const slot = $('result-slot');
  if (!slot) return;
  const d = result.data;
  const arr = Array.isArray(d)
    ? d
    : ['items', 'results', 'data', 'candidates', 'incidents'].map((k) => d?.[k]).find(Array.isArray);
  const rows = arr?.filter((x) => x && typeof x === 'object' && !Array.isArray(x));
  let table =
    arr?.length === 0 && result.status === 200
      ? '<div class="empty">' +
        (result.path?.includes('/candidates/pending')
          ? 'No problem candidates are waiting for review.'
          : 'No matching records were returned.') +
        '</div>'
      : '';
  if (rows?.length) {
    const keys = [...new Set(rows.flatMap((x) => Object.keys(x)))]
      .filter((k) => rows.some((x) => x[k] === null || typeof x[k] !== 'object'))
      .slice(0, 7);
    if (keys.length)
      table =
        '<div class="table-scroll"><table><thead><tr>' +
        keys.map((k) => '<th>' + esc(k.replace(/_/g, ' ')) + '</th>').join('') +
        '</tr></thead><tbody>' +
        rows
          .slice(0, 30)
          .map(
            (x) =>
              '<tr>' +
              keys
                .map(
                  (k) =>
                    '<td>' +
                    esc(typeof x[k] === 'object' ? JSON.stringify(x[k]) : (x[k] ?? '—')) +
                    '</td>',
                )
                .join('') +
              '</tr>',
          )
          .join('') +
        '</tbody></table></div>' +
        (rows.length > 30
          ? '<p class="small muted">Showing first 30 rows. See complete response below.</p>'
          : '');
  }
  const output = typeof d === 'string' ? d : JSON.stringify(d, null, 2);
  slot.innerHTML =
    '<div class="result"><div class="result-head"><div>' +
    statusChip(result.status) +
    ' <strong>Response</strong> · ' +
    result.duration +
    ' ms</div><button type="button" class="secondary small" id="copy-response">Copy response</button></div><div class="result-body">' +
    (result.note ? '<div class="alert info">' + esc(result.note) + '</div>' : '') +
    table +
    '<pre>' +
    esc(output || '(No response body)') +
    '</pre></div></div>';
  $('copy-response').onclick = async () => {
    try {
      await navigator.clipboard.writeText(output || '');
      toast('Response copied. Review data before sharing.');
    } catch {
      toast('Clipboard access unavailable. Select response text manually.');
    }
  };
}
function activity() {
  $('content').innerHTML =
    head(
      'Request history',
      'Open a request to review its response. The last 50 entries stay in this tab until sign-out or reload.',
      '<button id="clear-history" class="secondary">Clear history</button>',
    ) +
    '<section class="panel"><div class="route-filter"><input id="history-search" type="search" placeholder="Search operation, path or status" aria-label="Search requests"><select id="history-filter" aria-label="Filter by outcome"><option value="">All results</option><option value="ok">Successful</option><option value="error">Errors</option></select></div><div id="history-rows"></div></section>';
  function update() {
    const q = $('history-search').value.trim().toLowerCase(),
      filter = $('history-filter').value;
    const rows = state.activity.filter(
      (a) =>
        [a.method, a.name, a.path, a.status].join(' ').toLowerCase().includes(q) &&
        (!filter || filter === (a.status >= 200 && a.status < 300 ? 'ok' : 'error')),
    );
    $('history-rows').innerHTML =
      rows
        .map(
          (
            a,
          ) => `<details class="record"><summary>${mTag(a.method)}<span><strong>${esc(a.name)}</strong><small>${esc(a.path)} · ${esc(a.time)} · ${a.duration} ms</small></span>${statusChip(a.status)}</summary>
   <div class="result"><div class="result-head"><strong>Saved response</strong><button class="secondary small">Copy response</button></div><div class="result-body"><pre>${esc(a.output)}</pre></div></div></details>`,
        )
        .join('') ||
      '<div class="empty">' +
        (state.activity.length
          ? 'No matching requests.'
          : 'Run an operation to see its response here.') +
        '</div>';
    $('history-rows')
      .querySelectorAll('button')
      .forEach(
        (b, i) =>
          (b.onclick = async () => {
            try {
              await navigator.clipboard.writeText(rows[i].output);
              toast('Response copied. Review data before sharing.');
            } catch {
              toast('Select the response text to copy it.');
            }
          }),
      );
  }
  $('history-search').oninput = update;
  $('history-filter').onchange = update;
  update();
  $('clear-history').onclick = () => {
    state.activity = [];
    state.lastResult = null;
    activity();
    toast('Request history cleared');
  };
}
function settings() {
  $('content').innerHTML =
    head('Settings', 'Local API connection and workspace safety.') +
    '<div class="lower-grid"><section class="panel"><h2>Backend connection</h2><p role="status">' +
    (state.connected ? state.operations.length + ' operations loaded' : 'API offline') +
    '</p><div class="field"><label>Backend origin</label><input readonly value="' +
    esc(state.backend) +
    '"></div><p class="small muted">The loopback API origin is controlled by BACKEND_URL when launching this workspace. No changes to your backend CORS, .env, or application files are needed.</p><div class="button-row"><button class="primary" id="settings-refresh">Reload OpenAPI</button><button class="secondary" id="settings-session">Manage session</button></div>' +
    offlineNotice() +
    '</section><section class="panel"><h2>Session and request safety</h2><div class="activity-row"><div><strong>Token storage</strong><small>Memory only; cleared on reload</small></div><span class="chip ok">Private</span></div><div class="activity-row"><div><strong>Write confirmation</strong><small>Runner writes require confirmation. Session renewal is automatic.</small></div><span class="chip ok">Enabled</span></div><div class="activity-row"><div><strong>Live data</strong><small>No mocked records in this workspace</small></div><span class="chip ok">Live only</span></div><p class="small muted">Requests you explicitly run can still modify the backend, trigger ServiceNow callbacks or send email. Use controlled test records.</p></section></div>';
  $('settings-refresh').onclick = load;
  $('settings-session').onclick = openSession;
}
function render() {
  nav();
  setConnection();
  if (state.view === 'overview') overview();
  else if (state.view === 'activity') activity();
  else if (state.view === 'settings') settings();
  else operationPage();
}
function openSession() {
  if (state.requestBusy) return toast('Wait for the active request to finish.');
  const dialog = $('session-dialog'),
    root = $('session-content');
  const login = endpoint('token') || endpoint('login'),
    refresh = endpoint('refresh'),
    logout = endpoint('logout');
  const user = state.user;
  const secrets = [
    ['Access', state.token],
    ['Refresh', state.refreshToken],
  ].filter((x) => x[1]);
  root.innerHTML =
    (state.token
      ? `
  <h2>Account</h2>
  <div class="identity"><strong>${esc(user?.full_name || user?.username || 'Session loaded')}</strong>
   <small>${user ? esc([user.username, user.email].filter(Boolean).join(' · ')) : 'Profile unavailable. Check your API connection.'}</small></div>
  <div class="button-row spaced">
  ${refresh && state.refreshToken ? '<button class="secondary" id="refresh-session">Refresh session</button>' : ''}
  ${logout ? '<button class="primary" id="logout">Sign out</button>' : ''}</div>
  <details class="advanced-options" id="dev-tokens"><summary>Developer tools · Session tokens</summary>
   <p>Keep tokens private. Avoid screen sharing and clear your clipboard after use.</p>
   ${secrets.map(([label], i) => `<div class="field"><label for="secret-${i}">${label} token</label><div class="secret-row"><input id="secret-${i}" readonly type="password" placeholder="Hidden"><button class="secondary small reveal">Show</button><button class="secondary small copy">Copy</button></div></div>`).join('')}
  </details>
  <details class="advanced-options"><summary>Clear this tab only</summary><p>Use this if the server is unavailable. This does not revoke your server session.</p><button class="secondary" id="forget">Clear local session</button></details>`
      : `
  <h2>Sign in</h2>
  ${login ? `<form id="login-form" class="session-fields"><div class="field"><label for="login-user">Username</label><input id="login-user" autocomplete="username" required></div><div class="field"><label for="login-pass">Password</label><input id="login-pass" type="password" autocomplete="current-password" required></div><button class="primary" id="login-action">Sign in</button></form>` : '<p>Connect the backend to sign in.</p>'}
  <details class="advanced-options"><summary>Use an existing access token</summary><div class="field"><label for="manual-token">Access token</label><input id="manual-token" type="password" autocomplete="off"></div><button id="save-token" class="secondary spaced">Use token</button></details>`) +
    '<p id="session-message" role="status"></p><div class="dialog-actions"><button id="close-session" class="secondary">Close</button></div>';
  const message = (t) => ($('session-message').textContent = t);
  function finish(note, reset = false) {
    dialog.close();
    if (reset || state.view === 'activity') render();
    else if ($('runner')) {
      const op = state.operations.find((o) => o.id === state.selected);
      if (op && (authRoute(op, 'refresh') || authRoute(op, 'logout') || authRoute(op, 'token')))
        renderRunner();
      else if (op) syncAuth(op);
    }
    toast(note);
  }
  async function run(fn) {
    if (state.requestBusy) return;
    state.requestBusy = true;
    dialog.oncancel = (e) => e.preventDefault();
    root.querySelectorAll('button').forEach((b) => (b.disabled = true));
    message('Contacting the API…');
    try {
      await fn();
    } catch (e) {
      message(e.message);
    } finally {
      state.requestBusy = false;
      dialog.oncancel = null;
      root.querySelectorAll('button').forEach((b) => (b.disabled = false));
      if ($('login-pass')) $('login-pass').value = '';
    }
  }
  function handle(r) {
    if (r.ended || r.captured) return finish(r.note, r.ended);
    message(
      r.note ||
        r.data?.error?.message ||
        r.data?.message ||
        (typeof r.data?.detail === 'string' ? r.data.detail : 'Request failed · ' + r.status),
    );
  }
  $('close-session').onclick = () => dialog.close();
  if ($('login-form'))
    $('login-form').onsubmit = (e) => {
      e.preventDefault();
      run(async () =>
        handle(
          await send(
            ...sessionPayload(login, {
              username: $('login-user').value.trim(),
              password: $('login-pass').value,
            }),
          ),
        ),
      );
    };
  if ($('save-token'))
    $('save-token').onclick = () =>
      run(async () => {
        const token = $('manual-token')
          .value.trim()
          .replace(/^Bearer\s+/i, '');
        if (!token) return message('Enter your access token.');
        clearSession();
        state.token = token;
        await profile();
        setConnection();
        if (!state.token) {
          if (state.view === 'activity') render();
          return message('The API rejected this token.');
        }
        finish('Access token loaded.');
      });
  if ($('logout'))
    $('logout').onclick = () => run(async () => handle(await send(...sessionPayload(logout))));
  if ($('refresh-session'))
    $('refresh-session').onclick = () => run(async () => handle(await send(...sessionPayload(refresh))));
  if ($('forget'))
    $('forget').onclick = () => {
      clearSession();
      finish('Local session cleared.', true);
    };
  const hide = () =>
    root.querySelectorAll('.reveal').forEach((b, i) => {
      const input = $('secret-' + i);
      input.type = 'password';
      input.value = '';
      b.textContent = 'Show';
    });
  root.querySelectorAll('.reveal').forEach(
    (b, i) =>
      (b.onclick = () => {
        const input = $('secret-' + i),
          show = input.type === 'password';
        hide();
        if (show) {
          input.value = secrets[i][1];
          input.type = 'text';
          b.textContent = 'Hide';
        }
      }),
  );
  root.querySelectorAll('.copy').forEach(
    (b, i) =>
      (b.onclick = async () => {
        try {
          await navigator.clipboard.writeText(secrets[i][1]);
          if (dialog.open) message(secrets[i][0] + ' token copied.');
        } catch {
          if (dialog.open) message('Clipboard unavailable. Use Show and copy manually.');
        }
      }),
  );
  if ($('dev-tokens')) $('dev-tokens').ontoggle = hide;
  dialog.onclose = () => root.replaceChildren();
  dialog.showModal();
}
$('home').onclick = () => go('overview');
document.addEventListener('click', (e) => {
  if (!e.target.closest('#more') && $('more')) $('more').open = false;
});
$('refresh').onclick = load;
$('session-btn').onclick = openSession;
$('menu-toggle').onclick = () => $('sidebar').classList.toggle('open');
$('global-search').oninput = (e) => {
  state.global = e.target.value;
  state.filter = '';
  state.view = 'explorer';
  state.selected = null;
  state.lastResult = null;
  render();
};
document.addEventListener('keydown', (e) => {
  if (
    e.key === '/' &&
    !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName) &&
    !document.querySelector('dialog[open]')
  ) {
    e.preventDefault();
    go('explorer');
    $('route-search').focus();
  }
});
render();
load();
