"""Private SSE mesh measurements. Run through market_survey.py with Blender's Python."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import json
import gc
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'pipeline/modtools'
sys.path[:0]=[str(TOOLS/'libs'),str(TOOLS/'io_scene_nifly')]
from sse_bsa import BSAArchive
from pyn.pynifly import NifFile


from height_grid import raster


def model(file,rec,only=None):
    nif=NifFile(file)
    assert nif.game=='SKYRIMSE' and nif.shapes
    for shape in nif.shapes:
        if only and not shape.name.startswith(only):continue
        if not len(shape.tris):continue
        # Compose local transforms along the actual parent chain, independent of names.
        vertices=np.array(shape.verts,dtype=float)
        node=shape
        # REFR supplies the root transform. Stacking the NIF root can apply yaw twice.
        while node.parent is not None:
            xf=node.transform
            vertices=vertices@np.array(xf.rotation).T*xf.scale+np.array(xf.translation)
            node=node.parent
        world=vertices@np.array(rec['matrix']).T+rec['pivot']
        yield world[np.asarray(shape.tris,dtype=int)]


def run():
    job=json.load(sys.stdin)
    archives={}
    for path in sorted(Path(job['data']).glob('Skyrim - Meshes*.bsa')):
        archive=BSAArchive(path)
        for key in archive.files:
            archives[key.as_posix().lower()]=(archive,key)
    result={}
    with TemporaryDirectory(dir=TOOLS,prefix='measure-') as tmp:
        for i,rec in enumerate(job['records']):
            archive,key=archives[rec['model']]
            path=Path(tmp)/f'part-{i}.nif'
            path.write_bytes(archive.get_file_stream(key).read())
            height=np.full(job['shape'],np.nan,dtype=np.float32)
            for tris in model(path,rec):
                raster(height,tris,job['origin'],job['step'])
            gc.collect()
            path.unlink()
            result[rec['id']]=height
    np.savez_compressed(ROOT/'pipeline/urban/market-samples.npz',**result)


if __name__=='__main__':
    run()
