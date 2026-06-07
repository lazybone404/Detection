

import torch
import numpy as np
import cv2

def generate_gradcam_heatmap(model, image_tensor, target_class, target_layer):
    features = None
    gradients = None

    def forward_hook(module, input, output):
        nonlocal features
        features = output.detach()

    def backward_hook(module, grad_in, grad_out):
        nonlocal gradients
        gradients = grad_out[0].detach()

    forward_handle = target_layer.register_forward_hook(forward_hook)
    backward_handle = target_layer.register_backward_hook(backward_hook)

    try:
        output = model(image_tensor)

        loss = output[0, target_class] if output.shape[1] > 1 else output[0, 0]

        model.zero_grad()
        loss.backward()

        pooled_gradients = torch.mean(gradients, dim=[0, 2, 3])

        for i in range(features.shape[1]):
            features[:, i, :, :] *= pooled_gradients[i]

        heatmap = torch.mean(features, dim=1).squeeze()
        heatmap = torch.clamp(heatmap, min=0)

        if torch.max(heatmap) != 0:
            heatmap /= torch.max(heatmap)

        heatmap = heatmap.cpu().numpy()
    finally:
        forward_handle.remove()
        backward_handle.remove()

    return heatmap


def overlay_heatmap_on_image(heatmap, orig_image, alpha=0.4):
    heatmap = cv2.resize(heatmap, (orig_image.width, orig_image.height))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

    orig = np.array(orig_image.convert("RGB"))
    overlay = cv2.addWeighted(orig, 1 - alpha, heatmap, alpha, 0)

    return overlay