import bpy,os
D="C:/Users/GrayFox/Desktop/Personal Projects/yamaha-r3-model/r3_mod/"
bpy.ops.wm.open_mainfile(filepath=D+'r3_rigged.blend')
print('EXPORT',bpy.ops.sollumz.export_assets(directory=D+'export_yft/',direct_export=True,use_custom_settings=True,target_formats={'NATIVE'},target_versions={'GEN8'},limit_to_selected=False,export_ytyps=False,export_ymaps=False,export_ytds=False))
