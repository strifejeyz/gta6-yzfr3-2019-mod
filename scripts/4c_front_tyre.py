# After OpenSix's vehicle-port has built the pack. Run with Blender's python:  python scripts\4c_front_tyre.py
# The game fits a tyre of its own on every wheel, sized by the bike's record: double's front one is 31 cm in radius
# and went through the R3's mudguard. The pack's WheelSizes set it when the bike is installed (on double
# too, in the mods copy, as OpenSix shows the R3 on it as well); the wheel's collision disc in each body gets the same size.
import json,os,shutil,struct,subprocess,zipfile
RADIUS,WIDTH,STOCK=.29,.10,.31          # metres; the width is double's own, STOCK its tyre's radius
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); PACK=R+'/r3_mod/port/yzfr3.o6veh'; W=R+'/r3_mod/port/tyre'; os.makedirs(W,exist_ok=True)
CORE=R+'/tools/opensix-cli-0.9.1/OpenSix.Core.dll'; exe=W+'/WheelDisc.exe'
subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','-nologo','-r:System.Core.dll','-out:'+exe.replace('/','\\'),(R+'/scripts/wheel_disc.cs').replace('/','\\')],check=True,stdin=subprocess.DEVNULL)
open(W+'/WheelDisc.runtimeconfig.json','w').write('{"runtimeOptions":{"tfm":"net10.0","framework":{"name":"Microsoft.NETCore.App","version":"10.0.0"}}}')
with zipfile.ZipFile(PACK) as z: files={i.filename:z.read(i) for i in z.infolist()}
m=json.loads(files['manifest.json']); keys={k.lower():k for k in m}; print('size keys in the manifest:',{k:m[k] for k in m if k.lower() in('size','wheelsizes')})
for e in m['entries']:
    f=W+'/'+e['file']; open(f,'wb').write(files[e['file']])
    subprocess.run(['dotnet',exe,CORE,f,str(e['flags']),str(e['kind']),'wheel_lf',str(RADIUS),str(WIDTH),f+'.new'],check=True,stdin=subprocess.DEVNULL)
    a,b=files[e['file']],open(f+'.new','rb').read(); assert len(a)==len(b)
    at=[i for i in range(0,len(a)-3,4) if a[i:i+4]!=b[i:i+4]] if a!=b else []
    # double has a second, smaller piece in the wheel (15 cm): only the tyre's own disc changes, the rest goes back.
    f4=lambda d,i:struct.unpack_from('<f',d,i)[0]; tyre=False; b=bytearray(b)
    for i in at:
        if abs(abs(f4(b,i))-RADIUS)<1e-4: tyre=abs(abs(f4(a,i))-STOCK)<1e-3
        if not tyre: b[i:i+4]=a[i:i+4]
    b=bytes(b); at=[i for i in at if a[i:i+4]!=b[i:i+4]]; assert at,'the tyre disc was not found'
    print(e['file'],'numbers changed:',len(at),[(round(struct.unpack_from('<f',a,i)[0],4),round(struct.unpack_from('<f',b,i)[0],4)) for i in at])
    assert len(at)<=16,'more than one wheel disc changed'; files[e['file']]=b
m[keys.get('wheelsizes','wheelSizes')]={'wheel_lf':[RADIUS,WIDTH]}; files['manifest.json']=json.dumps(m,indent=2).encode()
shutil.copy2(PACK,W+'/yzfr3.before.o6veh')
with zipfile.ZipFile(PACK+'.new','w',zipfile.ZIP_DEFLATED) as z: [z.writestr(k,v) for k,v in files.items()]
os.replace(PACK+'.new',PACK); print('front tyre',RADIUS,'m radius')
