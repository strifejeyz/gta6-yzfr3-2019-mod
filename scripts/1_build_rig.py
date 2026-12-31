import bpy,bmesh,math,json,struct,importlib,numpy as np,os,time
from mathutils import Matrix,Vector as V
T=time.time(); SRC="C:/Users/GrayFox/Downloads/2019_yamaha_yzf-r3.glb"; D="C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/"; NAME='yzfr3'
P='bl_ext.user_default.sollumz.'; I=lambda m:importlib.import_module(P+m)
sp=I('sollumz_properties'); bh=I('tools.blenderhelper'); sm=I('ydr.shader_materials'); cm=I('ybn.collision_materials'); mh=I('tools.meshhelper'); ST=sp.SollumType; LL=sp.LODLevel
bpy.ops.wm.read_homefile(use_empty=True)
# ---- glb json
raw=open(SRC,'rb').read(); n=struct.unpack('<I',raw[12:16])[0]; G=json.loads(raw[20:20+n]); BIN=20+n+8
bpy.ops.import_scene.gltf(filepath=SRC)
R=Matrix.Translation((0,0.01,-.55))@Matrix.Rotation(math.pi/2,4,'Z')
objs=[o for o in bpy.data.objects if o.type=='MESH']
# ---- DDS writer (BC1 / BC3, range fit, full mips)
def bc(px,alpha):
    h,w=px.shape[:2]; b=px.reshape(h//4,4,w//4,4,4).swapaxes(1,2).reshape(-1,16,4).astype(np.float32); c=b[:,:,:3]
    mean=c.mean(1,keepdims=True); q=c-mean; cov=np.einsum('nij,nik->njk',q,q); ax=np.ones((len(c),3),np.float32)
    for _ in range(5): ax=np.einsum('nij,nj->ni',cov,ax)+1e-6; ax/=np.linalg.norm(ax,axis=1,keepdims=True)
    t=np.einsum('nij,nj->ni',q,ax); lo=mean[:,0]+ax*t.min(1)[:,None]; hi=mean[:,0]+ax*t.max(1)[:,None]
    def p565(v): v=np.clip(v,0,255); return (np.round(v[:,0]*31/255).astype(np.uint32)<<11)|(np.round(v[:,1]*63/255).astype(np.uint32)<<5)|np.round(v[:,2]*31/255).astype(np.uint32)
    def u565(p): return np.stack([(p>>11)*255/31,((p>>5)&63)*255/63,(p&31)*255/31],1)
    a,d=p565(hi),p565(lo); s=a<d; a,d=np.where(s,d,a),np.where(s,a,d); A,Dd=u565(a),u565(d); pal=np.stack([A,Dd,(2*A+Dd)/3,(A+2*Dd)/3],1)
    ix=((c[:,:,None]-pal[:,None])**2).sum(3).argmin(2).astype(np.uint32); ix[a==d]=0
    bits=(ix<<(2*np.arange(16,dtype=np.uint32))).sum(1).astype('<u4'); out=np.zeros(len(c),dtype=[('a','<u2'),('b','<u2'),('i','<u4')]); out['a']=a;out['b']=d;out['i']=bits
    if not alpha: return out.tobytes()
    al=b[:,:,3]; mx=al.max(1);mn=al.min(1); W=np.array([[1,0]]+[[0,1]]+[[(7-k)/7,k/7] for k in range(1,7)],np.float32); pl=np.round(mx)[:,None]*W[:,0]+np.round(mn)[:,None]*W[:,1]
    ai=np.abs(al[:,:,None]-pl[:,None]).argmin(2).astype(np.uint64); ai[np.round(mx)==np.round(mn)]=0; bb=(ai<<(3*np.arange(16,dtype=np.uint64))).sum(1).astype(np.uint64)
    full=(np.round(mx).astype(np.uint64))|(np.round(mn).astype(np.uint64)<<np.uint64(8))|(bb<<np.uint64(16))
    o2=np.zeros(len(c),dtype=[('al','<u8'),('c','V8')]); o2['al']=full; o2['c']=np.frombuffer(out.tobytes(),'V8'); return o2.tobytes()
def dds(name,px,alpha=False):
    f=D+'textures/'+name+'.dds'
    if os.path.exists(f): im=bpy.data.images.load(f); im.name=name; return im
    h,w=px.shape[:2]; body=[];m=px.astype(np.float32);k=0;H,W=h,w
    while min(H,W)>=4: body.append(bc(m,alpha)); k+=1; m=(m[0::2,0::2]+m[1::2,0::2]+m[0::2,1::2]+m[1::2,1::2])/4; H//=2;W//=2
    hd=struct.pack('<4s7I44x',b'DDS ',124,0xA1007,h,w,max(1,w//4)*max(1,h//4)*(16 if alpha else 8),0,k)+struct.pack('<2I4s5I',32,4,b'DXT5' if alpha else b'DXT1',0,0,0,0,0)+struct.pack('<5I',0x401008,0,0,0,0)
    assert len(hd)==128; open(f,'wb').write(hd+b''.join(body)); im=bpy.data.images.load(f); im.name=name; return im
imgs={}
def pix(ti,mx,uvs=(0,)):
    if ti is None or ti.get('texCoord',0) not in uvs: return None
    i=G['textures'][ti['index']]['source']
    if (i,mx) not in imgs:
        g=G['images'][i]; bv=G['bufferViews'][g['bufferView']]; o=BIN+bv.get('byteOffset',0); f=bpy.app.tempdir+f'i{i}'+('.png' if 'png' in g['mimeType'] else '.jpg'); open(f,'wb').write(raw[o:o+bv['byteLength']])
        im=bpy.data.images.load(f); im.colorspace_settings.name='Non-Color'; w,h=im.size; w2=min(mx,max(16,2**round(math.log2(w)))); h2=min(mx,max(16,2**round(math.log2(h))))
        if (w2,h2)!=(w,h): im.scale(w2,h2)
        a=np.empty(w2*h2*4,np.float32); im.pixels.foreach_get(a); imgs[i,mx]=np.clip(a.reshape(h2,w2,4)[::-1]*255,0,255); bpy.data.images.remove(im)
    return imgs[i,mx]
s2l=lambda c:255*(12.92*c if c<=.0031308 else 1.055*c**(1/2.4)-.055)
# ---- materials
SH={'mat_livery_0_634_001':'vehicle_paint3','mat_rim634_001':'vehicle_paint3','mat_fronttyre001':'vehicle_tire','mat_backtyre001':'vehicle_tire','mat_glasstint634_001':'vehicle_vehglass','mat_glass634_001':'vehicle_vehglass','BASE_glass_edge':'vehicle_vehglass','mat_light634':'vehicle_lightsemissive'}
NM={'mat_livery_0_634_001':'body','mat_rim634_001':'rim','mat_fronttyre001':'tyre_f','mat_backtyre001':'tyre_r','mat_glasstint634_001':'indicator','mat_glass634_001':'glass','BASE_glass_edge':'glass_edge','mat_light634':'lights','mat_mechanics634_001':'mech','mat_cockpit634_001':'cockpit','mat_muffler634':'muffler','exmanifold634_634_001':'manifold','mat_brake634':'brake','mat_chain_1_001':'chain','mat_gear634':'gear','mat_gauge634':'gauge','mat_mirrorview':'mirror'}
SH['mat_glasstint634_001']='vehicle_lightsemissive'; NEW={}
for g in G['materials']:
    k=g['name']
    if k not in NM: continue
    pb=g.get('pbrMetallicRoughness',{}); f=pb.get('baseColorFactor',[1,1,1,1]); mx=2048 if NM[k] in('body','mech') else 1024; c=pix(pb.get('baseColorTexture'),mx)
    for t in(pb.get('baseColorTexture'),g.get('normalTexture'),pb.get('metallicRoughnessTexture')):
        if t and t.get('texCoord',0): print('TEXCOORD',k,'normal' if t is g.get('normalTexture') else 'mr' if t is pb.get('metallicRoughnessTexture') else 'base',t)
    sh=SH.get(k,'vehicle_mesh')
    if c is None: c=np.full((16,16,4),255,np.float32)
    if os.path.exists(D+'textures/r3_'+NM[k]+'_d.dds'): c=c[:16,:16]
    c=c*np.array([*(s2l(x)/255 for x in f[:3]),f[3]],np.float32); glass='glass' in NM[k]
    if NM[k]=='indicator': c=np.full((16,16,4),255,np.float32)*np.array([1,.42,.05,1])
    if glass: c=c.copy(); c[...,3]=np.minimum(c[...,3],90)
    m=sm.create_shader(sh+'.sps'); m.name='r3_'+NM[k]; N=m.node_tree.nodes
    tex={'DiffuseSampler':dds('r3_'+NM[k]+'_d',c,glass)}
    nr=pix(g.get('normalTexture'),1024 if mx==1024 else 2048,(0,1,2))  # channels 1 and 2 hold the same layout as 0 in this model
    if 'BumpSampler' in N: tex['BumpSampler']=dds('r3_'+NM[k]+'_n',nr if nr is not None else np.full((16,16,4),(128,128,255,255),np.float32))
    mr=pix(pb.get('metallicRoughnessTexture'),1024,(0,1,2)); mr=mr if mr is not None else np.full((16,16,4),255,np.float32); sv=np.full(mr.shape,255,np.float32); sv[...,0]=60+150*mr[...,2]/255*pb.get('metallicFactor',1); sv[...,1]=255-mr[...,1]*pb.get('roughnessFactor',1); sv[...,2]=255
    if 'SpecSampler' in N: tex['SpecSampler']=dds('r3_'+NM[k]+'_s',sv)
    if 'DirtSampler' in N: tex['DirtSampler']=bpy.data.images.get('r3_dirt') or dds('r3_dirt',np.full((16,16,4),(60,50,40,255),np.float32))
    if 'DiffuseSampler2' in N: tex['DiffuseSampler2']=bpy.data.images.get('r3_clear') or dds('r3_clear',np.zeros((16,16,4),np.float32),True)
    for a,im in tex.items():
        N[a].image=im; N[a].texture_properties.embedded=True
        if a!='DiffuseSampler': im.colorspace_settings.name='Non-Color'
    if 'matDiffuseColor' in N: N['matDiffuseColor'].set_vec3((1,1,1))
    NEW[k]=m
# ---- recolourable paint: blue becomes the vehicle's primary colour, black panels and logos a livery over it
BLUE=np.array([25,45,115],np.float32)
def livery(k,mx):
    c=pix(next(g for g in G['materials'] if g['name']==k)['pbrMetallicRoughness']['baseColorTexture'],mx); b=np.clip((c[...,2]-c[...,0])/85,0,1); b[b>.9]=1; b[b<.1]=0
    a=1-b; o=np.where(a[...,None]>.15,(c[...,:3]-b[...,None]*BLUE)/np.maximum(a,.15)[...,None],24); return np.dstack([np.clip(o,0,255),a*255]).astype(np.float32),b
def spare(key,name,shader,tex):
    m=sm.create_shader(shader+'.sps'); m.name='r3_'+name; N=m.node_tree.nodes
    for a,im in {**tex,'DirtSampler':'r3_dirt'}.items():
        N[a].image=bpy.data.images[im]; N[a].texture_properties.embedded=True
        if a!='DiffuseSampler': N[a].image.colorspace_settings.name='Non-Color'
    N['matDiffuseColor'].set_vec3((1,1,1)); NEW[key]=m
dds('r3_paint_d',np.full((16,16,4),255,np.float32))
for k,mx in(('mat_livery_0_634_001',2048),('mat_rim634_001',1024)):
    px,b=livery(k,mx); N=NEW[k].node_tree.nodes; N['DiffuseSampler'].image=bpy.data.images['r3_paint_d']; N['DiffuseSampler2'].image=dds('r3_'+NM[k]+'_l',px,True); sm.set_vehicle_material_paint_layer(NEW[k],1)
    if NM[k]=='body': BL=b>.05
for _ in range(8): BL=BL|np.roll(BL,1,0)|np.roll(BL,-1,0)|np.roll(BL,1,1)|np.roll(BL,-1,1)
dds('r3_body_n',pix(next(g for g in G['materials'] if g['name']=='mat_livery_0_634_001')['normalTexture'],2048,(0,1,2)))
dds('r3_reflector_d',np.full((16,16,4),(120,8,6,255),np.float32))
spare('trim','trim','vehicle_mesh',{'DiffuseSampler':'r3_body_d','BumpSampler':'r3_body_n','SpecSampler':'r3_body_s'})
spare('reflector','reflector','vehicle_mesh',{'DiffuseSampler':'r3_reflector_d','BumpSampler':'r3_gauge_n','SpecSampler':'r3_gauge_s'})
BC=np.array([(i/12,j/12,1-(i+j)/12) for i in range(13) for j in range(13-i)],np.float32)
def hasblue(uv):  # faces (n,3,2) that touch any blue
    h,w=BL.shape; out=np.zeros(len(uv),bool)
    for i in range(0,len(uv),20000): q=np.einsum('pk,nkc->npc',BC,uv[i:i+20000]); out[i:i+20000]=BL[(((1-q[...,1])%1)*h).astype(int)%h,((q[...,0]%1)*w).astype(int)%w].any(1)
    return out
print('materials',len(NEW),round(time.time()-T,1))
# ---- classify islands
def islands(o):
    me=o.data; n=len(me.vertices); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); m=np.array(R@o.matrix_world); co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3]; co[:,2]+=.55; co[:,1]-=.01
    _,inv=np.unique(np.round(co/2e-4).astype(np.int64),axis=0,return_inverse=True); inv=inv.ravel(); e=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',e); e=inv[e.reshape(-1,2)]; lab=np.arange(inv.max()+1)
    while True:
        l=lab.copy(); np.minimum.at(l,e[:,0],lab[e[:,1]]); np.minimum.at(l,e[:,1],lab[e[:,0]]); l=l[l]
        if (l==lab).all(): break
        lab=l
    return co,lab[inv]
def bone(o,mat,lo,hi):
    x0,y0,z0=lo;x1,y1,z1=hi; cy=(y0+y1)/2; cx=(x0+x1)/2; k=NM.get(mat)
    if o in('Object_8','Object_27','Object_31'): return 'wheel_lf'
    if o in('Object_28','Object_29','Object_30','Object_10'): return 'wheel_lr'
    if o=='Object_14': return 'swingarm'
    if k=='cockpit' and z0>=.87 and y1<=.505 and y0>=.27 and z1<1.05: return 'handlebars'
    if y0>=.5 and y1<=.78 and z0>=.2 and z1<=.55 and max(abs(x0),abs(x1))<=.2 and k!='body': return 'forks_l'
    if k in('mech','body') and max(abs(x0),abs(x1))<=.165 and o in('Object_9','Object_16'):
        if y0>=.38 and .2<z0 and .9<z1<1 and y1<.66 and abs(cx)>.08: TUBE.append((lo,hi)); return 'forks_u'
        if y0>=.43 and y1<=.55 and .71<z0 and z1<.79 and x1-x0>.2: return 'forks_u'
        if k=='mech' and y0>=.35 and y1>.6 and z0<.32 and z1>.7: return 'forks_u'
        if y0>=.39 and y1>.5 and z1<=.73 and (y0>=.49 or k=='body'): return 'forks_l'
    if o=='Object_9' and y1<=-.05 and z1<=.56 and z0>=.25 and cy<-.385:
        if x0>=-.116 and x1<=-.084 and y0>-.8 and y1<-.58: return 'wheel_lr'
        return 'swingarm'
    return 'chassis'
def light(k,lo,hi):
    x=(lo[0]+hi[0])/2; y=lo[1]
    if k=='lights': return (1 if x<0 else 2) if y>0 else 9 if hi[0]-lo[0]<.02 else 3  # rear: LED dots brake, shell tail
    if k=='indicator' and abs(x)<.05: return 255  # rear reflector, not a lamp
    if k=='indicator': return {(True,True):5,(False,True):6,(True,False):7,(False,False):8}[(x<0,y>0)]
    return 255
LB={1:'headlight_l',2:'headlight_r',3:'taillight_l',5:'indicator_lf',6:'indicator_rf',7:'indicator_lr',8:'indicator_rr',9:'brakelight_l'}  # the porter finds lamps by bone
parts={}; tally={}; TUBE=[]; TV=[]
for o in objs:
    mat=o.data.materials[0].name.split('.0')[0] if o.data.materials[0].name not in NM else o.data.materials[0].name
    if 'stand' in mat or o.name=='Object_23' or mat not in NM: print('DROP',o.name,mat,len(o.data.polygons)); continue
    if o.name=='Object_11': print('DROP duplicate tint glass',len(o.data.polygons)); continue
    co,vl=islands(o); me=o.data; ids=np.unique(vl); bn={}; li={}
    for i in ids: c=co[vl==i]; lo,hi=c.min(0),c.max(0); li[i]=light(NM[mat],lo,hi); bn[i]=LB.get(li[i]) or bone(o.name,mat,lo,hi)
    if o.name=='Object_9':
        for i in ids:
            if bn[i]=='forks_u' and co[vl==i][:,2].max()>.9: TV.append(co[vl==i])
    lv=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',lv)
    uv=np.zeros((len(lv),2),np.float32); me.uv_layers[0].uv.foreach_get('vector',uv.ravel()) if 0 else None
    b=np.empty(len(lv)*2,np.float32); me.uv_layers[0].uv.foreach_get('vector',b); uv=b.reshape(-1,2)
    uv1=uv
    if NM[mat] in('body','rim') and len(me.uv_layers)>1: b=np.empty(len(lv)*2,np.float32); me.uv_layers[1].uv.foreach_get('vector',b); uv1=b.reshape(-1,2)
    b=np.empty(len(lv)*3,np.float32); me.corner_normals.foreach_get('vector',b); m3=np.array((R@o.matrix_world).to_3x3().normalized()); nr=b.reshape(-1,3)@m3.T
    w=co.copy(); w[:,1]+=.01; w[:,2]-=.55; tri=lv.reshape(-1,3); fb=np.array([bn[vl[t]] for t in tri[:,0]]); fl=np.array([li[vl[t]] for t in tri[:,0]])
    fm=np.full(len(tri),mat,object)
    if NM[mat]=='body': fm[~hasblue(uv.reshape(-1,3,2))]='trim'; print('SPLIT',o.name,'painted',int((fm==mat).sum()),'trim',int((fm=='trim').sum()))
    if NM[mat]=='indicator': fm[fl==255]='reflector'
    for bb,mk in sorted(set(zip(fb,fm))):
        s=(fb==bb)&(fm==mk); parts.setdefault(bb,[]).append((mk,w,tri[s],uv.reshape(-1,3,2)[s],nr.reshape(-1,3,3)[s],fl[s],uv1.reshape(-1,3,2)[s])); tally[bb]=tally.get(bb,0)+int(s.sum())
print('TALLY',tally,sum(tally.values()))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
# ---- skeleton
print('tubes',[(np.round(a,2).tolist(),np.round(b,2).tolist()) for a,b in TUBE]); fk=TV[0]; q=fk[:,1:]-fk[:,1:].mean(0); d=np.linalg.svd(q,full_matrices=False)[2][0]; rake=math.atan(-d[0]/d[1]); print('fork slope rake deg',round(math.degrees(rake),1))
def ctr(b,mat): 
    c=np.concatenate([w[np.unique(t)] for m,w,t,*_ in parts[b] if m==mat]); return V((0,(c[:,1].min()+c[:,1].max())/2,(c[:,2].min()+c[:,2].max())/2))
wf,wr=ctr('wheel_lf','mat_fronttyre001'),ctr('wheel_lr','mat_backtyre001'); print('wheels',wf[:],wr[:])
z=lambda x,y,h:V((x,y+.01,h-.55))
ax=V((0,math.sin(-rake),math.cos(rake))); st=z(0,.425,.93)
TILT={'forks_u','forks_l','handlebars'}
BN=[('chassis',None,V((0,0,0))),('bodyshell','chassis',V((0,0,0))),('forks_u','chassis',st-ax*.18),('handlebars','forks_u',st),('forks_l','forks_u',st-ax*.42),('wheel_lf','forks_l',wf),('swingarm','chassis',z(0,-.22,.42)),('wheel_lr','swingarm',wr),
 ('seat_f','chassis',z(0,-.28,.82)),('seat_r','chassis',z(0,-.58,.99)),('engine','chassis',z(0,.05,.42)),('petroltank','chassis',z(0,.1,.92)),('petrolcap','chassis',z(0,.12,1.01)),('exhaust','chassis',z(.24,-.66,.5)),
 ('headlight_l','chassis',z(-.14,.7,.79)),('headlight_r','chassis',z(.14,.7,.79)),('taillight_l','chassis',z(0,-.87,.95)),('brakelight_l','chassis',z(0,-.80,.95)),('indicator_lf','chassis',z(-.29,.44,.57)),('indicator_rf','chassis',z(.29,.44,.57)),('indicator_lr','chassis',z(-.135,-.97,.81)),('indicator_rr','chassis',z(.135,-.97,.81)),('numberplate','chassis',z(0,-1.04,.67))]
arm=bpy.data.armatures.new(NAME+'.skel'); frag=bh.create_blender_object(ST.FRAGMENT,NAME,arm); vl_=bpy.context.view_layer; vl_.objects.active=frag; frag.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for nme,par,p in BN:
    e=arm.edit_bones.new(nme); e.head=p; r=Matrix.Rotation(rake,3,'X') if nme in TILT else Matrix.Identity(3); e.tail=p+r@V((0,.1,0)); e.align_roll(r@V((0,0,1)))
    if par: e.parent=arm.edit_bones[par]
bpy.ops.object.mode_set(mode='OBJECT')
FL={'RotX','RotY','RotZ','TransX','TransY','TransZ'}
for b in arm.bones:
    if b.name in {'forks_u','handlebars','forks_l','swingarm','wheel_lf','wheel_lr','chassis'}:
        for q in sorted(FL): b.bone_properties.flags.add().name=q
    b.sollumz_use_physics=b.name in('chassis','wheel_lf','wheel_lr')
draw=bh.create_empty_object(ST.DRAWABLE,NAME+'.mesh'); draw.parent=frag
# ---- meshes
def build(bb,rows):
    rest=arm.bones['chassis' if bb=='chassis' else bb].matrix_local.inverted(); Mi=np.array(rest); vs=[];fs=[];uv=[];uw=[];nr=[];lt=[];mi=[];ms=[];off=0
    for m,w,t,u,n,l,u1 in rows:
        k=np.unique(t); mp=np.zeros(len(w),np.int64); mp[k]=np.arange(len(k)); vs.append(w[k]@Mi[:3,:3].T+Mi[:3,3]); fs.append(mp[t]+off); off+=len(k); uv.append(u.reshape(-1,2)); uw.append(u1.reshape(-1,2)); nr.append(n.reshape(-1,3)@Mi[:3,:3].T); lt.append(np.repeat(l,3))
        if m not in ms: ms.append(m)
        mi.append(np.full(len(t),ms.index(m)))
    vs,fs,uv,uw,nr,lt,mi=map(np.concatenate,(vs,fs,uv,uw,nr,lt,mi)); me=bpy.data.meshes.new(bb); me.from_pydata(vs,[],fs.tolist())
    for m in ms: me.materials.append(NEW[m])
    me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(fs),bool))
    for i in(0,1,2): me.uv_layers.new(name=mh.get_uv_map_name(i)).uv.foreach_set('vector',(uw if i==1 else uv).ravel())
    ca=me.color_attributes.new(mh.get_color_attr_name(0),'BYTE_COLOR','CORNER'); cc=np.ones((len(uv),4),np.float32); cc[:,3]=lt/255; ca.data.foreach_set('color_srgb',cc.ravel())
    a=me.attributes.new('nrm','FLOAT_VECTOR','CORNER'); a.data.foreach_set('vector',nr.astype(np.float32).ravel())
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bm.to_mesh(me); bm.free(); return me
def fixn(me):
    a=me.attributes['nrm']; b=np.empty(len(me.loops)*3,np.float32); a.data.foreach_get('vector',b); b=b.reshape(-1,3); b/=np.linalg.norm(b,axis=1,keepdims=True)+1e-9; me.normals_split_custom_set(b.tolist()); me.attributes.remove(me.attributes['nrm'])
from mathutils.kdtree import KDTree
def xfer(src,dst):
    g=lambda c,a,n,t=np.float32:(lambda b:(c.foreach_get(a,b),b)[1])(np.empty(len(c)*n,t)).reshape(-1,n)
    if src.name not in KD:
        sv=g(src.vertices,'co',3); lv=g(src.loops,'vertex_index',1,np.int32)[:,0]; ln=g(src.corner_normals,'vector',3); q=np.unique(np.concatenate([lv[:,None],np.round(ln*8).astype(np.int32)],1),axis=0,return_index=True)[1]; t=KDTree(len(q))
        for i,j in enumerate(q): t.insert(sv[lv[j]],i)
        t.balance(); KD[src.name]=(t,ln[q])
    t,N=KD[src.name]; dv=g(dst.vertices,'co',3); K=16; ix=np.zeros((len(dv),K),np.int64); ds=np.full((len(dv),K),9.,np.float32)
    for i,p in enumerate(dv):
        for j,(_,a,d) in enumerate(t.find_n(p,K)): ix[i,j]=a; ds[i,j]=d
    lv=g(dst.loops,'vertex_index',1,np.int32)[:,0]; fn=np.repeat(g(dst.polygons,'normal',3),3,axis=0); c=N[ix[lv]]; dot=np.einsum('nki,ni->nk',c,fn); sc=dot-ds[lv]*40; sc[dot<.35]=-99; b=sc.argmax(1); r=c[np.arange(len(lv)),b]; bad=sc.max(1)<-50; r[bad]=fn[bad]
    dst.normals_split_custom_set(r.tolist()); print('  normals',dst.name,'fallback %.1f%%'%(100*bad.mean()))
def skin(m):
    bm=bmesh.new(); bm.from_mesh(m); y=bm.verts.layers.deform.verify()
    for v in bm.verts: v[y][0]=1.0
    bm.to_mesh(m); bm.free()
KD={}
RT={LL.HIGH:.5,LL.MEDIUM:.18,LL.LOW:.05}
for bb,rows in parts.items():
    me=build(bb,rows); full=me.copy(); fixn(full); so=bpy.data.objects.new('src',full); bpy.context.collection.objects.link(so); so.matrix_world=Matrix(); full.name=f'{NAME}.{bb}.very_high'; o=bpy.data.objects.new('tmp',me); bpy.context.collection.objects.link(o); made={LL.VERYHIGH:full}
    for l,r in RT.items():
        q=o.modifiers.new('d','DECIMATE'); q.ratio=max(r,.25) if bb in LB.values() else r; q.use_collapse_triangulate=True; vl_.update(); x=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get()); x.name=f'{NAME}.{bb}.{l.name.lower()}'; made[l]=x; o.modifiers.clear(); xfer(full,x); [x.attributes.remove(x.attributes[k]) for k in ['nrm'] if k in x.attributes]
    bpy.data.objects.remove(so); bpy.data.objects.remove(o); assert all(len(x.polygons) for x in made.values()),bb
    o=bh.create_blender_object(ST.DRAWABLE_MODEL,f'{bb}.model',made[LL.HIGH]); o.parent=draw
    if bb=='chassis':
        for x in made.values(): skin(x)
        o.vertex_groups.new(name='chassis')
    L=o.sz_lods; L.active_lod_level=LL.HIGH
    for l,x in made.items(): L.get_lod(l).mesh=x
    bh.add_armature_modifier(o,frag) if bb=='chassis' else bh.add_child_of_bone_constraint(o,frag,bb)
    o.sollumz_is_physics_child_mesh=bb.startswith('wheel_'); print('MESH',bb,{l.name:len(x.polygons) for l,x in made.items()})
# ---- collision
col=bh.create_empty_object(ST.BOUND_COMPOSITE,NAME+'.col'); col.parent=frag; ci=lambda n:next(i for i,m in enumerate(cm.collisionmats) if m.name==n)
mb=I('tools.meshhelper'); sz=I('ybn.properties')
def bound(t,nme,b,mass,c,mk,mat):
    me=bpy.data.meshes.new(nme); mk(me); o=bh.create_blender_object(t,nme,me); me.materials.append(cm.create_collision_material_from_index(ci(mat))); o.parent=col; o.location=c; o.child_properties.mass=mass; bh.add_child_of_bone_constraint(o,frag,b)
    for f in('map_vehicle','vehicle_not_bvh','vehicle_bvh'): 
        if hasattr(o.composite_flags1,f) and f!='map_vehicle': setattr(o.composite_flags1,f,True)
    for f in('unknown','map_weapon','map_dynamic','map_animal','map_cover','map_vehicle','vehicle_not_bvh','vehicle_bvh','ped','ragdoll','animal','object','plant','projectile','explosion'):
        if hasattr(o.composite_flags2,f): setattr(o.composite_flags2,f,True)
bound(ST.BOUND_BOX,'chassis.col','chassis',10,(0,-.05,.05),lambda m:mb.create_box(m,1,Matrix.Diagonal((.42,1.5,.62))),'CAR_METAL')
# three convex hulls that follow the bike (the porter shapes its collision from these, not from the box)
def hull(m,pts):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); d=np.array([v.co[:] for v in bm.verts]); bm.free()
    bm=bmesh.new(); [bm.verts.new(p) for p in pts[np.unique((pts@d.T).argmax(0))]]; h=bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bmesh.ops.triangulate(bm,faces=bm.faces); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(m); bm.free()
hp=np.concatenate([w[np.unique(t)] for m,w,t,*_ in parts['chassis'] if m not in('mat_mirrorview','reflector')]); hp=hp[~((np.abs(hp[:,0])>.17)&(hp[:,2]>.36)) & ~((hp[:,1]<-.8)&(hp[:,2]<.34))]
for nme,a,b_,mass in(('front',.2,9,45),('middle',-.32,.24,75),('rear',-9,-.28,30)):
    q=hp[(hp[:,1]>=a)&(hp[:,1]<=b_)]; c=(q.min(0)+q.max(0))/2; bound(ST.BOUND_GEOMETRY,f'chassis_{nme}.col','chassis',mass,V(c),lambda m:hull(m,q-c),'CAR_METAL'); print('HULL',nme,len(bpy.data.objects[f'chassis_{nme}.col'].data.polygons),q.min(0).round(2),q.max(0).round(2))
for b,r,wd in(('wheel_lf',.30,.11),('wheel_lr',.315,.15)): bound(ST.BOUND_DISC,b+'.col',b,12,(0,0,0),lambda m:mb.create_disc(m,r,wd),'RUBBER')
bpy.ops.wm.save_as_mainfile(filepath=D+'r3_rigged.blend'); print('SAVED',round(time.time()-T,1))
