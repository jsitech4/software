import {cp, mkdir, readdir, rm, stat, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=resolve(fileURLToPath(new URL('..',import.meta.url)));
const publicDir=join(root,'public');
const dist=join(root,'dist');
const engineDir=join(root,'node_modules','stockfish','bin');
const chessFile=join(root,'node_modules','chess.js','dist','esm','chess.js');
const names=await readdir(engineDir);
const lite=names.find(name=>/^stockfish.*lite-single\.js$/.test(name));
const full=names.find(name=>/^stockfish.*(?<!lite-)single\.js$/.test(name));
if(!lite)throw Error('Stockfish lite engine is missing. Run npm install.');
await rm(dist,{recursive:true,force:true});
await mkdir(join(dist,'vendor'),{recursive:true});
await mkdir(join(dist,'engine'),{recursive:true});
await cp(publicDir,dist,{recursive:true});
await cp(chessFile,join(dist,'vendor','chess.js'));
for(const name of names){const source=join(engineDir,name);if((await stat(source)).isFile())await cp(source,join(dist,'engine',name));}
await writeFile(join(dist,'config.json'),JSON.stringify({lite:`/engine/${lite}`,full:full?`/engine/${full}`:null}));
