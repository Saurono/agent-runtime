// Minimal DOM, real local HTTP and JavaScript. No live project writes.
const assert=require("node:assert/strict"),vm=require("node:vm");
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.style={};this.dataset={};this.classList={toggle(){}}}
 append(e){e.parentNode=this;this.children.push(e)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
 showModal(){this.open=true}
 close(){this.open=false}
 all(){return [this,...this.children.flatMap(e=>e.all())]}
}
(async()=>{
 const url=new URL(process.argv[2]);
 assert.equal(url.hostname,"127.0.0.1");
 const html=await (await fetch(url)).text();
 const els={};
 for(const [,tag,id] of html.matchAll(/<(\w+)[^>]* id="([^"]+)"/g))els[id]=new Element(tag);
 els.range.value="24";
 const context=vm.createContext({document:{getElementById:id=>els[id],createElement:t=>new Element(t),createElementNS:(ns,t)=>new Element(t),querySelectorAll:()=>[]},location:url,fetch:(p,opt)=>fetch(new URL(p,url),{...opt,headers:{...opt.headers,Origin:url.origin}}),setInterval:()=>{}});
 await vm.runInContext(html.split("<script>")[1].split("</script>")[0].replace("refresh();if(!viewing)setInterval(refresh,15000)","refresh()"),context);
 assert.equal(els.live.textContent,'● 演示数据',els.notice.textContent);
 const link=els.human.all().find(x=>x.tag==='a');
 assert.ok(link && link.target==='_blank');
 const view=new URL(link.href);
 assert.ok(view.hash.startsWith('#review=')&&!link.href.includes(url.hash.slice(1)));
 let copied;
 context.navigator={clipboard:{writeText:async t=>{copied=t}}};
 await els.human.all().find(x=>x.textContent==='复制链接').onclick();
 assert.equal(copied,link.href);
 const headers={'X-Board-Key':view.hash.slice(8),Origin:url.origin,'Content-Type':'application/json'};
 const read=await fetch(new URL('/api/board',url),{headers});
 const single=await read.json();
 assert.deepEqual(Object.keys(single).sort(),['card','demo']);
 assert.equal(single.card.status,'review');
 assert.equal((await fetch(new URL('/api/decision',url),{method:'POST',headers,body:'{}'})).status,403);
 const body=new Element('body');
 const page=vm.createContext({document:{...context.document,body,getElementById:id=>new Element(id)},location:view,fetch:context.fetch});
 await vm.runInContext(html.split("<script>")[1].split("</script>")[0].replace("refresh();if(!viewing)setInterval(refresh,15000)","refresh()"),page);
 assert.ok(body.all().some(e=>e.textContent===single.card.goal));
 assert.equal(els.tree.children.length,2);
 assert.equal(els.running.children.length,2);
 assert.equal(els.scripts.children.length,2);
 assert.equal(els.rings.all().filter(x=>x.className==='ring').length,2);
 assert.ok(els.chart.all().some(x=>x.tag==='svg'));
 els.flatBtn.onclick();assert.equal(els.flat.children.length,12);
 els.state.value="approval";els.state.oninput();
 assert.equal(els.flat.children.length,1);
 els.flat.children[0].onclick();assert.equal(els.modal.open,true);
 await els.allow.onclick();assert.ok(els.error.textContent);
 els.note.value="演示审批记录";await els.allow.onclick();assert.equal(els.modal.open,false,els.error.textContent);
 assert.equal(els.an.textContent,0);
 els.state.value="";els.projects.value="Lab-Test";els.projects.oninput();
 assert.equal(els.flat.children.length,6);
 els.query.value="A2";els.query.oninput();assert.equal(els.flat.children.length,2);
 els.treeBtn.onclick();els.fold.onclick();assert.equal(els.tree.children[0].open,false);
 console.log('PASS tree, filters, progress, chart, Codex rings, parallel cards, scripts, approval dialog and API')
})().catch(err=>{console.error(err);process.exitCode=1})
