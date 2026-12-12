import {randomBytes,pbkdf2Sync} from 'node:crypto'
import {readFileSync,writeFileSync,mkdirSync,renameSync} from 'node:fs'
process.chdir(import.meta.dirname)
const password=readFileSync(0,'utf8').replace(/\r?\n$/,'')
if(password.trim().length<10||password.length>256)throw Error('Invalid password length')
const salt=randomBytes(16)
const hash=pbkdf2Sync(password,salt,600000,32,'sha256')
mkdirSync('data',{recursive:true})
writeFileSync('data/admin.tmp',JSON.stringify({salt:salt.toString('hex'),hash:hash.toString('hex')}),{mode:0o600})
renameSync('data/admin.tmp','data/admin')
console.log('Admin password saved. Restart the relay to apply.')
