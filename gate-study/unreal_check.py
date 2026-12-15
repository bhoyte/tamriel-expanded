"""Verify the saved GateStudy map and sequence with the installed UE 5.9 commandlet."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
project = root/"Unreal/GateStudy.uproject"
editor = Path.home()/"Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
out = root/"out"


def commandlet(script, marker):
    log = out/(script+".log")
    subprocess.run([str(editor),str(project),"-run=pythonscript",f"-script={root/(script+'.py')}",
                    "-NullRHI","-unattended","-nosplash","-NoSound","-NoP4","-NoShaderCompile",
                    "-NoCrashDialog","-NoZenAutoLaunch","-DDC=GateLocal","-DDC-ForceMemoryCache",
                    "-multiprocess","-NoTurnkey","-NoAutoSDK","-NoCompile","-NoAnalytics","-NoLiveCoding",
                    "-NoCompileUAT",f"-UserDir={project.parent/'Saved/CmdUser'}",
                    "-NoAssetRegistryCache",f"-abslog={log}"],cwd=root,timeout=300,check=True)
    if marker not in log.read_text(encoding="utf-8",errors="replace"):
        raise SystemExit("Check "+str(log))


if __name__=="__main__":
    out.mkdir(exist_ok=True)
    if not (out/"cameras.json").exists():
        raise SystemExit("Run export_gate.py in Blender first.")
    if not (project.parent/"Content/Gate/Market.umap").exists():
        if not (out/"Gate.fbx").exists():
            raise SystemExit("Missing Gate.fbx. Run export_gate.py in Blender.")
        commandlet("build_market","MARKET_BUILT")
    commandlet("market_sequence","SEQUENCE_READY")
    print("Verified Unreal market and camera sequence.")
