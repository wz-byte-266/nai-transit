import http from 'node:http'
import https from 'node:https'
import { DatabaseSync } from 'node:sqlite'
import { readFileSync, mkdirSync } from 'node:fs'
import { pipeline } from 'node:stream'
process.chdir(process.env.NAI_HOME || import.meta.dirname)
const port = Number(process.env.PORT || 8787)
const host = '127.0.0.1'
const origin = 'http://' + host + ':' + port
mkdirSync('data',{recursive:true})
const db = new DatabaseSync('data/history.sqlite')
db.exec(`CREATE TABLE IF NOT EXISTS calls(
 id INTEGER PRIMARY KEY, created INTEGER, path TEXT, body TEXT,
 title TEXT DEFAULT '', category TEXT DEFAULT '', status INTEGER DEFAULT 0);
 UPDATE calls SET status=-1 WHERE status=0`)
const page = readFileSync(new URL('./index.html',import.meta.url))
import {createCipheriv,createDecipheriv,createHash,randomBytes,timingSafeEqual} from 'node:crypto'
import {spawn,execFileSync} from 'node:child_process'
import {renameSync,existsSync,writeFileSync} from 'node:fs'
function rotate(){
 const value='nai_'+randomBytes(32).toString('hex')
 writeFileSync('data/relay.key',value,{mode:0o600})
 return value
}
let key=existsSync('data/relay.key')?readFileSync('data/relay.key','utf8').trim():rotate()
if(!/^nai_[0-9a-f]{64}$/.test(key))throw Error('Invalid relay key')
let candidate='',tunnel='',child
const creds=process.env.CREDENTIALS_DIRECTORY
const upstreamToken=creds && existsSync(creds+'/novelai')?readFileSync(creds+'/novelai','utf8').trim():''
const tokenFile=creds?'data/token.enc':'data/token.dpapi'
const ps=(script,input)=>execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; "+script],{input,env:{...process.env,PSModulePath:process.env.SystemRoot+'/System32/WindowsPowerShell/v1.0/Modules'},windowsHide:true,encoding:'utf8',stdio:['pipe','pipe','ignore']}).trim()
function saveToken(value){
 let data
 if(creds){
   const iv=randomBytes(12)
   const cipher=createCipheriv('aes-256-gcm',readFileSync(creds+'/wrap'),iv)
   data=Buffer.concat([iv,cipher.update(value,'utf8'),cipher.final(),cipher.getAuthTag()])
 }else{
   data=ps('[Console]::In.ReadToEnd() | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString',value)
   if(!data)throw Error('DPAPI')
 }
 writeFileSync(tokenFile+'.tmp',data,{mode:0o600})
 renameSync(tokenFile+'.tmp',tokenFile)
}
function token(){
 if(!existsSync(tokenFile))return upstreamToken||process.env.NAI_TOKEN||''
 if(!creds)return ps("$s=Get-Content data/token.dpapi | ConvertTo-SecureString; [Net.NetworkCredential]::new('', $s).Password")
 const data=readFileSync(tokenFile)
 const cipher=createDecipheriv('aes-256-gcm',readFileSync(creds+'/wrap'),data.subarray(0,12))
 cipher.setAuthTag(data.subarray(-16))
 return Buffer.concat([cipher.update(data.subarray(12,-16)),cipher.final()]).toString()
}
import {pbkdf2} from 'node:crypto'
import {promisify} from 'node:util'
const derive=promisify(pbkdf2)
const adminPath=creds?creds+'/admin':'data/admin'
const admin=existsSync(adminPath)?JSON.parse(readFileSync(adminPath,'utf8')):null
if(process.argv.includes('--vps')&&!admin)throw Error('Run updated VPS installer to set the administrator password')
const sessions=new Map()
const attempts=[]
const lifetime=12*3600
function html(res,content){
 res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'private, no-store','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
 res.end(content)
}
async function authorize(req,res,path,external,send){
 if(!admin){
   if(external){send(404,'未启用公网控制台');return false}
   return true
 }
 const name=external?'__Host-nai_session':'nai_local'
 const cookie=(req.headers.cookie||'').split(/;\s*/).find(x=>x.startsWith(name+'='))?.slice(name.length+1)
 const now=Date.now()
 for(const [id,s] of sessions)if(s.until<=now)sessions.delete(id)
 const valid=sessions.get(cookie)?.scope===name
 const setCookie=(id,age)=>res.setHeader('Set-Cookie',name+'='+id+'; HttpOnly; SameSite=Strict; Path=/; Max-Age='+age+(external?'; Secure':''))
 if(external && req.headers['x-forwarded-proto']==='http'){send(403,'请使用 HTTPS 登录');return false}
 if(req.method!=='GET' && req.headers['x-local']!=='1'){send(403,'请求无效');return false}
 if(path==='/login' && req.method==='POST'){
   let size=0,buffers=[]
   for await(const part of req){
     if((size+=part.length)>4096){send(413,'输入过长');return false}
     buffers.push(part)
   }
   let password
   try{password=JSON.parse(Buffer.concat(buffers).toString()).password}catch{}
   if(typeof password!=='string'||!password){send(400,'请输入管理员密码');return false}
   while(attempts.length && attempts[0]<Date.now()-60000)attempts.shift()
   if(attempts.length>=8){send(429,'登录尝试过多，请一分钟后重试');return false}
   attempts.push(Date.now())
   const hash=await derive(password,Buffer.from(admin.salt,'hex'),600000,32,'sha256')
   if(!timingSafeEqual(hash,Buffer.from(admin.hash,'hex'))){send(401,'管理员密码错误');return false}
   if(valid)sessions.delete(cookie)
   if(sessions.size>=32)sessions.delete(sessions.keys().next().value)
   const id=randomBytes(32).toString('hex')
   sessions.set(id,{scope:name,until:Date.now()+lifetime*1000})
   setCookie(id,lifetime)
   send(200,true)
   return false
 }
 if(path==='/logout' && req.method==='POST'){
   if(valid)sessions.delete(cookie)
   setCookie('',0)
   send(200,true)
   return false
 }
 if(valid)return true
 if(req.method==='GET'&&path==='/')html(res,readFileSync(new URL('./login.html',import.meta.url)))
 else send(401,'请先登录')
 return false
}

async function handle(req,res,external=false){

 const send=(code,data)=>{
   res.writeHead(code,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'})
   res.end(JSON.stringify(data))
 }
 try {
   if(!external && !(creds && req.headers.host==='127.0.0.1:18787') && req.headers.host!==host+':'+port && req.headers.host!=='localhost:'+port) return send(403,'Host')
   if(!external && req.headers.origin && req.headers.origin!=='http://'+req.headers.host) return send(403,'Origin')
   const url=new URL(req.url,origin), path=url.pathname, query=url.searchParams
   if(!external && path==='/health' && req.method==='GET')return send(200,{tunnel,admin:!!admin})
   if(path.startsWith('/ai/')){
     if(req.method!=='POST'||!/^\/ai\/(generate-image|generate-image-stream|augment-image|upscale|encode-vibe|classify-image|generate|generate-stream)$/.test(path))return send(404,'未知接口')
     const a=Buffer.from(req.headers.authorization||''),b=Buffer.from('Bearer '+key)
     if(a.length!==b.length||!timingSafeEqual(a,b))return send(401,'中转密钥无效')
   }
   else if(!await authorize(req,res,path,external,send))return
   if(path==='/settings' && req.headers['x-local']==='1'){
     if(req.method==='POST')key=rotate()
     return send(200,{key,tunnel,admin:!!admin,ready:!!upstreamToken||!!process.env.NAI_TOKEN||existsSync(tokenFile)})
   }

   if(req.method==='GET' && path==='/'){

     return html(res,page)
   }
   const match=path.match(/^\/calls\/(\d+)$/)
   if(req.method==='GET' && match){
     const row=db.prepare('SELECT * FROM calls WHERE id=?').get(match[1])
     return row?send(200,row):send(404,'记录不存在')
   }
   if(req.method==='GET' && path==='/calls'){
     const q=query.get('q')||'', cat=query.get('cat')??'*'
     const rows=db.prepare(`SELECT id,created,title,category,status,path,
       substr(coalesce(json_extract(body,'$.input'),json_extract(body,'$.prompt'),body),1,110) preview
       FROM calls WHERE (?='*' OR category=?) AND
       instr(lower(title||' '||category||' '||body),lower(?))>0
       ORDER BY id DESC LIMIT 41 OFFSET ?`).all(cat,cat,q,Number(query.get('offset')||0))
     return send(200,{rows,groups:db.prepare('SELECT category,count(*) n FROM calls GROUP BY category ORDER BY category').all()})
   }
   const saving=path==='/settings/token' && req.method==='PUT' && req.headers['x-local']==='1'
   if(!saving && !(match && req.method==='PATCH') && !(req.method==='POST' && /^\/ai\/[a-zA-Z0-9_/-]+$/.test(path))) return send(404,'未知接口')
   let size=0, chunks=[]
   for await(const chunk of req){
     if((size+=chunk.length)>(saving?8192:128*1024*1024)) return send(413,'请求过大')
     chunks.push(chunk)
   }
   const raw=Buffer.concat(chunks), body=raw.toString()
   let obj
   try{obj=JSON.parse(body)}catch{return send(400,'需要 JSON 请求体')}
   if(!obj || typeof obj!=='object') return send(400,'需要 JSON 对象')
   if(saving){
     const value=typeof obj.token==='string'?obj.token.trim().replace(/^Bearer\s+/i,''):''
     if(!/^[!-~]{1,4096}$/.test(value)||/^Bearer$/i.test(value)||/^nai_[a-f0-9]{64}$/.test(value))return send(400,'请填写有效的 NovelAI 原始 Key，不能使用中转 Key')
     saveToken(value)
     return send(200,{ready:true})
   }
   if(match){
     if(typeof obj.title!=='string'||typeof obj.category!=='string'||obj.category.trim()==='*') return send(400,'分类不能为 *')
     db.prepare('UPDATE calls SET title=?,category=? WHERE id=?').run(obj.title.trim(),obj.category.trim(),match[1])
     return send(200,true)
   }
   const id=db.prepare('INSERT INTO calls(created,path,body) VALUES(?,?,?)').run(Date.now(),path,body).lastInsertRowid
   let done=false
   function finish(status){
     if(done)return
     done=true
     db.prepare('UPDATE calls SET status=? WHERE id=?').run(status,id)
   }
   const secret=token(),auth='Bearer '+secret
   if(!secret){finish(503);return send(503,'请在管理页配置 NovelAI 原始 Key')}
   const service=/^\/ai\/(generate-image|augment-image|upscale|encode-vibe|classify-image)/.test(path)?'image':/^\/ai\/generate(-stream)?$/.test(path)?'text':'api'
   const upstream=https.request({hostname:service+'.novelai.net',path:path+url.search,method:'POST',
     headers:{Authorization:auth,'Content-Type':'application/json','Content-Length':raw.length,Accept:req.headers.accept||'*/*'}},reply=>{
       if(reply.statusCode>=400){reply.resume();finish(reply.statusCode);return send(reply.statusCode,'NovelAI 请求失败')}
       const headers={'Content-Security-Policy':"sandbox; default-src 'none'",'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
       for(const h of ['content-type','content-length','content-disposition','content-encoding','retry-after'])
         if(reply.headers[h])headers[h]=reply.headers[h]
       res.writeHead(reply.statusCode,headers)
       pipeline(reply,res,err=>finish(err?-1:reply.statusCode))
   })
   upstream.setTimeout(300000,()=>upstream.destroy(new Error('timeout')))
   upstream.on('error',()=>{finish(-1);if(!res.headersSent&&!res.destroyed)send(502,'上游连接失败')})
   res.on('close',()=>{if(!res.writableFinished){finish(-1);upstream.destroy()}})
   upstream.end(raw)
 }catch(err){console.error(err.code||err.name);if(!res.headersSent)send(500,'本地处理失败')}
}
const server=http.createServer((req,res)=>handle(req,res))
server.listen(port,host,()=>console.log(origin))
if(process.argv.includes('--vps')){
 if(!creds)throw Error('Use the systemd installer')
 const gateway=http.createServer((req,res)=>handle(req,res,true))
 gateway.listen(8788,host,()=>{
   const named=existsSync(creds+'/cloudflare')
   const args=named?['run','--token-file',creds+'/cloudflare']:['--url','http://127.0.0.1:8788']
   child=spawn('/opt/nai-transit/cloudflared',['tunnel','--no-autoupdate',...args],{
     env:{HOME:'/tmp',PATH:'/usr/bin:/bin'},stdio:['ignore','ignore','pipe']})
   child.stderr.on('data',buf=>{
     const line=String(buf)
     const link=line.match(/https:\/\/[a-z0-9-]+\.trycloudflare\.com/)
     if(link)candidate=link[0]
     if(line.includes('Registered tunnel connection'))tunnel=named?process.env.PUBLIC_URL:candidate
     if(!named && /Retrying connection|connection terminated/i.test(line))tunnel=''
     process.stderr.write(buf)
   })
   child.on('exit',()=>process.exit(1))
 })
}
if(process.argv.includes('--tunnel') && existsSync('data/cloudflared.exe') && createHash('sha256').update(readFileSync('data/cloudflared.exe')).digest('hex')==='d0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba'){
 const gateway=http.createServer((req,res)=>handle(req,res,true))
 gateway.listen(0,host,()=>{
   child=spawn('data/cloudflared.exe',['tunnel','--no-autoupdate','--protocol','http2','--url','http://127.0.0.1:'+gateway.address().port],{windowsHide:true,stdio:['ignore','ignore','pipe'],env:{...process.env,NAI_TOKEN:''}})
   child.stderr.on('data',chunk=>{
     const link=String(chunk).match(/https:\/\/[a-z0-9-]+\.trycloudflare\.com/)
     if(link)candidate=link[0]
     if(String(chunk).includes('Registered tunnel connection'))tunnel=candidate
     if(/Retrying connection|connection terminated/i.test(String(chunk)))tunnel=''
     process.stderr.write(chunk)
   })
   child.on('exit',()=>{tunnel='';gateway.close()})
   process.on('exit',()=>child.kill())
 })
}
export {server,handle}









