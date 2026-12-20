"""Responsive local operations dashboard."""
PAGE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>任务总表 · 知械造境</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff2f7;color:#162842;font:14px/1.55 "Segoe UI","Microsoft YaHei",sans-serif;--muted:#60718a;--blue:#355cd3;--green:#087d70;--line:#e4e9f1}button,input,textarea,select{font:inherit;color:inherit}button,select,input,textarea{border:1px solid #d5deeb;background:white;border-radius:8px;padding:7px 12px;max-width:100%}button,select,summary{cursor:pointer}button:hover,summary:hover{background:#edf4ff}button:disabled{opacity:.6;cursor:default}button:focus-visible,summary:focus-visible{outline:2px solid #4880ff}h1,h2,p{margin:0}header,.row,.toolbar,nav,summary,.line{display:flex;align-items:center;gap:10px}.push{margin-left:auto}header{background:#14253f;color:white;padding:13px 2vw;min-height:62px}header b{font-size:17px;letter-spacing:1px}header small{color:#bbc9de}header button{background:#233b5b;color:white;border:1px solid #425672}header button:hover{background:#344f72}header svg{width:30px}main{max-width:2100px;margin:auto;padding:16px 1.6vw}small,.muted,time{color:var(--muted);font-size:12px}.live{color:#6be0c4;font-size:12px}.toolbar{margin-bottom:14px;flex-wrap:wrap}nav{gap:2px;max-width:100%;overflow:auto;background:#dfe6f1;border-radius:10px;padding:4px}nav button{white-space:nowrap;border:none;border-radius:7px;background:transparent;color:#4b617e}nav button.on{background:white;color:#244bb8;box-shadow:0 1px 5px #102e6014;font-weight:600}.toolbar input{flex:1;min-width:145px}.toolbar select{max-width:200px}
.layout{display:grid;grid-template-columns:minmax(200px,19fr) minmax(490px,52fr) minmax(286px,29fr);gap:14px;align-items:start}.stack{display:grid;gap:14px;min-width:0}.box{border:1px solid #dde4ee;border-radius:14px;box-shadow:0 2px 6px #24345205;background:#fff;min-width:0;overflow:hidden}.head{display:flex;gap:9px;align-items:center;padding:15px 16px 10px}.head:before{content:"";height:16px;width:4px;border-radius:3px;background:var(--blue)}.amber .head:before{background:#e8a12c}.jade .head:before{background:#13a691}h2{font-size:15px;font-weight:650}.count{font-size:12px;border-radius:5px;background:#edf2fc;color:#3757ad;padding:1px 7px}.pad{padding:4px 16px 16px}.scroll{max-height:32vh;overflow:auto;scrollbar-width:thin}#tree,#flat{max-height:calc(100vh - 251px);overflow:auto;padding:0 10px 12px}summary{list-style:none;padding:7px 3px;border-radius:6px;overflow-wrap:anywhere;gap:5px;font-weight:600}summary:before{content:'›';font-size:17px;color:#8594a8}details[open]>summary:before{transform:rotate(90deg)}details details{margin-left:7px;padding-left:7px;border-left:1px solid var(--line);font-size:13px}details details summary{font-weight:500}summary small{margin-left:auto;white-space:nowrap}.leaf{display:flex;gap:6px;width:100%;align-items:center;border:0;text-align:left;padding:7px 4px;font-size:12px}.clip{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}.active{background:#e9f0ff!important;color:#2851bd!important}.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#90a0b7;flex:none}.dot.running,.dot.ready{background:#4876ed}.dot.approval,.dot.review{background:#e9a23b}.dot.done{background:#14a18c}.dot.rejected{background:#df5555}
.metrics{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(180px,1fr);gap:11px}.metrics.single{grid-template-columns:1fr}.big{font-size:27px;font-weight:650;letter-spacing:-.7px;font-variant-numeric:tabular-nums}.chart{width:100%;height:100px;display:block}.axis{display:flex;justify-content:space-between;font-size:11px;color:var(--muted)}.rings{border-left:1px solid var(--line);padding-left:12px}.pair{display:flex;gap:6px;text-align:center;justify-content:space-evenly}.pair>div{flex:1}.ring{display:grid;place-items:center;position:relative;width:min(90%,94px);aspect-ratio:1;border-radius:50%;margin:12px auto 5px;background:#edf1f7}.ring:before{content:"";position:absolute;inset:10px;border-radius:50%;background:white}.ring b{position:relative;font-size:16px}.progress{border-top:1px solid var(--line);margin-top:12px;padding-top:10px;max-height:135px;overflow:auto}.prog{display:grid;grid-template-columns: minmax(85px,26%) 1fr 84px;gap:12px;align-items:center;font-size:12px;padding:4px 0}.bar{height:7px;background:#ebeff6;border-radius:9px;overflow:hidden}.bar div{height:100%;background:#12a591;border-radius:inherit}.prog:first-child .bar div{background:#4169e0}.prog b{text-align:right;font-size:12px}
#running{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(223px,100%),1fr));gap:10px}.card{width:100%;text-align:left;display:block;border:1px solid #dfe6f0;padding:12px;border-radius:10px;overflow-wrap:anywhere}.card p,.item p{font-weight:600;margin:6px 0;line-height:1.55}.pill{display:inline-block;white-space:nowrap;font-size:11px;color:#52637c;background:#eef2f8;padding:2px 7px;border-radius:5px}.pill.running,.pill.ready{color:#315cc4;background:#e8efff}.pill.approval,.pill.review{color:#995707;background:#fff0d4}.pill.done,.pill.approved{color:#087260;background:#d9f6ec}.pill.rejected{background:#ffe9e8;color:#ad2424}.item{margin:0 0 9px;border-bottom:1px solid var(--line);padding-bottom:10px;overflow-wrap:anywhere}.item:last-child{border:0;margin:0;padding:0}.plain{padding:0;text-align:left;width:100%;border:0;background:transparent}.tiny{font-size:12px;padding:4px 9px}.ok{background:#087d70;color:white;border-color:#087d70}.ok:hover{background:#09695e}.no{color:#b43b3b;border-color:#efd3d2}.primary{background:#365bcd;color:white}.primary:hover{background:#2849ac}.empty{padding:21px 5px;color:#73839b;font-size:13px;text-align:center}.info{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}.info p{margin:8px 0}.info small{display:block;margin-bottom:3px}.script{display:grid;grid-template-columns:1fr auto auto;gap:14px;align-items:center;border-bottom:1px solid var(--line);padding:9px 0;font-size:13px}.script:last-child{border:none}.script b{display:block;overflow-wrap:anywhere}#notice:not(:empty),#warn:not(:empty){border-radius:8px;padding:8px 12px;background:#fff0d4;color:#8f5100;margin-bottom:10px;overflow-wrap:anywhere}.tabs{display:flex;gap:8px;padding:2px 12px 10px}.tabs button{flex:1}dialog{border:none;border-radius:16px;color:inherit;width:min(540px,94vw);max-height:88vh;box-shadow:0 22px 100px #0f244249;padding:22px}dialog::backdrop{background:#0d1d37a6}textarea{width:100%;resize:vertical;margin:9px 0}#error{color:#b13630}footer{margin-top:15px;text-align:right}.hide,[hidden]{display:none!important}
@media(min-width:1550px){body{font-size:15px}.head{padding:18px 20px 12px}.pad{padding:5px 20px 19px}.chart{height:124px}}
@media(max-width:1060px){.layout{grid-template-columns:210px minmax(0,1fr)}.rightcol{grid-column:1/-1;grid-template-columns:1fr 1fr 1fr}.toolbar input{order:4}.toolbar nav{flex-basis:100%}header small{display:none}}
@media(max-width:720px){.layout,.rightcol{display:flex;flex-direction:column}.layout>*,.rightcol>*{width:100%}.metrics{grid-template-columns:1fr}.rings{border:0;padding:0}.ring{width:78px}#tree,#flat{max-height:220px}header{gap:6px}header b{font-size:14px}.toolbar select{flex:1;min-width:100px}.toolbar input{flex-basis:100%}.scroll{max-height:420px}.live{font-size:11px}main{padding:12px}.prog{gap:5px}}
.reviewPage{max-width:780px;margin:4vh auto;background:white;border:1px solid #dae2ee;border-radius:16px;padding:24px;overflow-wrap:anywhere}.reviewPage p small{display:block;color:#546684;margin-bottom:4px}.reviewPage p span{white-space:pre-wrap}.reviewPage p{line-height:1.6;border-bottom:1px solid #edf1f7;padding-bottom:10px}body:has(.reviewPage){display:block;overflow:auto;height:auto;padding:12px}
</style></head>
<body><header><svg viewBox="0 0 32 32" fill="none" stroke="#61ddc6" stroke-width="2.3"><path d="M16 2 30 10 16 18 2 10Z M2 16 16 24 30 16 M2 22 16 30 30 22"/></svg><b>知械造境</b><small>项目工作台　/　Agent Runtime 1.2.0</small><span class="live push" id="live">连接中</span><button class="tiny" id="refresh">↻ 刷新</button></header>
<main><div class="toolbar"><nav id="nav"></nav><input id="query" type="search" placeholder="搜索任务、卡号、批次、执行者…" aria-label="搜索"><select id="projects" aria-label="项目"></select><select id="state" aria-label="状态"></select><button id="reset">重置</button></div>
<div id="notice" role="status"></div><div id="warn"></div>
<div class="layout"><aside class="box"><div class="head"><h2>全局任务</h2><span class="count" id="num"></span><button class="push tiny" id="fold">收起</button></div><div class="tabs"><button class="tiny active" id="treeBtn">任务树</button><button class="tiny" id="flatBtn">列表</button></div><div id="tree"></div><div id="flat" hidden></div></aside>
<div class="stack">
<section class="box"><div class="head"><h2>用量与进度</h2><small class="push" id="stamp"></small></div><div class="pad"><div class="metrics" id="metrics"><div><div class="row"><small>已记录 Token</small><select class="push tiny" id="range"><option value="24">近 24 小时</option><option value="168">近 7 天</option></select></div><div id="chart"></div></div><div class="rings" id="rings"></div></div><div class="progress" id="progress"></div></div></section>
<section class="box jade"><div class="head"><h2>正在执行</h2><span class="count" id="rn"></span><small class="push">并行任务卡</small></div><div class="pad scroll" id="running"></div></section>
<section class="box"><div class="head"><h2>脚本运行情况</h2><small class="push">已关联进程</small></div><div class="pad scroll" id="scripts"></div></section>
</div>
<aside class="stack rightcol">
<section class="box amber"><div class="head"><h2>审批栏</h2><span id="an" class="count"></span></div><div class="pad scroll" id="approvals"></div></section>
<section class="box jade"><div class="head"><h2>人工确认与复核</h2><span id="hn" class="count"></span></div><div class="pad scroll" id="human"></div></section>
<section class="box"><div class="head"><h2>卡片详情</h2><button class="push tiny" id="expand">放大</button></div><div class="pad scroll info" id="detail"></div></section>
</aside></div>
<footer class="muted">总进度按全部有效卡计算 · 用量按所选项目汇总 · 每 15 秒刷新</footer></main>
<dialog id="modal"><div class="row"><h2 id="modalTitle">审批详情</h2><button class="push tiny" id="close">关闭 ×</button></div><div id="inspect" class="info"></div><div id="form"><p>审批只记录决定，不执行外部动作，不计入已验收。</p><textarea id="note" maxlength="300" rows="3" placeholder="填写审批意见或驳回原因（必填）" aria-label="审批意见"></textarea><div class="row"><button id="deny" class="no">确认驳回</button><button class="ok push" id="allow">确认通过</button></div></div><div id="error" role="alert"></div></dialog>
<script>
const $=id=>document.getElementById(id),labels={ready:'可执行',running:'执行中',review:'待复核',approval:'待审批',approved:'待人工执行',rejected:'已驳回',held:'受阻',done:'已完成',todo:'待处理'};
const viewing=location.hash.startsWith("#review="),key=location.hash.slice(viewing?8:1),headers={'X-Board-Key':key};
let data=null,current='',opened=null,busy=false,sending=false,tab='全部',tree=true,expanded=true,folds=new Map();
const id=c=>c.batch+':'+c.id,code=c=>'#'+c.batch+' · '+c.id;
function el(parent,tag,text='',cls=''){let e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e}
function clear(n){let e=$(n);e.replaceChildren();return e}
function empty(p,s){el(p,'div',s,'empty')}
function group(items,k){let m=new Map;for(let x of items){if(!m.has(x[k]))m.set(x[k],[]);m.get(x[k]).push(x)}return m}
function button(p,t,fn,cls='tiny'){let b=el(p,'button',t,cls);b.onclick=fn;return b}
function pill(p,c){el(p,'span',labels[c.status]||c.status,'pill '+c.status)}
function minute(t){return new Date(t*1000).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'})}
function line(p,c){let l=el(p,'div','','line');el(l,'small',code(c));pill(l,c);return l}
function explain(r){if(!r)return '无';const names={depends:'等待前置卡',approval:'人工审批',review_first:'先复核',capacity:'并行上限',conflict:'资源冲突',budget:'预算限制',reason:'原因',note:'记录'};return Object.entries(r).map(([k,v])=>(names[k]||k)+'：'+(Array.isArray(v)?v.join('、'):typeof v==='object'?JSON.stringify(v):v)).join('，')}
function info(p,c){
 line(p,c);el(p,'p',c.goal);let fields=[['项目 / 阶段 / 任务',[c.project,c.stage,c.task].join(' / ')],['执行者 · 模式 · 尝试次数',[c.owner||'未分配',c.mode,c.attempt].join(' · ')],['依赖卡',c.need.join('、')||'无'],['审批与阻塞',c.decision?labels[c.status]+' · '+minute(c.decision.at)+' · '+c.decision.note:explain(c.reason)],['复核要求',c.review.join('\n')||'无'],['项目规则',c.rules.join('\n')],['读取文件',c.read.join('\n')],['输出文件',c.write.join('\n')],['资源锁',c.locks.join('、')],['验收条件',c.checks.map(x=>JSON.stringify(x)).join('\n')],['运行号',c.run],['本次 Token',c.tokens??'暂无计量']];
 for(let [k,v] of fields)if(v||v===0){let a=el(p,'p');el(a,'small',k);el(a,'span',v)}
}
function openCard(c,choice=''){
 opened=c;$('note').value='';$('error').textContent='';$('form').hidden=c.status!=='approval';
 $('modalTitle').textContent=(c.status==='approval'?'审批详情':'卡片详情')+' · '+code(c);
 $('allow').hidden=choice==='reject';$('deny').hidden=choice==='approve';
 info(clear('inspect'),c);$('modal').showModal()
}
async function decide(choice){
 if(sending||!opened||opened.status!=='approval')return;
 let note=$('note').value.trim();if(!note){$('error').textContent='请填写审批意见';return}
 sending=true;$('allow').disabled=$('deny').disabled=true;
 try{let r=await fetch('/api/decision',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({batch:opened.batch,id:opened.id,revision:opened.revision,choice,note})});
 if(!r.ok){$('error').textContent=r.status===403?'会话已过期，请重新打开启动链接':(await r.json()).error;return}
 $('modal').close();$('notice').textContent=code(opened)+(choice==='approve'?' 已通过，等待人工执行':' 已驳回')+' · 已写入批次历史';await refresh()
 }catch{$('error').textContent='无法确认结果，请先刷新核对批次历史。'}finally{sending=false;$('allow').disabled=$('deny').disabled=false}
}
function select(c){current=id(c);showDetail(c);for(let n of document.querySelectorAll('[data-card]'))n.classList.toggle('active',n.dataset.card===current);if(c.status==='approval')openCard(c)}
function showDetail(c){let p=clear('detail');$('expand').hidden=!c;if(c)info(p,c);else empty(p,'从任务树选择一张卡')}
function nodes(p,rows,depth=0,trail=[]){
 if(depth===3){for(let c of rows){let b=button(p,'',()=>select(c),'leaf'+(current===id(c)?' active':''));b.dataset.card=id(c);b.title=code(c)+' · '+c.goal+' · '+labels[c.status];el(b,'span','','dot '+c.status);el(b,'span',(tree?c.id:code(c))+' '+c.goal,'clip')}return}
 let k=['project','stage','task'][depth];
 for(let [name,a] of group(rows,k)){let next=trail.concat(name),mark=JSON.stringify(next),d=el(p,'details'),s=el(d,'summary');d.open=folds.get(mark)??expanded;d.ontoggle=()=>{if(d.isConnected)folds.set(mark,d.open)};el(s,'span',name);el(s,'small',a.filter(c=>c.status==='done').length+'/'+a.length);nodes(d,a,depth+1,next)}
}
function metrics(proj){
 const range=Number($('range').value),n=range===24?24:7,step=range*3600/n,end=Date.now()/1000,start=end-range*3600;
 let bins=Array(n).fill(0),known=0,unknown=0;
 for(let b of data.usage)if(!proj||b.project===proj){unknown+=b.unknown;for(let [at,v] of b.points)if(at>=start&&at<=end){bins[Math.min(n-1,Math.floor((at-start)/step))]+=v;known++}}
 let chart=clear('chart');el(chart,'div',known?bins.reduce((a,b)=>a+b,0).toLocaleString():'—','big');
 if(known){
 const svg=(parent,tag,attrs)=>{let a=document.createElementNS('http://www.w3.org/2000/svg',tag);for(let [k,v] of Object.entries(attrs))a.setAttribute(k,v);parent.append(a);return a};
 let g=svg(chart,'svg',{viewBox:'0 0 360 100',preserveAspectRatio:'none',class:'chart','aria-label':'Token 用量曲线',role:'img'});
 for(let y of [8,36,64,92])svg(g,'path',{d:'M4 '+y+'H356',stroke:'#e6ecf5','stroke-dasharray':'4 4'});
 let max=Math.max(1,...bins),points=bins.map((v,i)=>[4+i*352/(n-1),92-v/max*82]),d='M'+points.map(a=>a.join(',')).join(' L');
 svg(g,'path',{d:d+' L356 92 H4 Z',fill:'#e5edff',opacity:.8});svg(g,'path',{d,fill:'none',stroke:'#3864db','stroke-width':2.5,'stroke-linejoin':'round'});
 points.forEach(([cx,cy],i)=>{let dot=svg(g,'circle',{cx,cy,r:3,fill:'#3864db'});svg(dot,'title',{}).textContent=minute(start+step*i)+' 起 · '+bins[i]+' tokens'});
 let a=el(chart,'div','','axis');for(let t of [minute(start),n===24?'每小时':'每 24 小时','现在'])el(a,'span',t)
 }else empty(chart,'所选时段没有计量记录');
 if(unknown)el(chart,'small','另有 '+unknown+' 次运行缺少计量，未计入曲线');
 let p=clear('rings');p.hidden=!data.codex;$('metrics').classList.toggle('single',!data.codex);
 if(data.codex){el(p,'small','Codex · 账户已用额度');let pair=el(p,'div','','pair');
 for(let [k,t,col] of [['300','5 小时','#4169e0'],['10080','每周额度','#0d9e8e']]){
 let v=data.quota?.windows[k],c=el(pair,'div'),r=el(c,'div','','ring');if(v){r.style.background='conic-gradient('+col+' '+v.percent+'%,#edf1f7 0)';r.title='重置 '+minute(v.reset)}
 el(r,'b',v?v.percent+'%':'—');el(c,'small',t)}
 el(p,'small',data.quota?'快照 '+minute(data.quota.at):'等待本机额度快照')}
 let progress=clear('progress');
 function bar(name,done,total){let a=el(progress,'div','','prog'),pct=total?Math.round(done/total*100):0;el(a,'span',name,'clip').title=name;el(el(a,'div','','bar'),'div').style.width=pct+'%';el(a,'b',done+'/'+total+' · '+(total?pct+'%':'—'))}
 bar('总执行进度',data.done,data.total);for(let [name,v] of Object.entries(data.projects))if(!proj||proj===name)bar(name,v.done,v.total)
}
let filters={'全部':null,'执行中':['running'],'待审批':['approval'],'人工确认':['review','approved','rejected'],'受阻':['held'],'已完成':['done']};
function draw(){
 if(!data)return;
 const q=$('query').value.toLowerCase().trim(),st=$('state').value,proj=$('projects').value;
 let base=data.cards.filter(c=>(!proj||proj===c.project)&&[c.project,c.stage,c.task,c.id,c.goal,c.owner,'#'+c.batch].join(' ').toLowerCase().includes(q));
 let nav=clear('nav');
 for(let [t,a] of Object.entries(filters)){
 let n=base.filter(c=>!a||a.includes(c.status)).length;
 button(nav,t+' '+n,()=>{tab=t;$('state').value='';draw()},tab===t?'on':'')}
 let rows=base.filter(c=>(!st||c.status===st)&&(!filters[tab]||filters[tab].includes(c.status)));
 let selected=rows.find(c=>id(c)===current)||rows.find(c=>c.status==='running')||rows[0];current=selected?id(selected):'';showDetail(selected);
 let warn=clear('warn');for(let x of data.issues)el(warn,'div',x.project+' · #'+x.batch+'　'+x.reason);
 if(!data.cards.length&&!data.issues.length)el(warn,'div','尚未登记批次。将已初始化的 plan.json 拖到 Register.cmd，或运行 agent-runtime board add 计划路径。');
 $('num').textContent=rows.length;$('treeBtn').classList.toggle('active',tree);$('flatBtn').classList.toggle('active',!tree);
 $('fold').hidden=!tree;clear('tree').hidden=!tree;clear('flat').hidden=tree;
 let panel=tree?$('tree'):$('flat');if(rows.length)nodes(panel,rows,tree?0:3);else empty(panel,'暂无匹配任务');
 metrics(proj);
 let running=clear('running'),approvals=clear('approvals'),human=clear('human'),scripts=clear('scripts');
 for(let c of rows){
 if(c.status==='running'){
 let a=button(running,'',()=>select(c),'card'+(id(c)===current?' active':''));a.dataset.card=id(c);
 line(a,c);el(a,'p',c.goal);el(a,'small',c.project+' / '+c.task);el(a,'div',(c.owner||'—')+' · 第 '+c.attempt+' 次执行','muted')}
 if(['approval','review','approved','rejected'].includes(c.status)){
 let is=c.status==='approval',box=el(is?approvals:human,'div','','item');
 let b=button(box,'',()=>{current=id(c);showDetail(c);openCard(c)},'plain');
 line(b,c);el(b,'p',c.goal);el(b,'small',c.project+' / '+c.stage);
 if(is){let a=el(box,'div','','row');button(a,'详情',()=>openCard(c));button(a,'驳回',()=>openCard(c,'reject'),'tiny no push');button(a,'通过',()=>openCard(c,'approve'),'tiny ok')}
 else {
 el(box,'div',c.decision?.note||c.review.join('、')||'请独立复核本次结果','muted');
 if(c.view){
 let row=el(box,'div','','row'),link=el(row,'a',c.status==='review'?'查看复核详情 ↗':'查看确认详情 ↗');
 link.href=location.href.split('#')[0]+'#review='+c.view;link.target='_blank';link.rel='noopener noreferrer';
 link.style.color='#2457c9';row.style.marginTop='8px';
 button(row,'复制链接',async()=>{try{await navigator.clipboard.writeText(link.href);$('notice').textContent='已复制单卡只读链接 · 本机本次服务有效'}
 catch{window.prompt('请复制单卡只读链接',link.href)}},'tiny push')
 }
 }
 }}
 for(let s of data.scripts){
 let c=rows.find(c=>c.batch===s.batch&&s.id===c.id);if(!c)continue;
 let a=el(scripts,'div','','script'),b=button(a,'',()=>select(c),'plain');
 el(b,'b',s.name);el(b,'small',c.project+' · '+code(c)+' · PID '+s.pid);
 let sec=Math.max(0,Math.floor(Date.now()/1000)-s.at);
 el(a,'small',s.state==='运行中'?'跟踪 '+Math.floor(sec/60)+'m '+sec%60+'s':'登记 '+minute(s.at));el(a,'span',s.state,'pill '+(s.state==='运行中'?'running':''))
 }
 for(let [p,n,t] of [[running,'rn','当前没有执行中的卡'],[approvals,'an','暂无待审批项'],[human,'hn','暂无待确认或复核项'],[scripts,null,'暂无关联脚本 · 使用 board track 登记进程']]){
 if(n)$(n).textContent=p.children.length;if(!p.children.length)empty(p,t)}
}
async function refresh(){
 if(busy)return;busy=true;
 try{let r=await fetch('/api/board',{headers,cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);
 data=await r.json();
 if(viewing){
 const c=data.card||data.cards?.find(x=>x.view===key);
 if(!c)throw Error('找不到任务卡');
 document.title=code(c)+' · 复核详情';
 let panel=document.createElement('section');panel.className='reviewPage';
 el(panel,'small',(data.demo?'演示数据 · ':'')+'人工确认与复核 · 单卡只读');
 el(panel,'h2',c.project+' / '+c.task);
 info(el(panel,'div','','info'),c);
 el(panel,'small','查看详情不会改变任务状态 · 刷新页面获取最新状态');
 document.body.replaceChildren(panel);return
 }
 let p=clearSelect();draw();$('live').textContent=data.demo?'● 演示数据':'● 本机在线';$('stamp').textContent='更新于 '+new Date().toLocaleTimeString('zh-CN')
 }catch(e){if(viewing){document.body.textContent='无法读取此卡片。请从当前看板重新复制详情链接。';return}$('live').textContent='连接异常';$('stamp').textContent='数据可能已过期';$('notice').textContent='请使用启动窗口中的完整链接重新打开。'+e.message}
 finally{busy=false}
}
function clearSelect(){let p=$('projects'),prev=p.value;p.replaceChildren();el(p,'option','全部项目').value='';for(let k of Object.keys(data.projects))el(p,'option',k).value=k;if(Object.hasOwn(data.projects,prev))p.value=prev}
el($('state'),'option','全部状态').value='';for(let [k,v] of Object.entries(labels))el($('state'),'option',v).value=k;
for(let n of ['query','projects','range'])$(n).oninput=draw;
$('state').oninput=()=>{tab='全部';draw()};
$('fold').onclick=()=>{expanded=!expanded;folds.clear();$('fold').textContent=expanded?'收起':'展开';draw()};
$('treeBtn').onclick=()=>{tree=true;draw()};$('flatBtn').onclick=()=>{tree=false;draw()};
$('reset').onclick=()=>{tab='全部';for(let n of ['projects','state','query'])$(n).value='';draw()};
$('expand').onclick=()=>{let c=data?.cards.find(c=>id(c)===current);if(c)openCard(c)};
$('close').onclick=()=>$('modal').close();$('allow').onclick=()=>decide('approve');$('deny').onclick=()=>decide('reject');
$('refresh').onclick=refresh;refresh();if(!viewing)setInterval(refresh,15000)
</script></body></html>"""
