import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const require = createRequire(import.meta.url);
const root = path.dirname(fileURLToPath(import.meta.url));
const dist = path.join(root, 'dist');
// Optional local runtime paths are for isolated, offline developer testing only.
const twRoot = process.env.EVENTORA_TAILWIND_DIR || path.dirname(require.resolve('tailwindcss/package.json'));
const reactPath = process.env.EVENTORA_REACT_FILE || path.join(path.dirname(require.resolve('react/package.json')), 'umd/react.production.min.js');
const domPath = process.env.EVENTORA_REACT_DOM_FILE || path.join(path.dirname(require.resolve('react-dom/package.json')), 'umd/react-dom.production.min.js');
const {compile} = require(path.join(twRoot,'dist/lib.js'));
const app = await fs.readFile(path.join(root,'src/app.mjs'),'utf8');
const candidates = [...new Set(app.match(/[\w:./%\[\]-]+/g) || [])];
const compiler = await compile('@import "tailwindcss";', {
  base:twRoot,
  loadStylesheet:async(id,base)=>{
    const filename=path.resolve(base,id==='tailwindcss'?'index.css':id);
    return {path:filename,base:path.dirname(filename),content:await fs.readFile(filename,'utf8')};
  }
});
await fs.rm(dist,{recursive:true,force:true});
await fs.mkdir(path.join(dist,'vendor'),{recursive:true});
await fs.writeFile(path.join(dist,'tailwind.css'),compiler.build(candidates));
await fs.copyFile(reactPath,path.join(dist,'vendor/react.js'));
await fs.copyFile(domPath,path.join(dist,'vendor/react-dom.js'));
for (const file of ['index.html','app.mjs','helpers.mjs','styles.css']) await fs.copyFile(path.join(root,'src',file),path.join(dist,file));
console.log('Frontend built in frontend/dist');
