"""Run in UE's Python console with the separate Plains review map open."""

import unreal as u

# Snow amount, sun elevation and intensity for look development.
PRESETS = {
    "spring": (0.17, 39, 5.1),
    "summer": (0.0, 53, 6.0),
    "autumn": (0.04, 30, 4.5),
    "winter": (0.91, 19, 3.6),
}


def set_season(name):
    snow, elevation, strength = PRESETS[name.lower()]
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith("/Game/WR_Plains/"):
        raise ValueError("Open the Plains review first")
    system = u.get_editor_subsystem(u.EditorActorSubsystem)
    (sun,) = [
        a
        for a in system.get_all_level_actors()
        if a.get_actor_label() == "Afternoon | Plains"
    ]
    mpc = u.load_asset("/Game/Frostscape/WorldSettings/MPC_Season")
    u.MaterialLibrary.set_scalar_parameter_value(world, mpc, "WinterAmount", snow)
    result = u.MaterialLibrary.get_scalar_parameter_value(world, mpc, "WinterAmount")
    if abs(result - snow) > 0.001:
        raise ValueError("WinterAmount did not update")
    sun.set_actor_rotation(u.Rotator(pitch=-elevation, yaw=152), False)
    sun.light_component.set_intensity(strength)
    u.log("Plains | " + name)


if __name__ == "__main__":
    set_season("winter")
