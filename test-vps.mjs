import cp from 'node:child_process'
import {syncBuiltinESMExports} from 'node:module'
import {EventEmitter} from 'node:events'
import {PassThrough} from 'node:stream'
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import http from 'node:http'
import {pbkdf2Sync,randomBytes} from 'node:crypto'
const dir=mkdtempSync(tmpdir()+'/nai-vps-')
const password=randomBytes(24).toString('hex')
const salt=randomBytes(16)
writeFileSync(dir+'/admin',JSON.stringify({salt:salt.toString('hex'),hash:pbkdf2Sync(password,salt,600000,32,'sha256').toString('hex')}))
writeFileSync(dir+'/wrap',randomBytes(32))
const remote='http://127.0.0.1:8788'
const headers={'X-Local':'1'}
const login=p=>fetch(remote+'/login',{method:'POST',headers,body:JSON.stringify({password:p})})
process.env.NAI_HOME=process.env.CREDENTIALS_DIRECTORY=dir
process.env.PORT='18787'
process.argv.push('--vps')
let gateway
const create=http.createServer
http.createServer=(...args)=>gateway=create(...args)
cp.spawn=(file,args,opts)=>{
 assert(!JSON.stringify([args,opts]).includes('fake-origin-token'))
 const child=new EventEmitter()
 child.stderr=new PassThrough()
 setImmediate(()=>child.stderr.write('https://mock.trycloudflare.com Registered tunnel connection'))
 return child
}
syncBuiltinESMExports()
let key
for(let i=0;i<2;i++){
 const {server}=await import('./server.mjs?run='+i)
 await new Promise(r=>setTimeout(r,100))
 assert.match(await (await fetch(remote+'/')).text(),/current-password/)
 assert.equal((await fetch('http://127.0.0.1:18787/settings',{headers})).status,401)
 for(const path of ['/calls','/calls/1','/settings'])assert.equal((await fetch(remote+path,{headers})).status,401)
 const opts={method:'PUT',headers,body:JSON.stringify({token:'fake-origin-token'})}
 assert.equal((await fetch(remote+'/settings/token',opts)).status,401)
 assert.equal((await login('wrong')).status,401)
 const resp=await login(password)
 assert.equal(resp.status,200)
 const session=resp.headers.get('set-cookie')
 assert.match(session,/HttpOnly.*SameSite=Strict.*Secure/)
 const auth={...headers,Cookie:session.split(';')[0]}
 assert.match(await (await fetch(remote+'/',{headers:auth})).text(),/keyDialog/)
 const settings=async()=>await (await fetch(remote+'/settings',{headers:auth})).json()
 assert.equal((await settings()).ready,!!i)
 assert.equal((await fetch(remote+'/settings/token',{...opts,headers:auth})).status,200)
 const cfg=await settings()
 assert(cfg.ready)
 assert.equal(cfg.tunnel,'https://mock.trycloudflare.com')
 assert(!JSON.stringify(cfg).includes('fake-origin-token'))
 if(i)assert.equal(key,cfg.key)
 key=cfg.key
 assert.equal((await fetch(remote+'/calls',{headers:auth})).status,200)
 assert.equal((await fetch(remote+'/ai/generate-image',{method:'POST',headers:auth})).status,401)
 assert.equal((await fetch(remote+'/logout',{method:'POST',headers:auth})).status,200)
 assert.equal((await fetch(remote+'/settings',{headers:auth})).status,401)
 await Promise.all([server,gateway].map(s=>new Promise(r=>s.close(r))))
}
console.log('VPS PASS')


