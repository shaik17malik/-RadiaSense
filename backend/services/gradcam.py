"""Gradient-weighted Class Activation Mapping (Selvaraju et al.) for CNNs (ResNet50, VGG16)."""
import numpy as np
from PIL import Image


def target_layer(model, arch: str):
    if arch == "resnet50":
        return model.layer4[-1]
    if arch == "vgg16":
        return model.features[28]          # last conv layer
    raise NotImplementedError("Grad-CAM here supports CNNs only; ViT needs attention rollout (not implemented).")


def grad_cam(model, arch: str, x, class_idx: int) -> np.ndarray:
    """x: torch tensor 1x3xHxW. Returns float array in [0,1], shape HxW."""
    import torch
    for mod in model.modules():            # in-place ReLU breaks backward hooks (VGG16)
        if isinstance(mod, torch.nn.ReLU):
            mod.inplace = False
    layer, store = target_layer(model, arch), {}
    h1 = layer.register_forward_hook(lambda m, i, o: store.__setitem__("a", o))
    h2 = layer.register_full_backward_hook(lambda m, gi, go: store.__setitem__("g", go[0]))
    try:
        model.zero_grad()
        with torch.enable_grad():
            x = x.clone().requires_grad_(True)
            out = model(x)
            out[0, class_idx].backward()
        w = store["g"].mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((w * store["a"]).sum(1, keepdim=True))
        cam = torch.nn.functional.interpolate(cam, size=x.shape[-2:], mode="bilinear", align_corners=False)[0, 0]
        cam = cam.detach().numpy()
    finally:
        h1.remove(); h2.remove()
    cam -= cam.min()
    return cam / cam.max() if cam.max() > 0 else cam


def _jet(v: np.ndarray) -> np.ndarray:
    r = np.clip(1.5 - np.abs(4 * v - 3), 0, 1); g = np.clip(1.5 - np.abs(4 * v - 2), 0, 1); b = np.clip(1.5 - np.abs(4 * v - 1), 0, 1)
    return (np.stack([r, g, b], -1) * 255).astype(np.uint8)


def colorize(cam: np.ndarray) -> Image.Image:
    return Image.fromarray(_jet(cam), "RGB")


def overlay(gray: np.ndarray, cam: np.ndarray, alpha: float = 0.45) -> Image.Image:
    base = np.stack([gray] * 3, -1).astype(np.float32)
    out = (1 - alpha) * base + alpha * _jet(cam).astype(np.float32)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")
