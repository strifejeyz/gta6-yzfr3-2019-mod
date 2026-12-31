# Draws the instrument display (source/dash.png, 2048 x 2048) that 1d_cockpit.py puts on the bike. Only needed again after a change here:
#   blender -b --python-exit-code 3 --python scripts\0_dash.py
# Top half: the screen. Bottom half: the panel round it. A still picture: engine off, neutral.
import bpy,math,os,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); OUT=R+'/source/dash.png'; OLD=R+'/r3_mod/textures/r3_gauge_d.dds'; KEEP=R+'/source/gauge_original.png'; FONT='C:/Windows/Fonts/bahnschrift.ttf'
bpy.ops.wm.read_homefile(use_empty=True); s=bpy.context.scene; font=bpy.data.fonts.load(FONT); Z=[0.]; M={}
def mat(c):
    if c not in M: m=bpy.data.materials.new('m'); m.diffuse_color=(*[(v/255/12.92 if v<=10 else ((v/255+.055)/1.055)**2.4) for v in c],1); M[c]=m
    return M[c]
def put(o,c): o.data.materials.append(mat(c)); Z[0]+=.0005; o.location.z=Z[0]; s.collection.objects.link(o); return o
def poly(pts,c): me=bpy.data.meshes.new('p'); me.from_pydata([(x,y,0) for x,y in pts],[],[range(len(pts))]); return put(bpy.data.objects.new('p',me),c)
def line(pts,w,c):
    for (x,y),(u,v) in zip(pts,pts[1:]):
        l=math.hypot(u-x,v-y) or 1; a,b=-(v-y)/l*w/2,(u-x)/l*w/2; poly([(x+a,y+b),(u+a,v+b),(u-a,v-b),(x-a,y-b)],c)
def disc(x,y,r,c): return poly([(x+r*math.cos(i*math.pi/32),y+r*math.sin(i*math.pi/32)) for i in range(64)],c)
def ring(x,y,r,w,c,a0=0,a1=360): line([(x+r*math.cos(math.radians(a0+(a1-a0)*i/40)),y+r*math.sin(math.radians(a0+(a1-a0)*i/40))) for i in range(41)],w,c)
def text(t,x,y,h,c,align='CENTER',bold=0,shear=0,turn=0):
    d=bpy.data.curves.new('t','FONT'); d.body=t; d.font=font; d.size=h/.7; d.align_x=align; d.align_y='CENTER'; d.offset=bold; d.shear=shear; o=put(bpy.data.objects.new('t',d),c); o.location.x,o.location.y=x,y; o.rotation_euler.z=math.radians(turn); return o
LCD,INK,PALE,RED=(158,153,130),(24,25,23),(140,136,115),(165,38,28)
poly([(0,0),(1,0),(1,.47),(0,.47)],(30,31,31)); poly([(0,.47),(1,.47),(1,1),(0,1)],LCD)
# ---- the screen: X 0 to 2, Y 0 to 1
K=.493; P=lambda x,y:(.007+x*K,.488+y*K)
def L(p,w,c=INK): line([P(*q) for q in p],w*K,c)
def T(t,x,y,h,c=INK,**k): text(t,*P(x,y),h*K,c,**k)
def B(x0,y0,x1,y1,c=INK,sl=.0): poly([P(x0,y0),P(x1,y0),P(x1+sl,y1),P(x0+sl,y1)],c)
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg','N':'abcef'}
def digit(ch,x,y,h,w=None,t=None,cut=0,pt=.8):     # a seven-part digit, leaning a little, bottom left at x,y
    w=w or h*.52; t=t or h*.13; g=t*.16; lean=.10; q=lambda a,b:P(x+a+b*lean,y+b); m=h/2
    bars=dict(a=(0,h-t,w,h,'h'),g=(0,m-t/2,w,m+t/2,'h'),d=(0,0,w,t,'h'),f=(0,m,t,h,'v'),b=(w-t,m,w,h,'v'),e=(0,0,t,m,'v'),c=(w-t,0,w,m,'v'))
    for k in SEG[ch]:
        a,b,c,d,o=bars[k]
        if o=='h': a+=t*.62+g; c-=t*.62+g; e=t/2; z=(b+d)/2; pts=[(a,z),(a+e*pt,b),(c-e*pt,b),(c,z),(c-e*pt,d),(a+e*pt,d)]
        else: b+=(t*.55 if b==0 else 0)+g; d-=(t*.55 if d==h else 0)+g; e=t/2; z=(a+c)/2; pts=[(z,b),(c,b+e*pt),(c,d-e*pt),(z,d),(a,d-e*pt),(a,b+e*pt)]
        poly([q(*p) for p in pts],INK)
        for i in range(1,cut):         # the thin gaps in the big speed number
            if o=='h': r=a+(c-a)*i/cut; line([q(r,b-.004),q(r,d+.004)],.006*K,LCD)
            else: r=b+(d-b)*i/cut; line([q(a-.004,r),q(c+.004,r)],.006*K,LCD)
def number(t,x,y,h,gap=.74): [digit(ch,x+i*h*gap,y,h) for i,ch in enumerate(t)]
# rev counter: up the left side, then along the top
def rev(r):
    if r<=6: u=r/6; return (.05+.62*u,.50+.34*(1.75*u-.75*u*u))
    return (.67+(r-6)*(1.27/7.6),.84+(r-6)*.0045)
for i in range(0,68):
    a,b=i*.2+.03,(i+1)*.2-.03; L([rev(a),rev((a+b)/2),rev(b)],.030,RED if a>=12 else INK)
for r in range(1,14):
    x,y=rev(r); u,v=rev(r+.05); n=math.hypot(u-x,v-y); dx,dy=-(v-y)/n,(u-x)/n; L([(x+dx*.012,y+dy*.012),(x+dx*.038,y+dy*.038)],.008,RED if r>=12 else INK); T(str(r),x+dx*.082,y+dy*.082,.062 if r<6 else .072,RED if r>=12 else INK,shear=.2,bold=.0004)
T('x1000 r/min',.035,.945,.040,align='LEFT')
# gear
B(.42,.620,.64,.665); T('GEAR',.53,.643,.030,LCD); L([(.42,.620),(.42,.365),(.64,.365),(.64,.620)],.009); T('N',.53,.492,.175,bold=.0022)
# speed
digit('0',1.33,.375,.36,.25,.062,cut=3,pt=.35); T('MPH',1.80,.41,.062,bold=.0006)
# coolant and fuel
def tub(x,y,c=INK): L([(x-.02,y+.004),(x-.012,y),(x-.004,y+.004),(x+.004,y),(x+.012,y+.004),(x+.02,y)],.005,c); L([(x,y+.012),(x,y+.05)],.008,c); disc(*P(x,y+.014),.008*K,c); [L([(x+.004,y+q),(x+.014,y+q)],.005,c) for q in(.032,.044)]
L([(.05,.30),(.05,.195),(.80,.195),(.80,.34)],.007); L([(.05,.30),(.50,.30),(.54,.27)],.007); tub(.10,.215); T('C',.165,.245,.05); [B(.21+i*.085,.215,.285+i*.085,.28) for i in range(3)]; T('H',.765,.245,.05)
L([(1.14,.30),(1.14,.195),(1.93,.195),(1.93,.34)],.007); L([(1.14,.30),(1.90,.30)],.007)
B(1.17,.215,1.20,.28); B(1.177,.25,1.193,.27,LCD); L([(1.20,.262),(1.213,.25),(1.213,.225)],.006); T('E',1.255,.245,.05); [B(1.30+i*.095,.215,1.385+i*.095,.28) for i in range(6)]; T('F',1.90,.245,.05)
number('912',.10,.045,.105); T('ODO',.50,.07,.045); number('203',1.24,.045,.105); T('mile',1.62,.07,.045)
# ---- the panel: warning lights, neutral and oil lit
DIM,GR,RD=(52,53,53),(70,230,110),(240,60,50)
def icon(x,y,on,glow=None):
    if on: disc(x,y,.0205,tuple(int(v*.30+20) for v in on)); disc(x,y,.0175,on)
    else: ring(x,y,.0165,.0022,DIM)
x=.098; icon(x,.312,GR); text('N',x,.312,.017,(15,60,25),bold=.0004); icon(x,.252,None); text('!',x,.252,.016,DIM); icon(x,.192,RD); poly([(x-.010,.187),(x+.005,.187),(x+.008,.196),(x-.010,.196)],(80,10,8)); line([(x+.006,.194),(x+.013,.200)],.0022,(80,10,8)); icon(x,.132,None); line([(x-.008,.128),(x-.008,.137),(x+.008,.137),(x+.008,.128),(x-.008,.128)],.002,DIM)
x=.925; icon(x,.190,None); line([(x-.008,.190),(x+.008,.190)],.002,DIM); icon(x,.145,None); text('ABS',x,.145,.009,DIM); icon(x,.100,None); line([(x-.007,.100),(x+.007,.100)],.002,DIM)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=1; o=bpy.data.objects.new('c',c); o.location=(.5,.5,5); s.collection.objects.link(o); s.camera=o
r=s.render; r.engine='BLENDER_WORKBENCH'; r.resolution_x=r.resolution_y=2048; r.resolution_percentage=100; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; s.view_settings.view_transform='Standard'
s.display.shading.light='FLAT'; s.display.shading.color_type='MATERIAL'; s.display.render_aa='32'; s.world=bpy.data.worlds.new('w'); r.filepath=OUT; bpy.ops.render.render(write_still=True)
# the round badge on the right comes from the model's own picture (kept in source/gauge_original.png)
if not os.path.exists(KEEP): q=bpy.data.images.load(OLD); g=bpy.data.images.new('g',*q.size); g.pixels[:]=q.pixels[:]; g.filepath_raw=KEEP; g.file_format='PNG'; g.save()
g=bpy.data.images.load(KEEP); assert tuple(g.size)==(1024,1024); g.scale(2048,2048); new=bpy.data.images.load(OUT); a=np.array(new.pixels[:],np.float32).reshape(2048,2048,4); b=np.array(g.pixels[:],np.float32).reshape(2048,2048,4)
y,x=np.mgrid[0:2048,0:2048]; k=np.hypot(x-914*2,y-(1023-753)*2)<66; a[k]=np.where(b[k]>.2,b[k],a[k]); a[...,3]=1; new.pixels[:]=a.ravel(); new.filepath_raw=OUT; new.file_format='PNG'; new.save(); print('DASH',OUT)
