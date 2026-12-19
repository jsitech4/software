export function parseInfo(line) {
  if (!line.startsWith('info ') || /\b(?:upperbound|lowerbound)\b/.test(line)) return null;
  const depth = line.match(/\bdepth (\d+)/), score = line.match(/\bscore (cp|mate) (-?\d+)/), pv = line.match(/\bpv (.+)$/);
  if (!depth || !score || !pv) return null;
  return {depth:+depth[1], rank:+(line.match(/\bmultipv (\d+)/)?.[1]||1), kind:score[1], score:+score[2], pv:pv[1].trim().split(/\s+/)};
}
export class Engine {
  constructor(onStatus) {this.onStatus=onStatus; this.worker=null; this.job=null; this.ready=false;}
  close() {const job=this.job; this.job=null; clearTimeout(job?.timer); if(this.worker) this.worker.terminate(); this.worker=null; this.ready=false; if(job) job.reject(new Error('Cancelled'));}
  search(url, {fen, startFen, moves=[], time, skill=20, multi=1}, onInfo=()=>{}) {
    if(this.job) return Promise.reject(new Error('Search already running'));
    if(this.url!==url) this.close(); this.url=url;
    return new Promise((resolve,reject)=>{
      const job={resolve,reject,lines:new Map(),onInfo,phase:'uci'}; this.job=job;
      const fail=(message)=>{if(this.job!==job)return; this.onStatus('Engine error'); this.job=null; clearTimeout(job.timer); this.close(); reject(new Error(message));};
      job.timer=setTimeout(()=>fail('Engine timed out. Try the lite build or shorter search.'),time+90000);
      const send=(s)=>this.worker.postMessage(s);
      const configure=()=>{job.phase='ready'; send('setoption name Skill Level value '+skill); send('setoption name MultiPV value '+multi); send('setoption name UCI_LimitStrength value false'); send('isready');};
      const start=()=>{job.phase='search'; send('position fen '+(startFen||fen)+(moves.length?' moves '+moves.join(' '):'')); send('go movetime '+time); this.onStatus('Calculating');};
      try {
        if(!this.worker){this.worker=new Worker(url); this.ready=false;}
        this.worker.onerror=(e)=>{e.preventDefault();fail(e.message||'Worker failed to load');};
        this.worker.onmessage=(event)=>{if(this.job!==job)return; for(const raw of String(event.data).split(/\r?\n/)){const line=raw.trim();
          if(line==='uciok'&&job.phase==='uci'){this.ready=true;configure();}
          else if(line==='readyok'&&job.phase==='ready')start();
          else if(job.phase==='search'){
            const info=parseInfo(line); if(info){job.lines.set(info.rank,info); onInfo([...job.lines.values()].sort((a,b)=>a.rank-b.rank));}
            if(line.startsWith('bestmove ')){clearTimeout(job.timer);this.job=null;this.onStatus('Engine ready');resolve({best:line.split(/\s+/)[1],lines:[...job.lines.values()].sort((a,b)=>a.rank-b.rank)});return;}
          }
        }};
        if(this.ready)configure();else{this.onStatus('Loading engine');send('uci');}
      }catch(e){fail(e.message);}
    });
  }
}
export function chooseMove(result, legal, style, maxLoss=35) {
  if(style==='best'||!result.lines.length)return result.best;
  const first=result.lines[0]; if(first.kind!=='cp'||Math.abs(first.score)>700||first.pv[0]!==result.best)return result.best;
  const scoreStyle=(m)=>{const center='d4 e4 d5 e5'.includes(m.to), check=/[+#]/.test(m.san), capture=!!m.captured, castle=/^O-O/.test(m.san), minor='bn'.includes(m.piece), advance=m.color==='w'?+m.to[1]:9-+m.to[1];
    switch(style){case 'attack':return 24*check+17*capture+5*advance;case 'dynamic':return 16*check+13*capture+16*minor+13*center;case 'positional':return 22*center+16*minor+16*castle-5*check;case 'solid':return 22*castle+12*center+8*capture+6*(m.piece==='k'&&center);case 'defense':return 28*castle+12*minor+10*center-8*check-4*capture;default:return 0;}};
  let chosen=result.best, best=-Infinity;
  for(const l of result.lines){if(l.depth!==first.depth||l.kind!=='cp'||first.score-l.score>maxLoss)continue;const m=legal.find(x=>x.lan===l.pv[0]);if(!m)continue;const value=l.score+scoreStyle(m);if(value>best){best=value;chosen=l.pv[0];}}
  return chosen;
}
