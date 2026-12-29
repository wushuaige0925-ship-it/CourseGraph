'use strict';
const $=s=>document.querySelector(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
let D,G,R,tab='graph',step=0,busy=false;
const names=['BFS 与 DFS','无权图最短路','缓存推演','资料不足','二分查找','打印顺序'];
const types={generated:'模型回答',extract:'原文摘录',computed:'模拟结果',refused:'证据不足'};
const cite=id=>'<button class="cite" data-note="'+esc(id)+'">'+esc(id)+'</button>';
function row(id,score=''){
 const d=G.notes.find(n=>n.id===id);
 if(!d)return '';
 return '<button class="noteRow" data-note="'+id+'"><span class="tag">'+id+'</span><span><b>'+esc(d.section)+'</b> '+esc(score)+'<small>'+esc(d.text)+'</small></span><span class="more">↗</span></button>'
}
function note(id){
 const d=G.notes.find(n=>n.id===id);if(!d)return;
 const related=G.edges.filter(e=>e.src===id||e.dst===id);
 $('#paper').innerHTML='<div class="row"><span class="tag">'+id+'</span><button data-close class="lite">关闭 ×</button></div><h2>'+esc(d.section)+'</h2><p>'+esc(d.text)+'</p><h3>图谱中的关系</h3>'+related.map(e=>'<div class="sep">'+esc(G.labels[e.src])+' <span class="muted">'+esc(e.label)+'</span> → '+esc(G.labels[e.dst])+' '+cite(e.src)+'<br><small>原文锚点　'+esc(e.anchor)+'</small></div>').join('')+'<p class="muted">来源　'+(id.startsWith('S')&&+id.slice(1)<=12?'data/notes.csv':'data/extra.md')+'</p>';
 if(!$('#note').open)$('#note').showModal()
}
function page(name){
 document.querySelectorAll('main>section').forEach(x=>x.hidden=x.id!==name);
 document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('sel',x.dataset.go===name))
}
function height(){ const q=$('#question');if(q.offsetWidth){q.style.height='auto';q.style.height=q.scrollHeight+'px'} }
function setRecord(r,isReplay){
 R=r;step=r.steps.length-1;tab='graph';
 $('#question').value=r.question;height();
 document.querySelectorAll('#examples button').forEach((x,i)=>x.classList.toggle('on',r.question===D.demos[i]));
 const message=$('#message');
 message.className='';message.textContent=(isReplay?'实测回放　':'本次运行　')+r.model+'　/　'+r.elapsed.toFixed(2)+' 秒'+(isReplay?(D.live?'　·　点击「提问」可在本机重跑':'　·　双击项目中的 start.cmd 可自由提问'):'') ;
 const body=esc(r.answer).replace(/\[([A-Z]\d{2,5})\]/g,(_,id)=>cite(id)).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/\b(BFS|DFS|FIFO|LRU)\b/g,'<strong>$1</strong>');
 $('#answer').innerHTML='<div class="between"><h2>'+types[r.status]+'</h2><span class="meta">共 '+r.steps.length+' 步</span></div><div class="result">'+body+'</div>'+
 r.warnings.map(t=>'<div class="warn">'+esc(t)+'</div>').join('')+
 '<div class="section"><h3>'+(r.status==='refused'?'查过但不充分的材料':'检索到的原文')+'</h3><span class="count">'+r.ids.length+' 条</span></div>'+
 (r.ids.map(id=>row(id)).join('')||'<p class="muted">没有匹配到资料。可在知识库查看已收录的章节。</p>');
 draw()
}
function graph(){
 const steps=R.steps,stage=steps[step],ids=[...new Set(steps.slice(0,step+1).flatMap(s=>s.ids))].filter(k=>R.ids.includes(k));
 const roots=ids.filter(k=>!R.edges.some(e=>e.dst===k&&ids.includes(e.src)));
 const lanes=roots.length?roots:ids.slice(0,2);
 const first=step===0;
 const W=592,H=Math.max(218,lanes.length*112+48);
 const colors=[['#105e50','#105e50','#fff'],['#e2f4e9','#95c9ae','#195342'],['#fff3df','#f1c58b','#855322']];
 const node=(x,y,key,style,src)=>{
   const [fill,stroke,color]=colors[style],name=G.labels[key]||key,txt=key.startsWith('@')?'原文事实':key;
   return '<g class="node" tabindex="0" role="button" data-note="'+esc(src||key)+'" aria-label="查看'+esc(name)+'出处"><rect x="'+(x-69)+'" y="'+(y-32)+'" width="138" height="64" rx="11" fill="'+fill+'" stroke="'+stroke+'"/><text x="'+x+'" y="'+(y-6)+'" font-size="11" fill="'+color+'" opacity=".85">'+txt+'</text><text x="'+x+'" y="'+(y+16)+'" font-weight="600" font-size="'+(name.length>8?11:15)+'" fill="'+color+'">'+esc(name)+'</text></g>'
 };
 const link=(x,y,l)=>'<path d="M'+(x+69)+' '+y+'h69" stroke="#75a08e" stroke-width="1.5" marker-end="url(#arr)" fill="none"/><text x="'+(x+105)+'" y="'+(y-10)+'" font-size="12" fill="#486b5f">'+esc(l)+'</text>';
 function lane(k,i){
   const y=H*(i+.5)/lanes.length;
   const outgoing=R.edges.filter(e=>e.src===k);
   const bridge=outgoing.find(e=>ids.includes(e.dst));
   const via=bridge||outgoing.find(e=>e.dst.startsWith('@')&&R.question.includes(e.anchor))||outgoing.find(e=>e.dst.startsWith('@'))||outgoing[0];
   if(!via||first||R.status==='refused')return node(W/2,y,k,0);
   const ext=bridge&&R.edges.filter(e=>e.src===via.dst);
   const fact=ext&&(ext.find(e=>e.label==='出入规则')||ext[0]);
   if(fact)return node(85,y,k,0)+link(85,y,via.label)+node(296,y,via.dst,1)+link(296,y,fact.label)+node(507,y,fact.dst,2,fact.src);
   return node(190,y,k,0)+link(190,y,via.label)+node(401,y,via.dst,via.dst.startsWith('@')?2:1,k)
 }
 const detail=R.status==='refused'?'缺少支持结论的证据':first?'起始实体':'点击节点，核对笔记原文';
 const svg='<svg viewBox="0 0 '+W+' '+H+'" text-anchor="middle" role="img" aria-label="本题检索路径"><defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6.5" refY="4" orient="auto"><path d="M0 0L7 4L0 8Z" fill="#75a08e"/></marker></defs>'+ (lanes.map(lane).join('')||'<text x="296" y="110" fill="#71837d">没有可展示的证据路径</text>') +'</svg>';
 return '<div class="map"><div class="caption" style="padding:13px 16px 0">'+detail+'</div>'+svg+'<div class="legend"><span>起始笔记</span><span>关联笔记</span><span>原文事实</span></div></div><div class="sub"><div class="between"><b>第 '+(step+1)+' / '+steps.length+' 步　'+esc(stage.name)+'</b><div class="btns"><button class="lite" data-step="'+(step?step-1:0)+'" '+(!step?'disabled':'')+'>上一步</button><button class="lite on" data-step="'+((step+1)%steps.length)+'">'+(step===steps.length-1?'从头演示 ↺':'下一步 →')+'</button></div></div><div class="stepper">'+steps.map((s,i)=>'<button data-step="'+i+'" aria-label="'+esc(s.name)+'" class="'+(i<=step?'done':'')+'"></button>').join('')+'</div><div class="detail">'+esc(stage.info)+'</div></div>'
}
function draw(){
 document.querySelectorAll('[data-tab]').forEach(el=>el.classList.toggle('sel',el.dataset.tab===tab));
 const box=$('#diagram');
 if(tab==='graph')box.innerHTML=graph();
 if(tab==='trace')box.innerHTML='<div class="steps">'+R.steps.map((s,i)=>'<article class="st"><button class="num" data-step="'+i+'">'+(i+1)+'</button><div><b>'+esc(s.name)+'</b>　<code>'+esc(s.tool)+'</code><div class="detail">'+esc(s.info)+'</div>'+s.ids.map(cite).join('')+'</div></article>').join('')+(R.decisions.length?'<div class="section"><h3>模型的工具选择</h3></div>'+R.decisions.map(t=>'<div class="detail">模型选择「'+esc(t.choice)+'」'+(t.guard?'，覆盖检查补充了遗漏的关联定义。':'，已按选择执行。')+'</div>').join(''):'')+'</div>';
 if(tab==='base'){
  const missed=R.ids.filter(k=>!R.baseline.some(v=>v[0]===k));
  box.innerHTML='<div class="base"><h3>旧版 TF-IDF 取前 3 条</h3><p class="muted">按余弦相似度排序。分数表示词面相似程度。</p>'+ (R.baseline.map(([k,v])=>row(k,'　'+v.toFixed(3))).join('')||'没有词面匹配')+'<div class="section"><h3>本次图检索</h3></div><p>'+R.ids.map(cite).join('')+'</p><div class="result">'+(R.status==='refused'?'虽可能检索到相关术语，但本次没有足够资料支持回答。':missed.length?'图检索额外找到了 '+missed.map(k=>esc(G.labels[k])).join('、')+'。':'旧版前 3 条已包含本次读取的资料。')+'</div><p class="tip">本页展示两个检索结果的差异。查看同一证据上限下的表现，请前往评测对照。</p><button class="lite" data-page="metrics">查看评测 →</button></div>'
 }
}
function morePages(){
 $('#kb').innerHTML='<div class="head"><h1>知识库</h1><span class="muted">'+G.notes.length+' 条原始笔记　/　'+G.edges.length+' 条有来源的关系</span></div><p>选择任意笔记，查看原文、入边、出边和关系在原文中的依据。</p><div class="notes">'+G.notes.map(n=>'<button class="card" data-note="'+n.id+'"><span class="muted">'+n.id+'　'+esc(n.section.split('　')[0])+'</span><h2>'+esc(n.title)+'</h2><p>'+esc(n.text)+'</p><span class="caption">'+G.edges.filter(e=>e.src===n.id||e.dst===n.id).length+' 条关系　↗</span></button>').join('')+'</div><div class="guide card"><h3>添加自己的笔记</h3><p>打开 <code>data/extra.md</code>，按示例新增章节，用 <code>[[队列]]</code> 关联已知概念。保存后刷新本地工作台即可。录制回放为固定快照。</p></div>';
 const m=D.metrics.summary;
 function score(title,a,b){return '<div class="card"><h3>'+title+'</h3><p class="values" style="font-size:24px;color:#105e50">'+a+'</p><p>'+b+'</p></div>'}
 $('#metrics').innerHTML='<div class="head"><h1>评测对照</h1><span class="muted">检索层　/　不开启语言模型</span></div><div class="scores">'+
 score('原始单来源题',m.single.graph+' / '+m.single.n,'图检索前 4 条命中目标笔记。原版 Top-3 命中 '+m.single.baseline+' 题。')+
 score('跨章节题',m.multi.budget4+' → '+m.multi.graph+' / '+m.multi.n,'相同的 4 条笔记上限，分别统计 TF-IDF 与图检索找齐所有指定来源的题数。')+
 score('资料不足题',m.unknown.refused+' / '+m.unknown.n,'检索与规则层停止回答的题数。旧版只返回候选，不提供拒答功能。')+'</div><p class="tip">自编小样本，用于回归检查。检索命中只衡量是否找到指定文档，不衡量生成内容的正确性。原始 12 题另加 6 道多跳题，人工整理了别名与关系。</p><div class="card scoretable"><table><thead><tr><th>编号</th><th>问题</th><th>所需来源</th><th>TF-IDF 前 4</th><th>图检索前 4</th></tr></thead><tbody>'+
 D.metrics.cases.map(v=>'<tr><td>'+v.case+'</td><td style="white-space:normal;min-width:220px">'+esc(v.q)+'</td><td>'+v.gold.join(' ')+'</td><td class="'+(v.gold.length&&!v.hit4?'no':'ok')+'">'+v.old4.join(' ')+'</td><td class="'+(v.gold.length&&!v.graph_hit?'no':'ok')+'">'+(v.refused?'拒答':v.ids.slice(0,4).join(' '))+'</td></tr>').join('')+'</tbody></table></div>';
 const guide=[
 ['01　建立知识图谱','从 12 条笔记建立实体，人工补充别名和带证据的关系。例如 S07 指向队列，队列的笔记 S04 指向先进先出。','graph.py'],
 ['02　选择检索任务','按最长别名匹配实体。比较题可让本机模型提出子问题，程序核对主题，再创建检索分支。','agent.py · run'],
 ['03　沿关系补查','查看当前证据与可用关系。模型可以选择继续或停止。若所问的结构定义还没读取，覆盖检查会强制补查。','Graph.follow'],
 ['04　执行确定性工具','如需模拟淘汰，按给定序列运行缓存程序。课程通知、未覆盖概念等问题会在证据不足时停止。','agent.py · simulate'],
 ['05　生成与核对','Qwen 根据已读原文组织答案，程序核对编号，再按概念与事实锚点对齐引用。没有模型或编号不合规时改为原文摘录。语义仍需人工核对。','local_model.py'],
 ['06　和原版比较','原版按字词相似度取前 3 条。新方案用别名、关系和工具补齐证据。评测页用相同 4 条上限做跨章节对照。','evaluate.py']];
 $('#guide').innerHTML='<div class="head"><h1>自己走一遍</h1></div><div class="card guide"><h2>从一个问题开始</h2><p>先看第 1 个示例，点击「从头演示」，每走一步就对照右侧的证据图谱。再切换到「原版对照」，检查只按词面排序时漏掉了哪些章节。</p><button class="lite on" data-replay="0">开始演示 →</button></div><div class="walk">'+guide.map(a=>'<div class="card"><h3>'+a[0]+'</h3><p>'+a[1]+'</p><code>'+a[2]+'</code></div>').join('')+'</div><div class="card guide"><h3>再做一次实验</h3><p>在实时工作台把缓存访问顺序改成 A、B、B、C。比较 LRU 和 FIFO 淘汰的元素，验证为什么刚才两者不同、现在却相同。</p><p>这是使用局部图遍历的教学实现。内置关系经人工整理，没有使用微软 GraphRAG 的全局社区摘要。默认不会将笔记发到云端。</p></div>';
}
async function request(url,args){
 const res=await fetch(url,args);
 const data=await res.json();if(!res.ok)throw Error(data.error||'请求失败');return data
}
function replay(i){
 if(busy)return;
 page('qa');if(D.examples[i])setRecord(D.examples[i],true);else $('#question').value=D.demos[i];
}
async function ask(e){
 e.preventDefault();
 if(!D.live){step=0;tab='graph';draw();$('#diagram').scrollIntoView({behavior:'smooth',block:'center'});return}
 const q=$('#question').value.trim();if(!q||busy)return;
 busy=true;
 const bb=$('#send'),msg=$('#message');bb.disabled=true;$('#question').disabled=true;
 msg.className='busy';msg.textContent='正在检索和核对来源，首次加载本地模型需要一些时间…';
 const old=bb.innerHTML;bb.textContent='处理中';
 const pane=$('.grid');pane.style.opacity=.42;
 try{
  const r=await request('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,use_llm:$('#useModel').checked})});
  setRecord(r,false)
 }catch(error){msg.className='warn';msg.textContent='请求失败。'+(error.message==='Failed to fetch'?'请先运行 start.cmd。':error.message)+'　下方保留上一次结果。'}
 finally{pane.style.opacity=1;bb.disabled=false;$('#question').disabled=false;bb.innerHTML=old;busy=false}
}
async function boot(){
 D=window.COURSE_DEMO||await request('/api/info');G=D.graph;
 $('#status').textContent=D.live?(D.local?'Qwen3 本地可用':'本地摘录模式'):'本地实测回放';
 $('#foot').textContent=D.live?'仅在本机处理':'离线演示　/　6 个实测样例';
 $('#stats').textContent=G.notes.length+' 条笔记　 /　 '+G.edges.length+' 条关系';
 $('#useModel').checked=D.local;$('#toggle').hidden=!D.live||!D.local;
 $('#examples').innerHTML=D.demos.map((q,i)=>'<button class="pill" title="'+esc(q)+'" data-replay="'+i+'">'+esc(names[i]||q)+'</button>').join('');
 if(!D.live){$('#question').readOnly=true;$('#send').textContent='逐步演示';}
 $('#askForm').addEventListener('submit',ask);
 $('#question').addEventListener('input',height);window.addEventListener('resize',height);
 $('#question').addEventListener('keydown',e=>{if(!e.isComposing&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#askForm').requestSubmit()}});
 morePages();
 if(D.examples.length)replay(0);
 else{$('#question').value=D.demos[0];$('#answer').textContent='点提问开始检索。'}
 document.addEventListener('click',e=>{
  const el=e.target.closest('button,[data-note]');if(!el)return;
  const a=el.dataset;
  if(a.note)note(a.note);
  if('close' in a)$('#note').close();
  if(a.go||a.page)page(a.go||a.page);
  if(a.tab&&R){tab=a.tab;draw()}
  if('step' in a){tab='graph';step=Number(a.step);draw()}
  if('replay' in a){replay(Number(a.replay));if(el.closest('#guide')){step=0;draw()}}
 });
 document.addEventListener('keydown',e=>{const n=e.target.closest('g[data-note]');if(n&&e.key==='Enter')note(n.dataset.note)});
 $('#note').addEventListener('click',e=>{if(e.target===$('#note'))$('#note').close()})
}
boot().catch(e=>{$('#toperror').hidden=false;$('#toperror').textContent='无法载入工作台。请运行 start.cmd，或打开单独的实测回放文件。 '+e.message});
