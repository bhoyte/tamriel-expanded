"""Create an independent shot workfile. Refuse to overwrite any existing work."""
import sys,json,subprocess,re,os
from pathlib import Path

root=Path(__file__).resolve().parents[1]
here=root/'pipeline/set'
base=here/'Whiterun-Set.blend'


def prepare(plan,slug,tiles=()):
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,59}',slug):
        raise ValueError('Use a short shot name with letters, digits, dashes and underscores.')
    target=here/'work'/('WR-'+slug)
    if target.exists():
        raise FileExistsError(target)
    raw=subprocess.check_output(['node',root/'tools/set_plan.js',plan,'--packet'])
    packet=json.loads(raw)
    if not packet['plan']['cameras']:
        raise ValueError('Add a camera first.')
    config=json.loads((root/'production/whiterun.json').read_text(encoding='utf8'))
    street=config.get('street')
    inventory=[]
    if street:
        book=json.loads((root/street['index']).read_text(encoding='utf8'))
        populated={r['tile'] for r in book['objects']} - {'Fringe'}
        if not set(tiles)<=populated:
            raise ValueError('No editable street layer in '+str(sorted(set(tiles)-populated)))
        scope=set(tiles)|{r['id'] for r in packet['rows'].values() if r['need']>=2}
        inventory=[r for r in book['objects'] if r['tile'] in scope]
        if packet['plan']['id']=='streets':
            packet['brief']+='\n## Review cameras\n\nFrames 1 to 12 follow the architecture review lenses in this order. '+', '.join(street['cameras'])+'. The original survey cameras follow. Coverage counts apply to the survey cameras only.\n'
        packet['brief']+='\n## Local street inventory\n\n'+str(len(inventory))+' objects in street.json. '
        packet['brief']+=('Editable street tiles include '+', '.join(tiles)+'.' if tiles else 'Street scenery remains linked.')+'\n'
    elif tiles:
        raise ValueError('Missing shared street library')
    assert base.is_file()
    target.mkdir(parents=True,exist_ok=False)
    if street:
        (target/'street.json').write_text(json.dumps(dict(source=street['revision'],editable=list(tiles),objects=inventory),indent=2))
    (target/'plan.json').write_text(json.dumps(packet['plan'],indent=2,ensure_ascii=False),encoding='utf8')
    (target/'brief.md').write_text(packet['brief'],encoding='utf8')
    (target/'scope.json').write_text(json.dumps(packet['rows'],indent=2,ensure_ascii=False),encoding='utf8')
    app=os.getenv('WHITERUN_BLENDER',r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
    subprocess.run([app,'-b','--factory-startup','--disable-autoexec',base,'--python-exit-code','1','-P',Path(__file__),'--',target],check=True)


def inside(target):
    import bpy
    work=target/(target.name+'.blend')
    if work.exists():raise FileExistsError(work)
    s=bpy.context.scene
    config=json.loads((root/'production/whiterun.json').read_text(encoding='utf8'))
    # Share the aerial draft. Review credit still requires per-tile evidence.
    shared=bpy.data.collections['04 | Shared skyline and routes']
    for entry in config['shared_layers']:
        path=(root/entry['path']).resolve()
        if not path.is_relative_to(here.resolve()) or path.suffix!='.blend' or not path.is_file():
            raise ValueError('Expected a local set library')
        with bpy.data.libraries.load(str(path),link=True,relative=False) as (src,dst):
            assert entry['collection'] in src.collections
            dst.collections=[entry['collection']]
            if entry.get('world'):
                dst.worlds=[entry['world']]
                dst.objects=[entry['sun']]
        shared.children.link(dst.collections[0])
        if entry.get('world'):
            s.world=dst.worlds[0]
            shared.objects.link(dst.objects[0])
            s.render.engine='CYCLES'
            s.cycles.samples=16
            s.view_settings.view_transform='AgX'
            s.view_settings.look='AgX - Medium High Contrast'
            s.view_settings.exposure=entry.get('exposure',.05)
            s.cycles.diffuse_bounces=2
            s.cycles.max_bounces=5
            for camera in bpy.data.cameras:
                if not camera.library:camera.clip_end=10000
        if entry.get('replaces_reference'):
            s.view_layers[0].layer_collection.children['Reference '+config['revision']].exclude=True
    plan=json.loads((target/'plan.json').read_text(encoding='utf8'))
    rows=json.loads((target/'scope.json').read_text(encoding='utf8'))
    assigned=set()
    for c in bpy.data.collections:
        if c.library or 'tile' not in c:continue
        key=c['tile']
        assigned.add(key)
        row=rows[key]
        c.color_tag=['NONE','COLOR_05','COLOR_03','COLOR_01'][row['need']]
        c['requested']=['Outside','Skyline','Frontage','Close'][row['need']]
        c['reason']=' / '.join(row['why'])
    assert assigned==set(rows) and config['revision']==plan['revision']
    editable=[]
    if (target/'street.json').is_file():
        street=json.loads((target/'street.json').read_text())
        assert street['source']==config['street']['revision']
        editable=street['editable']
        # Localise only the street additions. The terrain, landmarks outside the cut and routes remain linked.
        from mathutils import Vector,Matrix
        for key in editable:
            branch=s.view_layers[0].layer_collection.children[shared.name].children[config['shared_layers'][0]['collection']].children['09 | Streets and service courts'].children[key+' | Street set']
            local=next(c for c in bpy.data.collections if not c.library and c.get('tile')==key)
            for linked in list(branch.collection.objects):
                assert linked.type=='MESH' and linked.get('street_tile')==key
                obj=linked.copy()
                obj.data=linked.data.copy()
                obj['source_object']=linked.name
                pivot=sum((Vector(x) for x in linked.bound_box),Vector())/8
                obj.data.transform(Matrix.Translation(-pivot))
                obj.matrix_world=linked.matrix_world @ Matrix.Translation(pivot)
                local.objects.link(obj)
            branch.exclude=True
    for m in list(s.timeline_markers):s.timeline_markers.remove(m)
    extra=[]
    if plan['id']=='streets':
        extra=config['street']['cameras']
        path=(root/config['shared_layers'][0]['path']).resolve()
        with bpy.data.libraries.load(str(path),link=True,relative=False) as (src,dst):
            assert set(extra)<=set(src.objects)
            dst.objects=extra.copy()
        for source in dst.objects:
            local=source.copy()
            local.data=source.data.copy()
            local.name='Street lens '+source.name
            bpy.data.collections['01 | Camera bookmarks'].objects.link(local)
            marker=s.timeline_markers.new(source.name,frame=1+extra.index(source.name))
            marker.camera=local
    s.frame_end=len(plan['cameras'])+len(extra)
    for i,code in enumerate(plan['cameras'],1):
        m=s.timeline_markers.new(code,frame=i+len(extra))
        m.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(code+' |'))
    s.frame_set(1)
    s.camera=next(m.camera for m in s.timeline_markers if m.frame==1)
    text=bpy.data.texts.new('EPISODE BRIEF')
    text.write((target/'brief.md').read_text(encoding='utf8'))
    s['Guide']='See EPISODE BRIEF. Frames select cameras. Red collections need close work, yellow frontage, blue skyline.'
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(work),relative_remap=True,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(work))
    s=bpy.context.scene
    assert [m.name for m in sorted(s.timeline_markers,key=lambda m:m.frame)]==extra+plan['cameras']
    assert len(bpy.data.collections['Reference '+plan['revision']].objects)==121
    for entry in config['shared_layers']:
        assert entry['collection'] in bpy.data.collections['04 | Shared skyline and routes'].children
        if entry.get('replaces_reference'):
            assert s.view_layers[0].layer_collection.children['Reference '+plan['revision']].exclude
        if entry.get('world'):
            assert s.world.name==entry['world'] and s.objects[entry['sun']].visible_get()
    assert all(Path(bpy.path.abspath(lib.filepath)).is_file() for lib in bpy.data.libraries)
    for key in editable:
        visible=[o for o in s.objects if o.get('street_tile')==key and o.visible_get()]
        assert all(not o.library and not o.data.library for o in visible)
        assert sorted(o['source_object'] for o in visible)==sorted(o['object'] for o in street['objects'] if o['tile']==key)
        print('Verified editable tile',key,len(visible))
    print('Verified workfile',work)


if __name__=='__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        inside(Path(sys.argv[-1]))
    elif len(sys.argv)>=5 and sys.argv[3]=='--street':
        prepare(sys.argv[1],sys.argv[2],list(dict.fromkeys(sys.argv[4:])))
    elif len(sys.argv)==3:
        prepare(*sys.argv[1:])
    else:
        raise SystemExit('python tools/set_copy.py <preset or plan.json> <new-name> [--street G08 H08]')
