# Exhaust in its own greys, dark swingarm, gold upper fork tubes. Run after 1d_cockpit.py and before 2_export_yft.py:
#   blender -b --python-exit-code 3 --python scripts\1e_parts_colour.py
# Also tilts the upper forks a little: 1c_fit_front.py lifted the lower forks, which left their silver tubes 11 mm in front of the
# gold ones instead of inside them. Changes r3_rigged.blend in place, once per rig; only the exhaust's picture can be made again.
import bpy,sys,os,struct,importlib,numpy as np
from mathutils.bvhtree import BVHTree
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); D=R+'/r3_mod/'
bpy.ops.wm.open_mainfile(filepath=D+'r3_rigged.blend')
I=lambda m:importlib.import_module('bl_ext.user_default.sollumz.'+m); sm=I('ydr.shader_materials'); LL=I('sollumz_properties').LODLevel; LODS=(LL.VERYHIGH,LL.HIGH,LL.MEDIUM,LL.LOW)
src=open(R+'/scripts/1_build_rig.py',encoding='utf-8').read(); exec(src[src.index('# ---- DDS writer'):src.index('imgs={}')])
lin=lambda c:[255*(x/3294.6 if x<=10.3 else ((x/255+.055)/1.055)**2.4) for x in c]          # OpenSix brightens the stored colour by as much
spec=lambda rough:(163,255*min(1,(.92-rough)/.87/.982),255)                                  # not metal: a metal look mirrors the sky and turns white
flat=lambda n,c:dds(n,np.full((16,16,4),(*c,255),np.float32))
GOLD=(205,145,40)
# ---- the exhaust's picture: its own drawing, its shades set to those of a real one (grey can and heat shield, bare metal end cap)
TONE=((0,0),(20,20),(41,66),(68,71),(98,77),(142,112),(181,150),(255,215)); WARM=(1.06,.98,.92)
bc_plain=bc
def bc(px,alpha):
    """Even 4x4 blocks get the nearest colour the format can mix; plain rounding tints greys this dark."""
    out=np.frombuffer(bc_plain(px,alpha),dtype=[('a','<u2'),('b','<u2'),('i','<u4')]).copy(); h,w=px.shape[:2]; c=px.reshape(h//4,4,w//4,4,4).swapaxes(1,2).reshape(-1,16,4)[:,:,:3]
    even=(c.max(1)-c.min(1)).max(1)<14; m=c.mean(1)[even]; A=np.zeros(len(m),np.uint32); B=A.copy()
    for ch,(top,sh) in enumerate(((31,11),(63,5),(31,0))):
        lv=np.arange(top+1); p,q=[x.ravel() for x in np.meshgrid(lv,lv)]; k=abs(p-q)<=1; p,q=p[k],q[k]; mix=(2*p+q)*255/3/top
        j=abs(m[:,ch,None]-mix[None]).argmin(1); A|=p[j].astype(np.uint32)<<sh; B|=q[j].astype(np.uint32)<<sh
    sw=A<B; out['a'][even]=np.where(sw,B,A); out['b'][even]=np.where(sw,A,B); out['i'][even]=np.where(A==B,0,np.where(sw,0xFFFFFFFF,0xAAAAAAAA)); return out.tobytes()
src_im=bpy.data.images.load(D+'textures/r3_muffler_d.dds'); w,h=src_im.size; px=np.array(src_im.pixels[:],np.float32).reshape(h,w,4)[::-1]*255; bpy.data.images.remove(src_im)
g=np.interp(px[...,:3].mean(2),*zip(*TONE)); q=np.clip(g[...,None]*WARM,0,255)/255; px[...,:3]=np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4)*255; px[...,3]=255
if os.path.exists(D+'textures/r3_exhaust_d.dds'): os.remove(D+'textures/r3_exhaust_d.dds')
old=bpy.data.images.get('r3_exhaust_d')
if old: old.name='r3_exhaust_old'
EXD=dds('r3_exhaust_d',px); bc=bc_plain
if old: old.user_remap(EXD); bpy.data.images.remove(old)
if 'r3_gold' in bpy.data.materials:
    bpy.data.materials['r3_dark_exhaust'].node_tree.nodes['DiffuseSampler'].image=EXD; bpy.ops.wm.save_as_mainfile(filepath=D+'r3_rigged.blend',relative_remap=True); print('SAVED only the exhaust picture, the rest was done'); sys.exit(0)
for n in('r3_dark_d','r3_dark_s','r3_gold_d','r3_gold_s'):
    if os.path.exists(D+f'textures/{n}.dds'): os.remove(D+f'textures/{n}.dds')
im=flat('r3_dark_d',(8,8,8)); f=D+'textures/r3_dark_d.dds'; b=open(f,'rb').read()             # wanted 31,31,31: a third of the darkest grey the format has
open(f,'wb').write(b[:128]+struct.pack('<HHI',0x0841,0,0xFFFFFFFF)*((len(b)-128)//8)); im.reload()
flat('r3_dark_s',spec(.5)); flat('r3_gold_d',lin(GOLD)); flat('r3_gold_s',spec(.35))
def mat(name,kind,bump):
    m=sm.create_shader('vehicle_mesh.sps'); m.name=name; N=m.node_tree.nodes
    for a,i in(('DiffuseSampler',bpy.data.images[f'r3_{kind}_d']),('BumpSampler',bump),('SpecSampler',bpy.data.images[f'r3_{kind}_s']),('DirtSampler',bpy.data.images['r3_dirt'])):
        N[a].image=i; N[a].texture_properties.embedded=True
        if a!='DiffuseSampler': i.colorspace_settings.name='Non-Color'
    N['matDiffuseColor'].set_vec3((1,1,1)); return m
bump=lambda n:bpy.data.materials[n].node_tree.nodes['BumpSampler'].image
EX,SW,GO=mat('r3_dark_exhaust','dark',bump('r3_muffler')),mat('r3_dark_swingarm','dark',bump('r3_mech')),mat('r3_gold','gold',bump('r3_mech')); EX.node_tree.nodes['DiffuseSampler'].image=EXD
def islands(me):
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); inv=np.unique(np.round(co/2e-4).astype(int),axis=0,return_inverse=True)[1].ravel()
    e=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',e); e=inv[e.reshape(-1,2)]; lab=np.arange(inv.max()+1)
    while True:
        l=lab.copy(); np.minimum.at(l,e[:,0],lab[e[:,1]]); np.minimum.at(l,e[:,1],lab[e[:,0]]); l=l[l]
        if (l==lab).all(): return lab[inv]
        lab=l
def recolour(o,new,pick):
    """pick(mesh, islands, r3_mech faces) gives the wanted faces of the finest level; the others take what is nearest."""
    top=o.sz_lods.get_lod(LL.VERYHIGH).mesh; mech=lambda me:[f for f in me.polygons if me.materials[f.material_index].name=='r3_mech']
    fs=mech(top); want=pick(top,islands(top),fs); assert want; tree=BVHTree.FromPolygons([v.co for v in top.vertices],[tuple(f.vertices) for f in fs])
    hit=[f.index in want for f in fs]; plan=[]
    for l in LODS:
        me=o.sz_lods.get_lod(l).mesh; plan.append((l,me,[f.index for f in mech(me) if (f.index in want if l==LL.VERYHIGH else hit[tree.find_nearest(f.center)[2]])]))
    for l,me,ix in plan:
        me.materials.append(new); k=len(me.materials)-1
        for i in ix: me.polygons[i].material_index=k
        me.update(); print('PART',o.name,l.name,new.name,len(ix),'of',len(me.polygons),'faces, cm2 %d'%(1e4*sum(me.polygons[i].area for i in ix))); assert ix
# ---- exhaust: its material is on nothing else
o=bpy.data.objects['chassis.model']
for l in LODS:
    me=o.sz_lods.get_lod(l).mesh
    for i,m in enumerate(me.materials):
        if m.name=='r3_muffler': me.materials[i]=EX; print('PART exhaust',l.name,sum(f.material_index==i for f in me.polygons),'faces')
# ---- swingarm: the biggest piece only, not the chain, brake or nuts
def beam(me,lab,fs):
    a={}
    for f in fs: k=lab[f.vertices[0]]; a[k]=a.get(k,0)+f.area
    k=max(a,key=a.get); assert .28<a[k]<.33; return {f.index for f in fs if lab[f.vertices[0]]==k}
recolour(bpy.data.objects['swingarm.model'],SW,beam)
# ---- upper fork tubes: only their gold faces, the seals and caps stay
def tubes(me,lab,fs):
    im=bpy.data.materials['r3_mech'].node_tree.nodes['DiffuseSampler'].image; w,h=im.size; px=np.array(im.pixels[:],np.float32).reshape(h,w,4); uv=me.uv_layers[0].uv; out=set()
    for f in fs:
        q=[uv[i].vector for i in f.loop_indices]; u=sum(p.x for p in q)/len(q)%1; v=sum(p.y for p in q)/len(q)%1; c=px[int(v*h)%h,int(u*w)%w]
        if c[0]-c[2]>.12: out.add(f.index)
    return out
o=bpy.data.objects['forks_u.model']; recolour(o,GO,tubes)
UP,LEAN,TOP,LOW=.0272,.414/.91,.407,-.032; M=np.array(o.matrix_world); Mi=np.linalg.inv(M); seen=set()
for l in LODS:
    me=o.sz_lods.get_lod(l).mesh
    if me.name in seen: continue
    seen.add(me.name); n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    co[:,1]+=UP*LEAN*np.clip((TOP-co[:,2])/(TOP-LOW),0,1); me.vertices.foreach_set('co',(co@Mi[:3,:3].T+Mi[:3,3]).ravel()); me.update()
print('FORKS tilted, bottom %.1f mm forward'%(1000*UP*LEAN))
bpy.ops.wm.save_as_mainfile(filepath=D+'r3_rigged.blend',relative_remap=True); print('SAVED')
