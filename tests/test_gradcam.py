import pytest
torch = pytest.importorskip("torch")
from backend.services import gradcam as gc, model_manager as mm

@pytest.mark.parametrize("arch", ["resnet50", "vgg16"])
def test_cam_shape_and_range(arch):
    m = mm.build_arch(arch, 4).eval(); cam = gc.grad_cam(m, arch, torch.randn(1, 3, 224, 224), 1)
    assert cam.shape == (224, 224) and 0 <= cam.min() and cam.max() <= 1
def test_vit_not_supported():
    with pytest.raises(NotImplementedError): gc.target_layer(None, "vit_b_16")
