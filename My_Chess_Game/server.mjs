import http from 'node:http';
import { createReadStream, existsSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = dirname(fileURLToPath(import.meta.url));
const publicDir = join(root, 'public');
const engineDir = join(root, 'node_modules', 'stockfish', 'bin');
const chessFile = join(root, 'node_modules', 'chess.js', 'dist', 'esm', 'chess.js');
const files = existsSync(engineDir) ? readdirSync(engineDir) : [];
const lite = files.find(f => /^stockfish.*lite-single\.js$/.test(f));
const full = files.find(f => /^stockfish.*(?<!lite-)single\.js$/.test(f));
if (!lite || !existsSync(chessFile)) { console.error('Dependencies missing. Run npm install first.'); process.exit(1); }
const mime = {'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.wasm':'application/wasm','.json':'application/json'};
const server = http.createServer((req,res) => {
  try {
    const path = decodeURIComponent(new URL(req.url,'http://localhost').pathname);
    if (path === '/config.json') {res.writeHead(200, {'Content-Type':mime['.json']}); return res.end(JSON.stringify({lite:'/engine/'+lite, full:full?'/engine/'+full:null}));}
    let file, base;
    if (path === '/vendor/chess.js') {file = chessFile; base = dirname(chessFile);}
    else if (path.startsWith('/engine/')) {base = engineDir; file = resolve(base, '.'+path.slice(7));}
    else {base=publicDir; file=resolve(base, '.'+(path==='/'?'/index.html':path));}
    if (!file.startsWith(base+sep) || !existsSync(file) || !statSync(file).isFile()) {res.writeHead(404); return res.end('Not found');}
    res.writeHead(200, {'Content-Type':mime[extname(file)]||'application/octet-stream','Content-Length':statSync(file).size,'Cache-Control':'no-store'});
    createReadStream(file).pipe(res);
  } catch {res.writeHead(400); res.end('Bad request');}
});
const port = Number(process.env.PORT||4173);
server.listen(port,'127.0.0.1',()=>console.log(`Grandmasters Arena: http://localhost:${port}`));
