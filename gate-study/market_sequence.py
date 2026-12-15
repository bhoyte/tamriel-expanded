"""Open the saved market, check cameras and create a 24 fps Sequencer cut."""
import unreal as u
import json
from pathlib import Path

out=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent/"out"
world=u.EditorLoadingAndSavingUtils.load_map("/Game/Gate/Market")
actors={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
u.log("GATE_ACTORS "+str(list(actors)))
gate=actors["Market blockout"].static_mesh_component
assert gate.static_mesh and gate.static_mesh.get_name()=="Gate"
assert gate.get_material(0).get_name()=="M_Paint"
assert u.MaterialEditingLibrary.get_material_property_input_node(gate.get_material(0),u.MaterialProperty.MP_BASE_COLOR)
cams=[]
refs=json.loads((out/"cameras.json").read_text())
for ref in refs:
    cam=actors["Frame %03d"%ref["frame"]]
    pos=cam.get_actor_location()
    x,y,z=ref["xyz"]
    assert max(abs(pos.x-100*x),abs(pos.y+100*y),abs(pos.z-100*z))<0.01
    assert abs(cam.get_component_by_class(u.CameraComponent).field_of_view-ref["fov"])<0.01
    cams.append(cam)
u.log("MARKET_VERIFIED")
path="/Game/Gate/LS_Approach"
if not u.EditorAssetLibrary.does_asset_exist(path):
    seq=u.AssetToolsHelpers.get_asset_tools().create_asset("LS_Approach","/Game/Gate",u.LevelSequence,u.LevelSequenceFactoryNew())
    seq.set_display_rate(u.FrameRate(24,1))
    seq.set_playback_start(0)
    seq.set_playback_end(720)
    cuts=seq.add_track(u.MovieSceneCameraCutTrack)
    for j in (0,2,4):
        start=refs[j]["frame"]-1
        end=refs[j+1]["frame"]
        binding=seq.add_possessable(cams[j])
        transform=binding.add_track(u.MovieScene3DTransformTrack).add_section()
        transform.set_range(start,end)
        channels=transform.get_all_channels()
        for i,frame in [(j,start),(j+1,end-1)]:
            p=cams[i].get_actor_location()
            r=cams[i].get_actor_rotation()
            for ch,value in zip(channels,[p.x,p.y,p.z,r.roll,r.pitch,r.yaw,1,1,1]):
                ch.add_key(u.FrameNumber(frame),float(value),interpolation=u.MovieSceneKeyInterpolation.LINEAR)
        cut=cuts.add_section()
        cut.set_range(start,end)
        bid=u.MovieSceneObjectBindingID()
        bid.set_editor_property("guid",binding.get_id())
        cut.set_camera_binding_id(bid)
    assert u.EditorAssetLibrary.save_loaded_asset(seq)
else:
    seq=u.EditorAssetLibrary.load_asset(path)
assert len(seq.get_bindings())==3
assert seq.get_playback_end()==720
assert len(seq.find_tracks_by_type(u.MovieSceneCameraCutTrack)[0].get_sections())==3
u.log("SEQUENCE_READY")
