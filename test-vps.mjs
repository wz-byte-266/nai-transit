import cp from 'node:child_process'
import {syncBuiltinESMExports} from 'node:module'
import {EventEmitter} from 'node:events'
import {PassThrough} from 'node:stream'
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import http from 'node:http'
const dir=mkdtempSync(tmpdir()+'/nai-vps-')
writeFileSync(dir+'/novelai','fake-origin-token')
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
 const cfg=await (await fetch('http://127.0.0.1:18787/settings',{headers:{'X-Local':'1'}})).json()
 assert(cfg.ready)
 assert.equal(cfg.tunnel,'https://mock.trycloudflare.com')
 assert(!JSON.stringify(cfg).includes('fake-origin-token'))
 if(i)assert.equal(key,cfg.key)
 key=cfg.key
 assert.equal((await fetch('http://127.0.0.1:8788/settings',{headers:{'X-Local':'1'}})).status,404)
 assert.equal((await fetch('http://127.0.0.1:8788/ai/generate-image',{method:'POST'})).status,401)
 await Promise.all([server,gateway].map(s=>new Promise(r=>s.close(r))))
}
console.log('VPS PASS')
