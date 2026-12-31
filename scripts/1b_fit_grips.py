# Moves the R3's grips, levers and switches to where GTA 6 puts the rider's hands on the donor bike (double).
# Run after 1_build_rig.py and before 2_export_yft.py:  blender -b --python-exit-code 3 --python scripts\1b_fit_grips.py
# Optional, after "--": input.blend output.blend  (default: r3_rigged.blend, changed in place). Runs once per rig.
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
D=r"C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/r3_rigged.blend"
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; SRC=a[0] if a else D; DST=a[1] if len(a)>1 else SRC
PORT=np.array((0,.0205,.001))           # how far OpenSix moves the model to sit on the donor's wheels
OLD=np.array((.269,.3405,.399))         # middle of the R3's right grip, in the rig
NEW=np.array((.296,.4240,.363))-PORT    # middle of the donor's right grip, in the rig's space
YAW=math.radians(5.5)                   # the donor's grips sweep back a little less
CLAMP=np.array((.125,.420,.402))        # inside the fork clamp, where the bar starts
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['handlebars.model']
if o.get('grips_fitted'): print('GRIPS already fitted, nothing changed'); sys.exit(0)
M=np.array(o.matrix_world); Mi=np.linalg.inv(M)
def pieces(co,me):
    _,inv=np.unique(np.round(co/2e-4).astype(np.int64),axis=0,return_inverse=True); inv=inv.ravel()
    e=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',e); e=inv[e.reshape(-1,2)]; lab=np.arange(inv.max()+1)
    while True:
        l=lab.copy(); np.minimum.at(l,e[:,0],lab[e[:,1]]); np.minimum.at(l,e[:,1],lab[e[:,0]]); l=l[l]
        if (l==lab).all(): return lab[inv]
        lab=l
def moved(p,s):
    q=(p-OLD*(s,1,1)); c,n=math.cos(YAW*s),math.sin(YAW*s)
    return np.stack([q[:,0]*c-q[:,1]*n,q[:,0]*n+q[:,1]*c,q[:,2]],1)+NEW*(s,1,1)
def fit(me):
    n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]; vl=pieces(co,me); out=co.copy(); rigid=bent=0
    for i in np.unique(vl):
        k=vl==i; c=co[k]; lo,hi=c.min(0),c.max(0); cx=(lo[0]+hi[0])/2; s=1 if cx>0 else -1; far=max(abs(lo[0]),abs(hi[0]))
        if abs(cx)>.145: out[k]=moved(c,s); rigid+=1
        elif far>.17:   # cables: fixed at the middle, following the levers at the end
            t=np.clip((c[:,0]*s-.06)/.12,0,1); t=(t*t*(3-2*t))[:,None]; out[k]=c+t*(moved(c,s)-c); bent+=1
    me.vertices.foreach_set('co',(out@Mi[:3,:3].T+Mi[:3,3]).ravel()); me.update(); return rigid,bent
def stubs(me,seg):  # a short bar from each fork clamp to its grip
    import bmesh
    bm=bmesh.new(); bm.from_mesh(me); uvs=list(bm.loops.layers.uv); cols=list(bm.loops.layers.color); near=min((f for f in bm.faces),key=lambda f:((o.matrix_world@f.calc_center_median())-Vector(NEW)).length); mat=near.material_index
    uvv=[near.loops[0][u].uv.copy() for u in uvs]; cc=[near.loops[0][c].copy() for c in cols]; new=[]
    for s in(1,-1):
        p=Vector(CLAMP*(s,1,1)); q=Vector(moved(np.array([[.215*s,.366,.413]]),s)[0]); d=(q-p).normalized(); u=d.cross(Vector((0,0,1))).normalized(); w=d.cross(u); rings=[]
        for e in(p,q): rings.append([bm.verts.new(o.matrix_world.inverted()@(e+.0115*(math.cos(6.28318*j/seg)*u+math.sin(6.28318*j/seg)*w))) for j in range(seg)])
        for j in range(seg):
            r=(j+1)%seg
            for tri in((rings[0][j],rings[0][r],rings[1][r]),(rings[0][j],rings[1][r],rings[1][j])): new.append((bm.faces.new(tri),(p+q)/2,d))
    for f,m,d in new:
        f.normal_update(); c=o.matrix_world@f.calc_center_median(); r=(c-m); r-=d*r.dot(d)
        if (o.matrix_world.to_3x3()@f.normal).dot(r)<0: f.normal_flip()
        f.material_index=mat; f.smooth=False
        for l in f.loops:
            for u,v in zip(uvs,uvv): l[u].uv=v
            for c_,v in zip(cols,cc): l[c_]=v
    bm.to_mesh(me); bm.free(); me.update()
L=o.sz_lods; meshes={}
for name in dir(L):
    v=getattr(L,name,None); m=getattr(v,'mesh',None)
    if isinstance(m,bpy.types.Mesh): meshes[m.name]=m
meshes[o.data.name]=o.data
print('LODS',[(m.name,len(m.vertices)) for m in meshes.values()],[n for n in dir(L) if not n.startswith('_')])
for m in meshes.values():
    n=len(m.vertices); r=fit(m); stubs(m,12 if n>1500 else 6); print('FITTED',m.name,'rigid %d bent %d'%r,'verts',n,'->',len(m.vertices))
o['grips_fitted']=True
bpy.ops.wm.save_as_mainfile(filepath=DST,copy=DST!=SRC,relative_remap=True); print('SAVED',DST)
