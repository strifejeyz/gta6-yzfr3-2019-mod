# The R3's windshield as real window glass, and its instrument display. Run after 1c_fit_front.py and before 2_export_yft.py:
#   blender -b --python-exit-code 3 --python scripts\1d_cockpit.py
# Glass within 15 cm of a lamp becomes a ribbed lamp lens in the game unless it is on a window bone, so the windshield gets one.
# The clear cover over the display became such a lens too and hid it: it is left out. The display's picture is source/dash.png
# (drawn by 0_dash.py). Changes r3_rigged.blend in place; the picture can be put on again, the rest happens once per rig.
import bpy,bmesh,sys,os,struct,math,importlib,numpy as np
from mathutils import Vector as V
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); D=R+'/r3_mod/'
bpy.ops.wm.open_mainfile(filepath=D+'r3_rigged.blend')
I=lambda m:importlib.import_module('bl_ext.user_default.sollumz.'+m)
src=open(R+'/scripts/1_build_rig.py',encoding='utf-8').read(); exec(src[src.index('# ---- DDS writer'):src.index('imgs={}')])   # its picture writer
# ---- the picture
im=bpy.data.images.load(R+'/source/dash.png'); w,h=im.size; a=np.array(im.pixels[:],np.float32).reshape(h,w,4)[::-1]*255; bpy.data.images.remove(im)
q=a[...,:3]/255; a[...,:3]=np.maximum(np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4)*255,8.2)     # OpenSix brightens it by as much (30 came out as 95, 158 as 200)
old=bpy.data.images['r3_gauge_d']; f=D+'textures/r3_gauge_d.dds'; os.remove(f); new=dds('r3_gauge_new',a); os.replace(D+'textures/r3_gauge_new.dds',f); bpy.data.images.remove(new); old.filepath=f; old.reload(); print('PICTURE',old.name,w,h,os.path.getsize(f))
sp=bpy.data.images['r3_gauge_s']; print('SPEC',[round(x,3) for x in sp.pixels[:4]])
# ---- the glass
o=bpy.data.objects['chassis.model']; frag=next(x for x in bpy.data.objects if x.type=='ARMATURE' and 'wheel_lf' in x.data.bones); HEAD=V((0,.59,.49))
if 'windscreen' in frag.data.bones: print('GLASS already done')
else:
    bh=I('tools.blenderhelper'); T=I('sollumz_properties'); ST,LL=T.SollumType,T.LODLevel; vl=bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    hid=frag.hide_get(); frag.hide_set(False); vl.objects.active=frag; frag.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); e=frag.data.edit_bones.new('windscreen'); e.head=HEAD; e.tail=HEAD+V((0,.1,0)); e.align_roll(V((0,0,1))); e.parent=frag.data.edit_bones['chassis']; bpy.ops.object.mode_set(mode='OBJECT'); frag.hide_set(hid)
    B=frag.data.bones['windscreen']; assert (B.matrix_local.to_translation()-HEAD).length<1e-5 and abs(B.matrix_local.to_3x3().determinant()-1)<1e-5 and (B.matrix_local.to_3x3()@V((1,0,0))-V((1,0,0))).length<1e-5
    def kind(f,me_mats):
        if me_mats[f.material_index]!='r3_glass': return ''
        c=[v.co for v in f.verts]
        if min(p.y for p in c)<.44 or min(p.z for p in c)<.33: return ''
        return 'cover' if all(abs(p.x)<.09 and .55<p.y<.61 and .39<p.z<.45 and abs(p.z-p.y+.160)<.006 for p in c) else 'shield'
    out={}
    for l in(LL.VERYHIGH,LL.HIGH,LL.MEDIUM,LL.LOW):
        me=o.sz_lods.get_lod(l).mesh; names=[m.name for m in me.materials]; s=me.copy(); s.name=f'yzfr3.windscreen.{l.name.lower()}'
        n={'cover':0,'shield':0}
        for m,drop in((me,('cover','shield')),(s,('cover',''))):
            bm=bmesh.new(); bm.from_mesh(m); bm.faces.ensure_lookup_table(); k=[kind(x,names) for x in bm.faces]
            if m is me: n={q:k.count(q) for q in n}
            bmesh.ops.delete(bm,geom=[x for x,q in zip(bm.faces,k) if q in drop],context='FACES')
            if m is s:
                for x in bm.verts: x.co-=HEAD
                if bm.verts.layers.deform.active: bm.verts.layers.deform.remove(bm.verts.layers.deform.active)
                for x in bm.faces: x.material_index=0
            bm.to_mesh(m); bm.free()
        g=bpy.data.materials['r3_glass']; s.materials.clear(); s.materials.append(g); s.update(); me.update(); out[l]=s; print('GLASS',l.name,'windshield',n['shield'],'cover left out',n['cover'],'-> rest',len(me.polygons),'custom normals',s.has_custom_normals); assert n['shield'] and n['cover']
    p=bh.create_blender_object(ST.DRAWABLE_MODEL,'windscreen.model',out[LL.HIGH]); p.parent=o.parent; L=p.sz_lods; L.active_lod_level=LL.HIGH
    for l,m in out.items(): L.get_lod(l).mesh=m
    bh.add_child_of_bone_constraint(p,frag,'windscreen'); vl.update(); q=[p.matrix_world@v.co for v in p.data.vertices]; print('PLACE',[round(min(x[i] for x in q),3) for i in range(3)],[round(max(x[i] for x in q),3) for i in range(3)])
bpy.ops.wm.save_as_mainfile(filepath=D+'r3_rigged.blend',relative_remap=True); print('SAVED')
