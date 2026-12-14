const $=s=>document.querySelector(s), view=$('#view'), modal=$('dialog')
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`)
const paths=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M12 2 2 7v10l10 5 10-5V7z M2 7l10 5 10-5M12 12v10M7 5l10 5','M5 4h14v17H5z M9 2h6v4H9z M8 11l2 2 5-5M9 17h6','M9 18h6M10 22h4M9 15C1 7 9 2 12 2s11 5 3 13z','M4 4h16v16H4z M8 8h8v8H8z M9 1v3M15 1v3M9 20v3M15 20v3M1 9h3M1 15h3M20 9h3M20 15h3']
const icon=i=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${paths[i]}"/></svg>`
const sections=['工作台','产品与素材','任务与成果','经验库','技能清单']
const routes={script:'脚本分镜',planning:'完整策划',design:'设计评审',render:'KeyShot 渲染',jimeng:'即梦离线包',footage:'实拍粗剪'}
const statuses={completed:'已完成',prepared:'已建档',in_progress:'进行中',pending:'待评审',accepted:'已采纳',archived:'已归档'}
const tag=(name,c='')=>`<span class="tag ${c}">${esc(statuses[name]||name)}</span>`
const badge=s=>tag(s,['completed','accepted'].includes(s)?'':s==='archived'||s==='prepared'?'muted':'pending')
const btn=(t,a,k='',c='link')=>`<button type="button" class="${c}" data-a="${a}" data-k="${esc(k)}">${esc(t)}</button>`
const empty=(t,s)=>`<div class="empty"><b>${t}</b>${s}</div>`
const time=t=>new Date(t).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
const labels={brief:'资料核对',styles:'创意方向',actions:'动作核对',script:'脚本分镜',prompts:'提示词',review:'设计评审',render:'实际渲染',cut:'粗剪',package:'即梦包'}
const opt=(v,l)=>`<option value="${esc(v)}">${esc(l)}</option>`
const choices=o=>Object.entries(o).map(([k,v])=>opt(k,v)).join('')
let data,ps=[],rs=[],ns=[],page=0,timer,filter='',search=''
function notify(t){const e=$('#toast');e.textContent=t;e.hidden=false;clearTimeout(timer);timer=setTimeout(()=>e.hidden=true,3400)}
async function api(d){
 const res=await fetch('/api',d?{method:'POST',headers:{'Content-Type':'application/json','X-Studio':data.token},body:JSON.stringify(d)}:{})
 const v=await res.json(); if(!res.ok)throw Error(v.error||'请刷新页面后重试');return v
}
async function load(){
 data=await api();ps=data.products
 const flatten=k=>ps.flatMap(p=>p[k].map(r=>({...r,p}))).sort((a,b)=>b.created.localeCompare(a.created))
 rs=flatten('runs');ns=flatten('notes')
 $('#warnings').textContent=data.warnings.join('\n');draw()
}
const runTitle=r=>routes[r.workflow]||r.workflow
function runRow(r){
 return `<div class="between line"><div><strong>${esc(runTitle(r))}</strong>　${badge(r.status)}<p>${esc(r.p.product_id)} · ${time(r.created)} · ${r.outputs.length} 个成果</p></div>${btn('查看 →','run',rs.indexOf(r))}</div>`
}
function noteRow(n){
 return `<div class="line"><div class="between">${badge(n.status)}<small>${esc(n.p.product_id)} · ${time(n.created)}</small></div><p>${esc(n.kind)} · ${esc(n.observation)}</p><strong>${esc(n.lesson)}</strong>
 ${n.reason?`<p>评审意见　${esc(n.reason)}</p>`:''}
 <div class="actions">${n.run?btn('来源任务','run',rs.findIndex(r=>r.run_id===n.run&&r.p===n.p)):''}
 ${n.status!=='accepted'?btn('采纳','accepted',ns.indexOf(n)):''}${n.status!=='archived'?btn('归档','archived',ns.indexOf(n)):''}</div>
 <details><summary>评审历史</summary>${n.events.map(e=>`<p>${time(e.created)}　${badge(e.status)}　${esc(e.reason)}</p>`).join('')}</details></div>`
}
function home(){
 const pending=ns.filter(n=>n.status==='pending')
 return `<div class="hero"><small>STUDIO　 /　 01 — 06</small><h2>从产品资料到创意成片</h2>
 <p>选择产品，准备工作流，回看每一步的交付成果。</p>
 <div class="actions">${btn('浏览产品 →','page',1,'')}${btn('记录反馈','note','','')}</div></div>
 <div class="stats">${[['产品档案',ps.length,1],['任务总数',rs.length,2],['待评审反馈',pending.length,3],['已登记技能',data.skills.length,4]].map(([n,v,i])=>`<button class="metric" data-a="page" data-k="${i}"><div class="between">${n}${icon(i)}</div><strong>${v}</strong></button>`).join('')}</div>
 <div class="grid"><div class="panel"><div class="between"><h2>最近任务</h2>${btn('全部任务 →','page',2)}</div>${rs.slice(0,5).map(runRow).join('')||empty('暂无任务','从产品档案开始')}</div>
 <div class="panel"><div class="between"><h2>反馈评审</h2>${btn('经验库 →','page',3)}</div>${pending.slice(0,2).map(noteRow).join('')||empty('没有待评审的反馈','在任务中记录观察和下次做法。<br>'+btn('＋ 记录反馈','note'))}</div></div>`
}
function go(n){page=n;filter='';search='';modal.close();draw()}
function draw(){
 $('nav').innerHTML=sections.map((n,i)=>`<button class="${page===i?'active':''}" data-a="page" data-k="${i}">${icon(i)}${n}</button>`).join('')
 $('h1').textContent=sections[page]
 if(!page){view.innerHTML=home();return}
 const options=[{}, {},{in_progress:'进行中',completed:'已完成',prepared:'已建档'},{pending:'待评审',accepted:'已采纳',archived:'已归档'},{'仓库源码':'仓库源码','依赖登记':'依赖登记'}][page]
 view.innerHTML=`<div class="between tools"><div class="row"><input id="search" type="search" placeholder="搜索${sections[page]}" value="${esc(search)}">${page>1?`<select id="filter"><option value="">全部</option>${choices(options)}</select>`:''}</div>
 ${page===1?btn('＋ 新建产品','create','',''):page===3?btn('＋ 记录反馈','note','',''):''}</div><div id="results"></div>`
 $('#search').oninput=e=>{search=e.target.value;results()}
 if($('#filter')){$('#filter').value=filter;$('#filter').onchange=e=>{filter=e.target.value;results()}}
 results()
}
function results(){
 const list=[[],ps,rs,ns,data.skills][page].filter(r=>(!filter||filter===(page===4?r.source:r.status))&&[r.product_id,r.name,r.p?.name,r.p?.product_id,r.run_id,r.workflow,r.request,r.observation,r.lesson,r.run,r.kind,r.workflow&&runTitle(r),...(r.assets||[]).map(a=>a.description)].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
 let html=''
 if(page===1)html=list.map(p=>`<article class="panel">${tag(p.product_id)}<h2>${esc(p.name)}</h2><p>v${esc(p.version)}　${p.assets.length} 项素材 · ${p.runs.length} 个任务</p><div class="actions">${btn('查看档案','product',ps.indexOf(p))}${btn('新建任务','start',ps.indexOf(p))}${btn('登记素材','asset',ps.indexOf(p))}</div></article>`).join('')
 if(page===2)html=list.map(runRow).join('')
 if(page===3)html=list.map(noteRow).join('')
 if(page===4)html=list.map(s=>`<div class="line between"><div><strong>${esc(s.name)}</strong><p>${esc(s.source)} · 版本 ${esc(s.version)}</p></div>${tag(s.status,s.status==='入口一致'?'':'pending')}</div>`).join('')
 $('#results').innerHTML=(page===4?'<p>只读比对本机 .codex/skills 的 SKILL.md 与登记指纹。项目总调度单独保存在仓库内。</p>':'')+`<div class="${page===1?'cols':'panel'}">${html||empty('暂无匹配记录','可调整筛选或新增记录。')}</div>`
}
function show(title,body){
 $('#modal').innerHTML=`<div class="between"><h2>${esc(title)}</h2>${btn('关闭 ×','close')}</div><div class="error" role="alert"></div>${body}`
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
const field=(label,name,req=true,big=false)=>`<label>${label}${big?`<textarea name="${name}" ${req?'required':''} maxlength="2000"></textarea>`:`<input name="${name}" ${req?'required':''}>`}</label>`
const select=(label,name,opts)=>`<label>${label}<select name="${name}">${opts}</select></label>`
function form(title,op,content,label,extra={}){
 show(title,`<form>${content}<button class="primary">${label}</button></form>`)
 const f=$('form')
 f.onsubmit=async e=>{
  e.preventDefault();const b=f.querySelector('button.primary');b.disabled=true
  const fd=new FormData(f),d={op,...Object.fromEntries(fd),...extra}
  if(op==='start')d.notes=fd.getAll('notes')
  if(op==='edit')d.claims=Array.from(f.querySelectorAll('.claim'),row=>({
    text:row.querySelector('textarea').value.trim(),status:row.querySelector('select').value,
    evidence:row.querySelector('input').value.split(/[,，\s]+/).filter(Boolean)
  }))
  try{
   const v=await api(d);modal.close();await load()
   go({create:1,edit:1,asset:1,note:3,review:3,start:2}[op]);notify('已保存到本机')
   if(op==='start')openRun(rs.find(r=>r.run_id===v.id))
  }catch(err){fail(err)}finally{b.disabled=false}
 }
}
function openRun(r){
 if(!r)throw Error('找不到任务')
 const idx=rs.indexOf(r),step=r.steps?.[r.history?.length]
 show(runTitle(r),`<div class="row">${badge(r.status)}${tag(r.p.product_id,'muted')}<small>${esc(r.run_id)}</small></div>
 <p>${esc(r.request||'历史资料快照')}</p>
 ${r.steps?`<div class="note">${r.steps.map((k,i)=>tag((i<r.history.length?'✓ ':'')+(labels[k]||k),i<r.history.length?'':'muted')).join(' → ')}</div>`:''}
 <h3>成果与快照</h3>${[...r.outputs,...Object.keys(r.snapshot)].map((n,i)=>`<div class="line between">${esc(n)}${btn('查看','file',idx+':'+i)}</div>`).join('')}
 ${step?`<p>下一步 · ${esc(labels[step])}。请在 Toy Studio 项目会话中继续。</p>${btn('复制 Codex 续接指令','resume',idx,'')}`:''}
 <div class="line">${btn('＋ 为本次任务记录反馈','note',idx,'primary')}</div>`)
}
function createFlow(a,k){
 if(!ps.length)return createProduct()
 const start=a==='start',run=k!==''&&!start?rs[k]:null
 const current=run?.p||(start&&ps[k])||ps[0]
 form(start?'新建工作流任务':'记录反馈',a,select('产品','product',ps.map(p=>opt(p.product_id,p.product_id+' · '+p.name)).join(''))+
 (start?select('工作流','route',choices(routes))+field('本次需求','request',true,true)+'<div id="plan"></div>':'')+
 '<div id="rel"></div>'+
 (start?'<p>仅建立任务与资料快照。不会自动调用模型、渲染、剪辑或提交即梦。</p>':select('反馈分类','kind',['保留做法','问题改进','待验证'].map(k=>opt(k,k)).join(''))+field('观察到了什么？','observation',true,true)+field('下次建议怎么做？','lesson',true,true)+'<p>先保存为待评审。采纳后仍需在新任务中手动选择。</p>'),
 start?'建立任务':'保存反馈')
 const f=$('form'),product=f.elements.product
 product.value=current.product_id
 function related(){
  const p=ps.find(p=>p.product_id===product.value)
  if(start){
   const route=f.elements.route.value
   $('#plan').innerHTML=`<div class="note">${data.routes[route].filter(k=>k!=='actions'||p.required_actions.length||p.assets.some(a=>a.actions)).map(k=>esc(labels[k])).join(' → ')}</div>`+
   (route==='jimeng'?select('定稿脚本','source',opt('','请选择已登记的文档')+p.assets.filter(a=>a.kind==='document').map(a=>opt(a.id,a.description)).join('')):'')
   $('#rel').innerHTML='<h3>可选经验 · 仅此产品</h3>'+(p.notes.filter(n=>n.status==='accepted').map(n=>`<label><input type="checkbox" name="notes" value="${esc(n.id)}"> ${esc(n.lesson)}</label>`).join('')||'<p>暂无已采纳经验</p>')
  }else{
   $('#rel').innerHTML=select('关联任务','run',opt('','产品级反馈')+p.runs.map(r=>opt(r.run_id,runTitle(r)+' · '+r.run_id)).join(''))
   if(run?.p===p)f.elements.run.value=run.run_id
  }
 }
 product.onchange=related;if(start)f.elements.route.onchange=related;related()
}
function createProduct(){form('新建产品档案','create',field('编号 · 大写字母开头，如 P001','product')+field('产品名称','name')+'<p>建立空白档案。已有编号不会覆盖。详细事实和限制在产品目录的 product.json 中维护。</p>','建立档案')}
function addClaim(c={text:'',status:'unknown',evidence:[]}){
 const el=document.createElement('div');el.className='claim note'
 el.innerHTML='<label>产品信息<textarea required></textarea></label><label>核实状态<select>'+choices({unknown:'待核实',inferred:'推测',confirmed:'已确认'})+'</select></label><label>证据编号（空格或逗号分隔）<input></label><button type="button">移除此条</button>'
 el.querySelector('textarea').value=c.text
 el.querySelector('select').value=c.status
 el.querySelector('input').value=c.evidence.join(', ')
 el.querySelector('button').onclick=()=>el.remove()
 $('#claims').append(el)
}
function editProduct(p){
 const single={name:'产品名称',version:'新版本号（当前 '+p.version+'）',market:'目标市场',language:'语言',audience:'受众',duration_seconds:'目标秒数',product_url:'产品链接',cta:'行动引导语'}
 const multi={required_actions:'必拍动作',restrictions:'限制',questions:'待确认问题',creative_inputs:'创意输入',disclosures:'披露要求'}
 const fields=(o,big)=>Object.entries(o).map(([k,v])=>field(esc(v),k,['name','version'].includes(k),big)).join('')
 form('编辑产品资料','edit','<p>保存前备份旧档案，历史任务保持原样。进行中的任务若因资料变化无法续接，请另建任务。</p>'+fields(single,false)+'<h3>事实与证据</h3><p>已确认的事实至少引用一条实拍或文档。可用素材：'+esc(p.assets.map(a=>a.id).join('、')||'暂无')+'</p><div id="claims"></div>'+btn('＋ 添加产品信息','addClaim')+'<p>以下各项每行一条。</p>'+fields(multi,true),'保存新版本',{product:p.product_id,revision:p.revision})
 for(const k of Object.keys({...single,...multi}))$('form').elements[k].value=Array.isArray(p[k])?p[k].join('\n'):p[k]??''
 $('form').elements.version.value=''
 p.claims.forEach(addClaim)
}
function fail(err){if(modal.open){$('.error').textContent=err.message;modal.scrollTop=0}else notify(err.message)}
async function click(a,k){
 if(a==='stop'){
  if(!confirm('停止本机管理后台？再次使用时请双击 Dashboard.cmd。'))return
  await api({op:'stop'})
  document.body.textContent='本地服务已停止。重新使用时请双击 Dashboard.cmd。'
  return
 }
 if(a==='page')return go(+k)
 if(a==='close')return modal.close()
 if(a==='reload'){await load();return notify('已刷新')}
 if(a==='create')return createProduct()
 if(a==='start'||a==='note')return createFlow(a,k)
 if(a==='run')return openRun(rs[k])
 if(a==='resume'||a==='copy'){
  const r=rs[k];await navigator.clipboard.writeText(a==='copy'?$('#path').textContent:`请使用 $toy-studio-manager 续接产品 ${r.p.product_id} 的任务 ${r.run_id}，先核对资料与当前步骤，再按已登记需求执行。`);$('.error').textContent='已复制';return
 }
 if(a==='accepted'||a==='archived'){
  const n=ns[k]
  return form(a==='accepted'?'采纳经验':'归档反馈','review',`<p>${esc(n.p.name)}</p><div class="note">${esc(n.lesson)}</div>`+field('评审理由','reason',true,true),'确认保存',{product:n.p.product_id,id:n.id,status:a})
 }
 const p=ps[k]
 if(a==='edit')return editProduct(p)
 if(a==='addClaim')return addClaim()
 if(a==='product')return show(p.name,`<p>${esc(p.product_id)} · ${esc(p.market||'未填市场')} · ${esc(p.language||'未填语言')}</p>
 <code id="path">${esc(p.folder)}</code> ${btn('复制目录','copy')}　${btn('编辑资料','edit',k)}
 <h3>产品事实</h3>${p.claims.map(c=>`<p>${tag(({confirmed:'已确认',inferred:'推测',unknown:'待核实'})[c.status],c.status==='confirmed'?'':'pending')} ${esc(c.text)}　${esc(c.evidence.join(', '))}</p>`).join('')||'<p>暂无已登记事实</p>'}
 <p>限制 · ${esc(p.restrictions.join(' / ')||'未填写')}</p>
 <div class="between"><h3>素材清单</h3>${btn('＋ 登记素材','asset',k)}</div>
 ${p.assets.map((r,i)=>`<div class="line"><strong>${esc(r.id)} · ${esc(r.description)}</strong> ${btn('查看','assetFile',k+':'+i)}<p>${esc(r.path)} · ${esc(r.rights)}　${esc(r.actions)} ${esc(r.timecode)}</p></div>`).join('')}
 <div class="line">${btn('新建任务','start',k,'primary')}</div>`)
 if(a==='asset')return form('登记已有素材','asset','<p>先将素材放入该产品目录的 01 至 06 子目录。登记后更新素材索引和派生简报。</p>'+field('素材编号，如 A02','id')+field('产品内相对路径，如 01_原始素材/front.jpg','path')+select('类型','kind',choices({photo:'实拍图片',footage:'实拍视频',document:'文档',model:'模型',concept:'概念图',render:'渲染图'}))+field('素材说明','description')+field('使用限制','rights')+field('实拍动作（选填，用 | 分隔）','actions',false)+field('时间段（选填）','timecode',false),'登记素材',{product:p.product_id})
 if(a==='file'||a==='assetFile'){
  const [i,j]=k.split(':'),r=a==='file'?rs[i]:null,p=r?r.p:ps[i]
  const file=r?[...r.outputs,...Object.keys(r.snapshot)][j]:p.assets[j].id
  const result=await api({op:'preview',product:p.product_id,run:r?.run_id||'',file})
  show(file,`<code id="path">${esc(result.path)}</code> ${btn('复制路径','copy')}<pre>${esc(result.body)}</pre>${btn('← 返回',r?'run':'product',i)}`)
 }
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-a]');if(b)click(b.dataset.a,b.dataset.k||'').catch(fail)})
load().catch(e=>{view.textContent='无法读取资料，请检查本地服务。'+e.message})
