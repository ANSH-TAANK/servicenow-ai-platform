import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
const listen = (server) =>
  new Promise((ok) => server.listen(0, '127.0.0.1', () => ok(server.address().port)));
test('local bridge: static assets, schema, auth/body forwarding, origin isolation, redirect blocking', async (t) => {
  const calls = [];
  const backend = http.createServer(async (req, res) => {
    let body = '';
    for await (const c of req) body += c;
    calls.push({ path: req.url, method: req.method, body, authorization: req.headers.authorization });
    if (req.url === '/redirect') {
      res.writeHead(302, { location: 'https://example.com/' });
      res.end();
      return;
    }
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(
      JSON.stringify(req.url === '/openapi.json' ? { openapi: '3.1.0', paths: {} } : { ok: true }),
    );
  });
  const apiPort = await listen(backend);
  const spare = http.createServer();
  const uiPort = await listen(spare);
  await new Promise((ok) => spare.close(ok));
  const child = spawn(process.execPath, ['server.mjs'], {
    cwd: new URL('.', import.meta.url),
    env: { ...process.env, UI_PORT: String(uiPort), BACKEND_URL: 'http://127.0.0.1:' + apiPort },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  t.after(() => {
    child.kill();
    backend.close();
  });
  await once(child.stdout, 'data');
  const origin = 'http://127.0.0.1:' + uiPort;
  assert.match(await fetch(origin).then((r) => r.text()), /ServiceNow AI ITSM Platform/);
  assert.equal((await fetch(origin + '/bridge/openapi.json')).status, 200);
  assert.equal((await fetch(origin + '/bridge/api/v1/incidents', { method: 'POST' })).status, 403);
  const result = await fetch(origin + '/bridge/api/v1/incidents', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: 'Bearer local-test-token',
      Origin: origin,
    },
    body: '{"issue":"test"}',
  });
  assert.equal(result.status, 200);
  assert.equal(calls.at(-1).body, '{"issue":"test"}');
  assert.equal(calls.at(-1).authorization, 'Bearer local-test-token');
  assert.equal(
    (
      await fetch(origin + '/bridge/api/v1/incidents', {
        method: 'POST',
        headers: { Origin: 'https://external.test' },
      })
    ).status,
    403,
  );
  assert.equal((await fetch(origin + '/bridge//example.com/')).status, 400);
  assert.equal((await fetch(origin + '/bridge/redirect')).status, 502);
});

import vm from 'node:vm';
import { readFile } from 'node:fs/promises';
test('OpenAPI operation discovery, references, schema defaults, secret redaction, HTML escaping', async () => {
  const source = await readFile(new URL('./public/app.js', import.meta.url), 'utf8');
  const core = source.slice(0, source.lastIndexOf("$('home').onclick"));
  const ctx = vm.createContext({ console, document: { getElementById: () => ({}) } });
  vm.runInContext(core, ctx);
  vm.runInContext(
    `
 state.spec = {components:{schemas:{Input:{type:'object',required:['issue'],properties:{issue:{type:'string'},lookback:{type:'integer',default:90}}}}},paths:{
 "/api/v1/incidents":{post:{summary:"Create incident",requestBody:{content:{"application/json":{schema:{$ref:"#/components/schemas/Input"}}}}}},
 "/api/v1/problems/{id}":{parameters:[{name:"id",in:"path",required:true,schema:{type:"string"}}],get:{summary:"Read problem"}},
 "/api/v1/servicenow/callback":{post:{summary:"Callback"}}
 }};
 state.operations=operationsFrom(state.spec);
 globalThis.testData={
  groups:state.operations.map(x=>x.group),
  count:state.operations.length,
  pathParams:state.operations[1].params.length,
  sample:schemaExample({$ref:"#/components/schemas/Input"}),
  redacted:redact({access_token:"sensitive",data:{password:"secret",number:3}}),
  escaped:esc('<img onerror="alert(1)">')
 };
 `,
    ctx,
  );
  const got = JSON.parse(JSON.stringify(ctx.testData));
  assert.equal(got.count, 3);
  assert.deepEqual(got.groups, ['incidents', 'problems', 'integration']);
  assert.equal(got.pathParams, 1);
  assert.deepEqual(got.sample, { issue: '', lookback: 90 });
  assert.deepEqual(got.redacted, {
    access_token: '[redacted]',
    data: { password: '[redacted]', number: 3 },
  });
  assert(!got.escaped.includes('<img'));
});

test('sessions, redacted history, retry and logout', async () => {
  const src = await readFile(new URL('./public/app.js', import.meta.url), 'utf8');
  const ctx = vm.createContext({
    console,
    document: { getElementById: () => ({}) },
    performance,
    URLSearchParams,
    assert,
  });
  vm.runInContext(src.slice(0, src.lastIndexOf("$('home').onclick")), ctx);
  await vm.runInContext(
    `(async()=>{
 const get=path=>({path,group:groupOf(path),method:'GET',security:[]});
 const post=path=>({...get(path),method:'POST',body:{}});
 const refresh=post('/api/v1/auth/refresh');
 refresh.body={content:{'application/json':{schema:{properties:{refresh_token:{type:'string'}}}}}};
 const op=get('/api/v1/problems/candidates/pending');
 state.operations=[refresh,op];
 assert.equal(needsBearer(get('/health')),false);
 assert.equal(needsBearer(op),true);
 assert.equal(needsBearer(refresh),false);
 const calls=[];
 let responses=[];
 request=async(o,path,h,b)=>{calls.push([path,h.Authorization,b]);return responses.shift()};
 const denied={status:401,ok:false,data:{}};
 const ok=data=>({status:200,ok:true,data});
 const auth=()=>({Authorization:'Bearer '+state.token});
 acceptTokens({access_token:'A',refresh_token:'B'},false);
 responses=[denied,ok({access_token:'C',refresh_token:'D'}),ok([{password:'private',other:{'X-API-Key':'secretXYZ'}}])];
 const r=await send(op,op.path,auth());
 assert.equal(r.status,200);
 assert.equal(calls[1][2],JSON.stringify({refresh_token:'B'}));
 assert.equal(calls[2][1],'Bearer C');
 assert.equal(state.refreshToken,'D');
 assert(!JSON.stringify(state.activity).includes('secretXYZ'));
 responses=[denied,ok({access_token:'E',refresh_token:'F'})];
 await send(post('/incidents'),'/incidents',auth());
 assert.equal(calls.filter(c=>c[0]==='/incidents').length,1);
 assert.equal(state.refreshToken,'F');
 responses=[ok({message:'Signed out'})];
 await send(post('/auth/logout'),'/auth/logout',auth());
 assert.equal(state.token+state.refreshToken,'');
 assert.equal(state.activity.length,0);
 })()`,
    ctx,
  );
});

test('Docker mode pins the backend origin and keeps local browser restrictions', { timeout: 10000 }, async (t) => {
  const spare = http.createServer();
  const uiPort = await listen(spare);
  await new Promise((ok) => spare.close(ok));
  const child = spawn(process.execPath, ['server.mjs'], {
    cwd: new URL('.', import.meta.url),
    env: { ...process.env, ITSM_DOCKER_MODE: '1', UI_PORT: String(uiPort), BACKEND_URL: 'http://backend:8000' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  t.after(() => child.kill());
  await once(child.stdout, 'data');
  const url = 'http://127.0.0.1:' + uiPort;
  const config = await fetch(url + '/workspace/config').then((r) => r.json());
  assert.equal(config.backend, 'http://backend:8000');
  assert.equal((await fetch(url + '/workspace/config', { headers: { Origin: 'https://external.test' } })).status, 403);
  assert.equal((await fetch(url + '/bridge//example.com/')).status, 400);
});

test('non-loopback backend is rejected without Docker mode; Docker mode rejects arbitrary origins', { timeout: 10000 }, async () => {
  for (const [mode, backend] of [['0', 'http://backend:8000'], ['1', 'http://example.invalid:8000']]) {
    const child = spawn(process.execPath, ['server.mjs'], {
      cwd: new URL('.', import.meta.url),
      env: { ...process.env, ITSM_DOCKER_MODE: mode, BACKEND_URL: backend },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let stderr = '';
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    const [code] = await once(child, 'close');
    assert.notEqual(code, 0);
    assert.match(stderr, /BACKEND_URL must be a loopback origin|Docker mode requires BACKEND_URL/);
  }
});
