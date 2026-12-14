# Same generation as 02_run.py (same seed), then large close-up stills for judging the surface.
# Usage (from the TRELLIS.2 folder): PYTHONPATH=$PWD python 03_views.py <image> <out_dir> [512|1024|1536] [seed]
import os, sys, time
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
import cv2, torch, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.environ.get('HAB_OPEN_MODELS', '1') == '1':
    import open_models
from trellis2.pipelines import Trellis2ImageTo3DPipeline
from trellis2.utils import render_utils
from trellis2.renderers import EnvMap

img_path, out = sys.argv[1], sys.argv[2]
res = sys.argv[3] if len(sys.argv) > 3 else '1536'
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 42
os.makedirs(out, exist_ok=True)
def env(name):
    return EnvMap(torch.tensor(cv2.cvtColor(cv2.imread(f'assets/hdri/{name}.exr', cv2.IMREAD_UNCHANGED), cv2.COLOR_BGR2RGB), dtype=torch.float32, device='cuda'))
pipe = Trellis2ImageTo3DPipeline.from_pretrained('microsoft/TRELLIS.2-4B'); pipe.cuda()
image = Image.open(img_path)
pre = pipe.preprocess_image(image); pre.save(os.path.join(out, 'input_preprocessed.png'))
t = time.time()
mesh = pipe.run(image, seed=seed, pipeline_type={'512': '512', '1024': '1024_cascade', '1536': '1536_cascade'}[res])[0]
print('generated in', round(time.time() - t), 's', tuple(mesh.vertices.shape), flush=True)
mesh.simplify(16777216)
# name: (yaw, pitch, r)   yaw as in render_video (pi/2 = first frame)
views = {'a_front34': (np.pi / 2 - 0.75, 0.38, 1.45), 'b_front': (np.pi / 2, 0.22, 1.45), 'c_side': (0.0, 0.25, 1.45),
         'd_back34': (-np.pi / 2 - 0.7, 0.4, 1.45), 'e_top': (np.pi / 2 - 0.4, 1.05, 1.5), 'f_close': (np.pi / 2 - 0.9, 0.35, 0.95)}
names = list(views)
ex, intr = render_utils.yaw_pitch_r_fov_to_extrinsics_intrinsics([views[n][0] for n in names], [views[n][1] for n in names], [views[n][2] for n in names], 40)
for envname in ('interior', 'forest'):
    r = render_utils.render_frames(mesh, ex, intr, {'resolution': 1536, 'bg_color': (1, 1, 1)}, envmap=env(envname))
    print('keys', list(r.keys()), flush=True)
    for i, n in enumerate(names):
        Image.fromarray(r['shaded'][i]).save(os.path.join(out, f'{n}_{envname}.jpg'), quality=93)
        if envname == 'interior':
            Image.fromarray(r['base_color'][i]).save(os.path.join(out, f'{n}_basecolor.jpg'), quality=93)
            Image.fromarray(r['normal'][i]).save(os.path.join(out, f'{n}_normal.jpg'), quality=93)
print('VIEWS DONE', flush=True)
