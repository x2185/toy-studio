// Run from the job folder: node sculta-review.mjs job.json NEW_OUTPUT
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'

const read = file => JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''))
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const check = (ok,msg) => { if (!ok) throw Error(msg) }
const version = '0.4.6'
const root = path.join(process.env.LOCALAPPDATA || path.join(process.env.HOME,'.local','share'),
                       'ToyStudio','sculta',version,'node_modules','sculta-3d')
const write = (dir,name,data) => fs.writeFileSync(path.join(dir,name),data,{flag:'wx'})

async function main(){
  const [file,out] = process.argv.slice(2)
  check(file && out && process.argv.length===4,'node sculta-review.mjs JOB.json NEW_OUTPUT')
  check(!fs.existsSync(out),'请使用新的输出目录，已有文件不会覆盖。')
  check(read(path.join(root,'package.json')).version===version,'请检查 Sculta 版本')
  const {loadSculta} = await import(pathToFileURL(path.join(root,'lib','index.mjs')).href)
  const engine = await loadSculta()
  const job = read(file)
  check(job.unit==='mm' && Array.isArray(job.variants) && job.variants.length,'需要 unit=mm 和 variants')
  const formats = job.formats ?? ['step','glb','stl','svg']
  check(Array.isArray(formats) && new Set(formats).size===formats.length &&
    formats.every(f=>['step','glb','stl','obj','3mf','svg'].includes(f)),'输出格式无效')
  const ids = new Set()
  let asset, key
  const report = {engine:'sculta-3d@'+version,unit:'mm',variants:[]}
  if(job.input){
    const source=path.resolve(path.dirname(file),job.input)
    const ext=path.extname(source).toLowerCase()
    check(['.glb','.stl','.obj'].includes(ext),'仅支持 GLB/STL/OBJ，3DM 和 STEP 请先在 CAD 中导出网格副本')
    key='base'+ext
    asset=fs.readFileSync(source)
    report.input={name:path.basename(source),sha256:hash(asset),alias:key}
  }
  function evaluate(code,fn){
    const session=engine.createSession()
    try {
      if(asset) session.insertAsset(key,asset)
      const r=session.eval(code,{unit:'mm',strict:true})
      check(r.ok && Object.keys(r.parts).length,r.text || '模型为空')
      check(Object.values(r.parts).every(p=>p.watertight && !p.non_manifold_edges &&
        !p.nan_verts && p.volume>0),'非封闭实体或体积无效')
      return fn(session,r)
    } finally {session.free()}
  }
  const base=asset?'original = load("'+key+'")':null
  if(asset){
    const size=evaluate(base,(_,r)=>r.parts.original.size)
    report.input.size=size
    console.log('输入外包尺寸 mm',size)
    check(job.inputSize?.length===3 && Array.isArray(job.inputSize) &&
          job.inputSize.every((x,i)=>Number.isFinite(x) && x>0 && Math.abs(x-size[i])<=0.05),
          '请确认源文件单位、坐标轴及 inputSize 三轴尺寸，误差超过 0.05 mm 时不继续。')
  }
  const variants=asset?[{id:'original',code:base},...job.variants]:job.variants
  for(const {id,code} of variants){
    check(typeof id==='string' && /^[a-z][a-z0-9_-]{0,47}$/i.test(id) && !ids.has(id.toLowerCase()),'方案编号无效或重复')
    ids.add(id.toLowerCase())
    check(typeof code==='string' && !/\bunits\s*\(/i.test(code),'单位由运行器统一指定为 mm')
    if(asset) check(code.includes('load("'+key+'")'),'改款必须引用原始网格副本')
  }
  const parent=path.dirname(path.resolve(out))
  fs.mkdirSync(parent,{recursive:true})
  const stage=fs.mkdtempSync(path.join(parent,'.sculta-'))
  try {
    for(const {id,code} of variants){
      evaluate(code,(session,r)=>{
        write(stage,id+'.sculta','units("mm")\n'+code+'\n')
        write(stage,id+'.png',session.exportScenePngBytes(960,'iso'))
        write(stage,id+'-quad.png',session.exportScenePngBytes(960,'quad'))
        for(const format of formats){
          const bytes=session.exportSceneBytes(format)
          check(bytes.length>16,'空导出 '+format)
          if(format==='step') check(Buffer.from(bytes).toString('ascii',0,12)==='ISO-10303-21','STEP 头异常')
          write(stage,id+'.'+format,bytes)
        }
        report.variants.push({id,parts:r.parts,warnings:r.warnings})
      })
    }
    write(stage,'report.json',JSON.stringify(report,null,2))
    check(!fs.existsSync(out),'输出目录已存在')
    fs.renameSync(stage,out)
  } catch(error){
    for(const f of fs.readdirSync(stage)) fs.unlinkSync(path.join(stage,f))
    fs.rmdirSync(stage)
    throw error
  }
  console.log(path.resolve(out),'完成',report.variants.map(x=>x.id).join(', '))
}
main().catch(e=>{console.error(e.message); process.exitCode=1})
