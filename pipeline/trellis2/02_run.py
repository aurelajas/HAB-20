# Image -> 3D with TRELLIS.2, then turntable stills for judging and a GLB.
# Usage (from the TRELLIS.2 folder): PYTHONPATH=$PWD python 02_run.py <image> <out_dir> [resolution: 512|1024|1536] [seed]
# Needs opencv-python-headless 4.x (5.x could not read the .exr light maps) and flash-attn installed with --no-build-isolation.
import os, sys, time, json
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
import cv2, imageio, torch, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.environ.get('HAB_OPEN_MODELS', '1') == '1':
    import open_models            # open copies of the two gated helper models
from trellis2.pipelines import Trellis2ImageTo3DPipeline
from trellis2.utils import render_utils
from trellis2.renderers import EnvMap
import o_voxel

img_path, out = sys.argv[1], sys.argv[2]
res = sys.argv[3] if len(sys.argv) > 3 else '1024'
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 42
os.makedirs(out, exist_ok=True)
t0 = time.time()
envmap = EnvMap(torch.tensor(cv2.cvtColor(cv2.imread('assets/hdri/' + os.environ.get('HAB_ENV', 'studio') + '.exr', cv2.IMREAD_UNCHANGED), cv2.COLOR_BGR2RGB), dtype=torch.float32, device='cuda'))
pipe = Trellis2ImageTo3DPipeline.from_pretrained('microsoft/TRELLIS.2-4B'); pipe.cuda()
print('loaded in', round(time.time() - t0), 's', flush=True)
image = Image.open(img_path)
import inspect
sig = inspect.signature(pipe.run); print('run signature:', sig, flush=True)
kw = {}
if 'seed' in sig.parameters: kw['seed'] = seed
if 'pipeline_type' in sig.parameters:
    kw['pipeline_type'] = {'512': '512', '1024': '1024_cascade', '1536': '1536_cascade'}[res]
t1 = time.time()
mesh = pipe.run(image, **kw)[0]
print('generated in', round(time.time() - t1), 's; verts', tuple(mesh.vertices.shape), 'faces', tuple(mesh.faces.shape), 'peak GB', round(torch.cuda.max_memory_allocated() / 2**30, 1), flush=True)
mesh.simplify(16777216)
frames = render_utils.make_pbr_vis_frames(render_utils.render_video(mesh, envmap=envmap))
imageio.mimsave(os.path.join(out, 'turn.mp4'), frames, fps=15)
n = len(frames)
for k, i in enumerate([0, n // 8, n // 4, 3 * n // 8, n // 2, 5 * n // 8, 3 * n // 4, 7 * n // 8]):
    Image.fromarray(frames[i]).save(os.path.join(out, f'view_{k}.jpg'), quality=92)
print('rendered', n, 'frames', frames[0].shape, flush=True)
glb = o_voxel.postprocess.to_glb(vertices=mesh.vertices, faces=mesh.faces, attr_volume=mesh.attrs, coords=mesh.coords, attr_layout=mesh.layout,
    voxel_size=mesh.voxel_size, aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]], decimation_target=1000000, texture_size=4096,
    remesh=True, remesh_band=1, remesh_project=0, verbose=True)
glb.export(os.path.join(out, 'model.glb'), extension_webp=True)
json.dump({'res': res, 'seed': seed, 'secs': round(time.time() - t0), 'glb_mb': round(os.path.getsize(os.path.join(out, 'model.glb')) / 2**20, 1)}, open(os.path.join(out, 'done.json'), 'w'))
print('DONE', flush=True)
