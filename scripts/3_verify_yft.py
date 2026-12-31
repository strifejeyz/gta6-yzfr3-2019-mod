import bpy,sys
E="C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/export_yft/"
bpy.ops.wm.read_homefile(use_empty=True); print('IMP',bpy.ops.sollumz.import_assets(directory=E,files=[{'name':'yzfr3.yft'}]))
a=next(o for o in bpy.data.objects if o.type=='ARMATURE'); print('V bones',len(a.data.bones))
b={x.name:(a.matrix_world@x.head_local) for x in a.data.bones}
for n in('wheel_lf','wheel_lr','seat_f','handlebars','forks_u','forks_l','swingarm'): print('V',n,[round(c,3) for c in b[n]],'parent',a.data.bones[n].parent.name)
print('V bike test:', 'wheel_rf' not in b and abs(b['wheel_lf'].x)<.1 and abs(b['wheel_lr'].x)<.1)
for l in('very_high','high','medium','low'):
    n=0
    for o in bpy.data.objects:
        if 'drawable_model' in str(o.sollum_type).lower():
            m=getattr(o.sz_lods,l).mesh; n+=len(m.polygons) if m else 0
    print('V tris',l,n)
print('V models',sorted(o.name for o in bpy.data.objects if 'drawable_model' in str(o.sollum_type).lower())); print('V bounds',[(o.name,str(o.sollum_type),round(o.child_properties.mass)) for o in bpy.data.objects if 'bound' in str(o.sollum_type).lower()])
print('V mats',len(bpy.data.materials),'missing textures',[ (m.name,n.name) for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.name in('DiffuseSampler','BumpSampler','SpecSampler') and (not n.image or not n.image.size[0])])
