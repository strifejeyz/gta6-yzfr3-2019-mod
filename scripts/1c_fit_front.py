# Puts the R3's front mudguard and lower forks where the game's own front wheel is.
# Run after 1b_fit_grips.py and before 2_export_yft.py:  blender -b --python-exit-code 3 --python scripts\1c_fit_front.py
# OpenSix sets the bike on the donor's (double's) wheels by the average height of both axles, so the game's front wheel
# ended up 27 mm above the R3's own axle and went through the mudguard. Changes r3_rigged.blend in place, once per rig.
import bpy,sys,math,numpy as np
D=r"C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/r3_rigged.blend"
PORT=.001                       # how far OpenSix moves the model up
AXLE=-.222-PORT                 # double's front axle, in the rig's space
ARCH=.006                       # the mudguard's arch goes up a little more, to clear the tyre (sized by 4c_front_tyre.py)
bpy.ops.wm.open_mainfile(filepath=D)
o=bpy.data.objects['forks_l.model']
if o.get('front_fitted'): print('FRONT already fitted, nothing changed'); sys.exit(0)
a=next(x for x in bpy.data.objects if x.type=='ARMATURE' and 'wheel_lf' in x.data.bones); W=a.matrix_world@a.data.bones['wheel_lf'].head_local
UP=AXLE-W.z; print('FRONT up %.1f mm'%(UP*1000)); assert .01<UP<.05
M=np.array(o.matrix_world); Mi=np.linalg.inv(M); L=o.sz_lods; meshes={o.data.name:o.data}
for n in dir(L):
    m=getattr(getattr(L,n,None),'mesh',None)
    if isinstance(m,bpy.types.Mesh): meshes[m.name]=m
for me in meshes.values():
    n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    body=[i for i,m in enumerate(me.materials) if m.name.startswith('r3_body')]; b=np.zeros(n,bool); b[[v for f in me.polygons if f.material_index in body for v in f.vertices]]=True
    s=np.clip((co[:,2]+.08)/.08,0,1); co[:,2]+=UP+np.where(b,ARCH*s*s*(3-2*s),0)
    me.vertices.foreach_set('co',(co@Mi[:3,:3].T+Mi[:3,3]).ravel()); me.update()
    k=b&(abs(co[:,0])<.03); r=np.hypot(co[k,1]-W.y,co[k,2]-AXLE); ang=np.degrees(np.arctan2(co[k,2]-AXLE,co[k,1]-W.y)); print('FITTED',me.name,n,'arch inner edge in the middle, mm from the game\'s axle:',*['%d:%.0f'%(g,1000*r[abs(ang-g)<10].min()) for g in range(45,181,15) if (abs(ang-g)<10).any()])
o['front_fitted']=True
bpy.ops.wm.save_as_mainfile(filepath=D,relative_remap=True); print('SAVED')
