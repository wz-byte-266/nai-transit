import https from 'node:https'
import {PassThrough} from 'node:stream'
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import http from 'node:http'
import {randomBytes} from 'node:crypto'
const base='http://127.0.0.1:18789'
process.env.PORT='18789'
delete process.env.NAI_TOKEN
let expected
https.request=(opts,cb)=>{
 assert.equal(opts.headers.Authorization,'Bearer '+expected)
 const stream=new PassThrough()
 stream.setTimeout=()=>{}
 stream.once('data',()=>{
 const reply=new PassThrough()
 reply.statusCode=200;reply.headers={}
 cb(reply);reply.end('ok')
 })
 return stream
}
for(const mode of process.platform==='win32'?['windows','vps']:['vps']){
 const dir=mkdtempSync(tmpdir()+'/nai-save-')
 process.env.NAI_HOME=dir
 delete process.env.CREDENTIALS_DIRECTORY
 if(mode==='vps'){
 process.env.CREDENTIALS_DIRECTORY=dir
 writeFileSync(dir+'/wrap',randomBytes(32))
 }
 for(let i=0;i<2;i++){
 const {server,handle}=await import('./server.mjs?'+mode+i)
 await new Promise(r=>setTimeout(r,100))
 const cfg=async()=>await (await fetch(base+'/settings',{headers:{'X-Local':'1'}})).json()
 const save=(token,url=base)=>fetch(url+'/settings/token',{method:'PUT',headers:{'X-Local':'1'},body:JSON.stringify({token})})
 const {key,ready}=await cfg()
 assert.equal(ready,!!i)
 const gateway=http.createServer((req,res)=>handle(req,res,true))
 await new Promise(r=>gateway.listen(0,'127.0.0.1',r))
 assert.equal((await save('fake','http://127.0.0.1:'+gateway.address().port)).status,404)
 const forward=async()=>assert.equal(await (await fetch(base+'/ai/generate-image',{method:'POST',headers:{Authorization:'Bearer '+key},body:'{}'})).text(),'ok')
 if(i)await forward()
 for(const value of ['fake-initial-token','fake-replaced-token']){
 expected=value
 const res=await save('Bearer '+value)
 assert.equal(res.status,200)
 assert.deepEqual(await res.json(),{ready:true})
 assert.equal((await save(' ')).status,400)
 assert.equal((await save(key)).status,400)
 assert.equal((await cfg()).key,key)
 assert(!JSON.stringify(await cfg()).includes(value))
 assert(!readFileSync('data/token.'+(mode==='vps'?'enc':'dpapi')).includes(value))
 await forward()
 }
 assert.equal((await (await fetch(base+'/calls')).json()).rows.length,i?5:2)
 await Promise.all([server,gateway].map(s=>new Promise(r=>s.close(r))))
 }
 console.log(mode,'PASS')
}

