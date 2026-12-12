import https from 'node:https'
import {PassThrough} from 'node:stream'
import assert from 'node:assert/strict'
import {mkdtempSync,copyFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {pathToFileURL} from 'node:url'
const dir=mkdtempSync(tmpdir()+'/nai-')
for(const f of ['server.mjs','index.html'])copyFileSync(f,dir+'/'+f)
process.env.PORT='18787'
process.env.NAI_TOKEN='fake'
const body='{"input":"夜空", "parameters":{"negative_prompt":"abc"}}'
https.request=(opts,cb)=>{
 assert.equal(opts.hostname,'image.novelai.net')
 assert.equal(opts.headers.Authorization,'Bearer fake')
 const stream=new PassThrough()
 stream.setTimeout=()=>{}
 stream.once('data',buf=>{
 assert.equal(buf.toString(),body)
 const response=new PassThrough()
 response.statusCode=200;response.headers={'content-type':'application/zip'}
 cb(response);response.end(Buffer.from([80,75,255]))
 })
 return stream
}
const {server,handle}=await import(pathToFileURL(dir+'/server.mjs'))
const call=(path,options)=>fetch('http://127.0.0.1:18787'+path,options)
const settings=await (await call('/settings',{headers:{'X-Local':'1'}})).json()
const r=await call('/ai/generate-image',{method:'POST',body,headers:{Authorization:'Bearer '+settings.key}})
assert.deepEqual([...new Uint8Array(await r.arrayBuffer())],[80,75,255])
await call('/calls/1',{method:'PATCH',body:JSON.stringify({title:'星',category:'天空'})})
const row=await (await call('/calls/1')).json()
assert.equal(row.body,body);assert.equal(row.status,200);assert.equal(row.title,'星')
assert.equal((await (await call('/calls?q=abc&cat=天空')).json()).rows.length,1)
assert.equal((await call('/ai/generate',{method:'POST',body})).status,401)
assert.equal((await (await call('/calls')).json()).rows.length,1)
const gateway=(await import('node:http')).createServer((req,res)=>handle(req,res,true))
await new Promise(resolve=>gateway.listen(0,'127.0.0.1',resolve))
const remote=(path,options)=>fetch('http://127.0.0.1:'+gateway.address().port+path,options)
for(const path of ['/','/settings','/calls','/calls/1'])assert.equal((await remote(path,{headers:{'X-Local':'1'}})).status,404)
const options={method:'POST',body,headers:{Authorization:'Bearer '+settings.key}}
delete process.env.NAI_TOKEN
assert.equal((await remote('/ai/generate-image',options)).status,503)
await call('/settings',{method:'POST',headers:{'X-Local':'1'}})
assert.equal((await remote('/ai/generate-image',options)).status,401)
gateway.close()

console.log('PASS')
server.close()



