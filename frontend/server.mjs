import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const port = Number(process.env.UI_PORT || 5177);
const dockerMode = process.env.ITSM_DOCKER_MODE === '1';
const backend = new URL(process.env.BACKEND_URL || 'http://127.0.0.1:8000');
if (!Number.isInteger(port)||port<1024||port>65535) throw Error('UI_PORT must be 1024–65535');
const allowedBackend = dockerMode
  ? backend.origin === 'http://backend:8000'
  : ['http:','https:'].includes(backend.protocol) && ['localhost','127.0.0.1','[::1]'].includes(backend.hostname);
if (!allowedBackend||backend.username||backend.password||backend.pathname!=='/'||backend.search||backend.hash) throw Error(dockerMode ? 'Docker mode requires BACKEND_URL=http://backend:8000' : 'BACKEND_URL must be a loopback origin, e.g. http://127.0.0.1:8000');
const root=path.join(path.dirname(fileURLToPath(import.meta.url)),'public');
const allowedHosts=new Set(['127.0.0.1:'+port,'localhost:'+port]);
const allowedOrigins=new Set([...allowedHosts].map(x=>'http://'+x));
const assets={'/favicon.svg':['favicon.svg','image/svg+xml'],'/mark.svg':['mark.svg','image/svg+xml'],'/flow.svg':['flow.svg','image/svg+xml'],'/manrope.woff2':['manrope.woff2','font/woff2'],'/':['index.html','text/html; charset=utf-8'],'/app.js':['app.js','text/javascript; charset=utf-8'],'/style.css':['style.css','text/css; charset=utf-8']};
const deniedHeaders=new Set(['host','connection','keep-alive','transfer-encoding','upgrade','content-length','cookie','origin','referer','accept-encoding','expect','te','trailer','proxy-authorization','proxy-authenticate','via','forwarded']);
const security={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"};
function reply(res,status,obj){res.writeHead(status,{'Content-Type':'application/json; charset=utf-8',...security});res.end(JSON.stringify(obj))}
async function body(req){const chunks=[];let size=0;for await(const c of req){size+=c.length;if(size>5*1024*1024)throw Error('Request exceeds 5 MB');chunks.push(c)}return Buffer.concat(chunks)}
const server=http.createServer(async(req,res)=>{
 try {
  if(!allowedHosts.has(req.headers.host)||req.headers.origin&&!allowedOrigins.has(req.headers.origin)||['cross-site','same-site'].includes(req.headers['sec-fetch-site'])) return reply(res,403,{detail:'Local same-origin workspace only.'});
  const url=new URL(req.url,'http://127.0.0.1:'+port);
  if(!req.url.startsWith('/')||req.url.startsWith('//'))return reply(res,400,{detail:'Invalid request URL.'});
  if(url.pathname==='/workspace/config'&&req.method==='GET')return reply(res,200,{backend:backend.origin,workspacePort:port});
  if(url.pathname.startsWith('/bridge/')){
   if(!['GET','HEAD'].includes(req.method)&&!allowedOrigins.has(req.headers.origin))return reply(res,403,{detail:'Valid local origin required.'});
   if(!['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'].includes(req.method))return reply(res,405,{detail:'Method not supported'});
   const suffix=req.url.slice('/bridge'.length);
   if(!suffix.startsWith('/')||suffix.startsWith('//')||/[\\]/.test(suffix)||/%(?:2f|5c|2e)/i.test(suffix.split('?')[0]))return reply(res,400,{detail:'Unsupported API path'});
   const target=new URL(suffix,backend.origin);
   if(target.origin!==backend.origin)return reply(res,400,{detail:'External target rejected'});
   const headers=new Headers();
   for(const [key,value] of Object.entries(req.headers)){
    if(deniedHeaders.has(key)||key.startsWith('sec-')||key.startsWith('proxy-')||key.startsWith('x-forwarded-')||['user-agent','cache-control','pragma'].includes(key))continue;
    if(typeof value==='string')headers.set(key,value);
   }
   const data=['GET','HEAD'].includes(req.method)?undefined:await body(req);
   let response;
   try{response=await fetch(target,{method:req.method,headers,body:data?.length?data:undefined,redirect:'manual',signal:AbortSignal.timeout(180000)})}
   catch(e){return reply(res,e.name==='TimeoutError'?504:502,{detail:'Could not reach local FastAPI backend. Confirm it is running at '+backend.origin+'.'})}
   if(response.status>=300&&response.status<400)return reply(res,502,{detail:'Backend returned a redirect. Check the exact endpoint path; redirects are not followed.'});
   const bytes=Buffer.from(await response.arrayBuffer());
   res.writeHead(response.status,{'Content-Type':'text/plain; charset=utf-8',...security});
   return res.end(['HEAD'].includes(req.method)||[204,304].includes(response.status)?undefined:bytes);
  }
  if(req.method==='GET'&&Object.hasOwn(assets,url.pathname)){
   const [f,type]=assets[url.pathname];res.writeHead(200,{'Content-Type':type,...security});return res.end(await readFile(path.join(root,f)));
  }
  return reply(res,404,{detail:'Not found'});
 }catch(e){if(!res.headersSent)reply(res,400,{detail:'Workspace request failed: '+e.message});else res.end()}
});
server.listen(port,dockerMode?'0.0.0.0':'127.0.0.1',()=>console.log('\nServiceNow AI ITSM Platform\n  Open: http://127.0.0.1:'+port+'\n  API:  '+backend.origin+'\n  Stop: Ctrl+C\n'));
