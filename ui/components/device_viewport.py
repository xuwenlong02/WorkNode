"""Shared aspect-preserving geometry for real and mapped device screens."""
from PyQt6.QtCore import QRectF


def device_viewport(size, source_size, insets=(0, 0)):
    width, height = source_size
    horizontal, vertical = insets
    scale = min(max(1, size.width()-2*horizontal)/width,
                max(1, size.height()-2*vertical)/height)
    w, h = width*scale, height*scale
    return QRectF((size.width()-w)/2, (size.height()-h)/2, w, h)
