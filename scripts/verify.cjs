// Optional. Resolve pinned test tools from the calling project's node_modules.
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict')
const dep = require('node:module').createRequire(path.resolve('package.json'))
const read = f => JSON.parse(fs.readFileSync(f, 'utf8'))
const sha = data => require('node:crypto').createHash('sha256').update(data).digest('hex')
const [dir, route] = process.argv.slice(2)
const rad = deg => deg * Math.PI / 180
const rot = {x:0,y:0,z:0,w:1}
function xyz([e,n,u]) {
  assert([e,n,u].every(Number.isFinite),'invalid ENU point')
  return {x:e,y:u,z:-n}
}
function move([x,y,z], angle, [e,n,u]) {
  let c=Math.cos(angle), s=Math.sin(angle)
  return [e+c*x-s*y,n+s*x+c*y,z+u]
}
async function run() {
  const idx=read(path.join(dir,'index.json'))
  assert.equal(idx.state,'ready','batch not ready')
  const validator=dep('gltf-validator'), seen=new Set()
  let warnings=0
  for (const asset of idx.assets) {
    if (seen.has(asset.key)) continue
    assert.match(asset.key,/^[a-f0-9]{64}$/)
    const folder=path.join(dir,'cache',asset.key)
    const hashes=read(path.join(folder,'hashes.json'))
    const data=fs.readFileSync(path.join(folder,'model.glb'))
    assert.equal(sha(data),hashes['model.glb'],'modified GLB')
    const {issues}=await validator.validateBytes(new Uint8Array(data),{maxIssues:200})
    if (issues.messages.length) console.log(asset.id, issues.messages.slice(0,3))
    assert(!issues.truncated && !issues.numErrors,'invalid GLB or truncated report')
    warnings+=issues.numWarnings
    seen.add(asset.key)
  }
  console.log('Khronos GLB',seen.size,'errors 0, warnings',warnings)
  if (!route) return
  const R=dep('@dimforge/rapier3d-compat')
  await R.init()
  const cfg=read(route), world=new R.World({x:0,y:-9.81,z:0}), names=new Map()
  assert(cfg.solids.length && cfg.blocked.length && cfg.stops.length,'need solids, positive and negative tests')
  const ids=new Set(idx.assets.map(a=>a.id))
  const sensors=new R.World({x:0,y:0,z:0}), zones=new Map()
  for (const asset of idx.assets) {
    const zone=cfg.zones[asset.id]
    if(zone) {
      const t=xyz(move(zone.center,rad(asset.yaw||0),asset.at||[0,0,0]))
      assert(zone.radius>0)
      const sensor=sensors.createCollider(R.ColliderDesc.ball(zone.radius).setTranslation(t.x,t.y,t.z).setSensor(true))
      zones.set(sensor.handle,asset.id)
    }
    const folder=path.join(dir,'cache',asset.key)
    const raw=fs.readFileSync(path.join(folder,'site.json'))
    assert.equal(sha(raw),read(path.join(folder,'hashes.json'))['site.json'],'modified site')
    for (const site of JSON.parse(raw).sites) {
      assert(site.xy,'collision fixture uses local xy only')
      const a=rad(site.rotation), b=rad(asset.yaw||0)
      for (const [part,x,y,z,w,d,h] of site.parts) {
        const name=site.id+'_'+part
        if (!cfg.solids.includes(name)) continue
        const local=move([x,y,z+h/2],a,[...site.xy,site.base||0])
        const p=xyz(move(local,b,asset.at||[0,0,0]))
        const box=R.ColliderDesc.cuboid(w/2,h/2,d/2).setTranslation(p.x,p.y,p.z)
          .setRotation({x:0,y:Math.sin((a+b)/2),z:0,w:Math.cos((a+b)/2)})
        names.set(world.createCollider(box).handle,asset.id+'/'+name)
      }
    }
  }
  assert(names.size,'no matching colliders')
  world.step()
  function sweep(from,to,height=cfg.height) {
    const r=cfg.radius
    assert(r>0 && height>=2*r)
    const p=xyz(from), q=xyz(to), v={x:q.x-p.x,y:q.y-p.y,z:q.z-p.z}
    assert(Math.hypot(v.x,v.y,v.z)>0,'empty route segment')
    p.y+=height/2
    const hit=world.castShape(p,rot,v,new R.Capsule(height/2-r,r),0,1,true)
    return hit? names.get(hit.collider.handle):null
  }
  sensors.step()
  const routeIds=cfg.stops.map(s=>s.id)
  assert.equal(new Set(routeIds).size,routeIds.length,'repeat id')
  function overlaps(foot) {
    const p=xyz(foot), r=cfg.radius, hit=[]
    p.y+=cfg.height/2
    sensors.intersectionsWithShape(p,rot,new R.Capsule(cfg.height/2-r,r),
      c=>{hit.push(zones.get(c.handle));return true})
    return hit
  }
  function advance(saved,id) {
    return saved<routeIds.length && id===routeIds[saved] ? saved+1 : saved
  }
  let prev=cfg.start, saved=0
  assert.deepEqual(overlaps(prev),[],'spawn inside trigger')
  if(routeIds.length>1) assert.equal(advance(0,routeIds[1]),0,'skipped checkpoint')
  for (const stop of cfg.stops) {
    assert(ids.has(stop.id),'unknown stop '+stop.id)
    assert.equal(sweep(prev,stop.point),null,'route blocked before '+stop.id)
    const triggered=overlaps(stop.point)
    assert.deepEqual(triggered,[stop.id],'missing or overlapping trigger')
    saved=advance(saved,triggered[0])
    assert.equal(advance(saved,stop.id),saved,'double trigger')
    prev=stop.point
  }
  for(const sample of cfg.blocked) {
    assert(sample.hit && typeof sample.hit==='string')
    assert.equal(sweep(sample.from,sample.to,sample.height),sample.hit,'unexpected obstruction')
  }
  assert.equal(saved,routeIds.length)
  console.log('Ordered trigger checks',saved,'complete')
  sensors.free()
  world.free()
  console.log('Rapier capsule',cfg.stops.length,'clear segments,',cfg.blocked.length,'expected hits')
}
run().catch(e=>{ console.error(e.message); process.exitCode=1 })
