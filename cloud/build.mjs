import {build} from 'esbuild';
import {readFile,mkdir,writeFile,cp} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const target=resolve(process.argv[2]||'../dist/cloud');
const files={};
const types={html:'text/html',js:'text/javascript',css:'text/css',svg:'image/svg+xml'};
for(const f of ['highlights.js','highlights.css','index.html','news.html','master-prompt.html','site.css','site.js','archive.js','mark.svg','harbor.svg']){
  const text=await readFile('../dist/pages/PAT-Intelligence/'+f,'utf8');
  files['/'+f]={text:text+(f==='archive.js'?'\narchive.service = "";':''),type:types[f.split('.').pop()]};
}
for(const icon of ['apple-touch-icon.png','apple-touch-icon-167x167.png','apple-touch-icon-152x152.png']){
  const data=await readFile('../dist/pages/PAT-Intelligence/'+icon);
  files['/'+icon]={type:'image/png',base64:data.toString('base64')};
}
await mkdir(target+'/dist/server',{recursive:true});
await mkdir(target+'/.openai',{recursive:true});
await writeFile(target+'/.openai/hosting.json',JSON.stringify({project_id:'appgprj_6b28fda38bac8191b29354e7da4c2d9b',d1:'DB'},null,2)+'\n');
await cp('drizzle',target+'/drizzle',{recursive:true});
await build({stdin:{contents:`import {makeWorker} from './worker.mjs'; export default makeWorker(${JSON.stringify(files)})`,resolveDir:process.cwd()},
  outfile:target+'/dist/server/index.js',bundle:true,format:'esm',platform:'browser',target:'es2022'});
