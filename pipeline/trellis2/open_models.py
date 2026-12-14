# Lets TRELLIS.2 start without the two gated Hugging Face repos named in its pipeline.json:
#  - DINOv3 ViT-L/16 image encoder (facebook/..., gated by Meta) -> the same weights as published openly by timm
#  - background removal RMBG-2.0 (briaai, gated, non-commercial)  -> ZhengPeng7/BiRefNet (MIT), which the class already supports
# Import this module BEFORE calling Trellis2ImageTo3DPipeline.from_pretrained.
import torch, torch.nn.functional as F, timm
from torchvision import transforms
from trellis2.modules import image_feature_extractor as ife
from trellis2.pipelines import rembg

_Base = ife.DinoV3FeatureExtractor

class TimmDinoV3FeatureExtractor(_Base):
    def __init__(self, model_name: str, image_size=512):
        self.model_name = 'timm/vit_large_patch16_dinov3_qkvb.lvd1689m'
        self.model = timm.create_model('vit_large_patch16_dinov3_qkvb.lvd1689m', pretrained=True, num_classes=0)
        self.model.eval()
        self.image_size = image_size
        self.transform = transforms.Compose([transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])])

    def extract_features(self, image: torch.Tensor) -> torch.Tensor:
        m = self.model
        image = image.to(next(m.parameters()).dtype)
        x = m.patch_embed(image)
        x, rope = m._pos_embed(x)
        x = m.norm_pre(x)
        for blk in m.blocks:
            x = blk(x, rope=rope)
        return F.layer_norm(x, x.shape[-1:])          # same parameter-free norm TRELLIS.2 applies to the HF model's tokens

ife.DinoV3FeatureExtractor = TimmDinoV3FeatureExtractor

_BiRefNet = rembg.BiRefNet
class OpenBiRefNet(_BiRefNet):
    def __init__(self, model_name: str = 'ZhengPeng7/BiRefNet'):
        super().__init__(model_name='ZhengPeng7/BiRefNet')
        self.model.float()                      # the open weights load as half precision; the pipeline feeds float32
rembg.BiRefNet = OpenBiRefNet
