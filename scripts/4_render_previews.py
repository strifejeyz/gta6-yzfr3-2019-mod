import bpy,math,sys
from mathutils import Vector as V,Matrix
D="C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/"; S="C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/renders/"
bpy.ops.wm.open_mainfile(filepath=D+'r3_rigged.blend'); sc=bpy.context.scene; f=bpy.data.objects['yzfr3']
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.62,.66,1)
l=bpy.data.lights.new('s','SUN'); l.energy=3; lo=bpy.data.objects.new('s',l); lo.rotation_euler=(.6,.5,.6); sc.collection.objects.link(lo)
sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=16; sc.render.resolution_x,sc.render.resolution_y=1100,750
for o in bpy.data.objects:
    if o.name.endswith('.col') : o.hide_render=True
def shot(n,d,s=2.3,c=(0,-.03,.02)):
    c=V(c); cd.ortho_scale=s; cam.location=c+V(d).normalized()*6; cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=S+n; bpy.ops.render.render(write_still=True)
shot('rig_rest.png',(1,.75,.4))
C={'wheel_lf':(1,.25,.2),'wheel_lr':(1,.6,.1),'forks_u':(1,.9,.2),'forks_l':(.3,.9,.3),'handlebars':(.9,.3,1),'swingarm':(.2,.8,1),'chassis':(.45,.47,.52)}
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.color_type='OBJECT'
for b,k in C.items(): bpy.data.objects[b+'.model'].color=(*k,1)
shot('rig_bones.png',(1,.0001,.05))
p=f.pose.bones
for n,a,x in(('forks_u','Z',28),('swingarm','X',-9)): p[n].rotation_mode='XYZ'; p[n].rotation_euler['XYZ'.index(a)]=math.radians(x)
shot('rig_posed.png',(.9,1,.45)); shot('rig_posed_side.png',(1,.0001,.05))
