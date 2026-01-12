#!/usr/bin/env python3

from PIL import Image, ImageChops, ImageEnhance, ImageFilter
from werkzeug.utils import secure_filename
from typing import Optional
from io import BytesIO
import numpy as np
import cv2
import os

from config import Config



class ELAAnalyzer:
    """Handles Error Level Analysis for image forgery detection."""
    
    def __init__(self):
        """Initialize the ELA analyzer."""
        self.config = Config()
    
    def _ensure_compatible_format(self, image: Image.Image) -> Image.Image:
        """
        Ensure image is in a compatible format for processing.
        
        Args:
            image: PIL Image object
            
        Returns:
            Image in RGB format
        """
        if image.mode not in ("RGB", "L"):
            if image.mode == "RGBA":
                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[3])
                return background
            elif image.mode == "P":
                return image.convert("RGB")
            elif image.mode == "CMYK":
                return image.convert("RGB")
            else:
                return image.convert("RGB")
        elif image.mode == "L":
            return image.convert("RGB")
        
        return image
    
    def convert_to_ela_image(self, image_path: str, quality: int) -> Image.Image:
        """
        Convert an image to its Error Level Analysis representation.
        
        Args:
            image_path: Path to the input image
            quality: JPEG compression quality for ELA
            
        Returns:
            PIL Image object representing the ELA result
        """
        with Image.open(image_path) as original_image:
            original_image = self._ensure_compatible_format(original_image)
            
            compressed_buffer = BytesIO()
            original_image.save(compressed_buffer, "JPEG", quality=quality)
            compressed_buffer.seek(0)
            
            compressed_image = Image.open(compressed_buffer)
            
            ela_image = ImageChops.difference(original_image, compressed_image)
            ela_image = self._enhance_ela_image(ela_image)
            
            return ela_image
        
    def _enhance_ela_image(self, ela_image: Image.Image) -> Image.Image:
        """
        Enhance ELA image for better visibility of differences.
        
        Args:
            ela_image: Raw ELA image
            
        Returns:
            Enhanced ELA image
        """
        extrema = ela_image.getextrema()
        max_diff = max([ex[1] for ex in extrema])
        
        if max_diff == 0:
            max_diff = 1
        
        scale = 255.0 / max_diff
        return ImageEnhance.Brightness(ela_image).enhance(scale)
    
    def create_overlay_image(self, original_image_path: str, ela_image: Image.Image, 
                           upload_folder: str) -> Optional[str]:
        """
        Create an overlay image highlighting potential manipulation areas.
        
        Args:
            original_image_path: Path to the original image
            ela_image: ELA analysis result
            upload_folder: Directory to save the overlay image
            
        Returns:
            Path to the created overlay image, or None if creation failed
        """
        try:
            with Image.open(original_image_path) as original_image:
            
                original_image = self._ensure_compatible_format(original_image)
                
                ela_gray = np.array(ela_image.convert("L"))
        
                ela_rgb = np.array(ela_image.convert("RGB"))
                intensity = np.mean(ela_rgb, axis=2)
                
                threshold = np.percentile(intensity[intensity > 0], self.config.PERCENTILE_THRESHOLD)
                
                intensity = cv2.GaussianBlur(intensity, (7, 7), 0)
                
                heatmap = self._create_multi_level_heatmap(intensity, threshold)
                
                heatmap_pil = Image.fromarray(heatmap, mode="RGBA")
                
                heatmap_pil = heatmap_pil.filter(ImageFilter.GaussianBlur(radius=3))
                heatmap_pil = heatmap_pil.filter(ImageFilter.GaussianBlur(radius=5))
                heatmap_pil = heatmap_pil.filter(ImageFilter.GaussianBlur(radius=7))

                if heatmap_pil.size != original_image.size:
                    heatmap_pil = heatmap_pil.resize(original_image.size, Image.Resampling.LANCZOS)
                
                original_rgba = original_image.convert("RGBA")
                heatmap_rgba = heatmap_pil.convert("RGBA")
                
                overlay = Image.alpha_composite(original_rgba, heatmap_rgba)

                
                base_name = os.path.splitext(os.path.basename(original_image_path))[0]
                overlay_filename = f"overlay_{secure_filename(base_name)}.png"
                overlay_path = os.path.join(upload_folder, overlay_filename)
                
                overlay.save(overlay_path, "PNG")
                
                return overlay_path
            
        except Exception as e:
            print(f"Error creating overlay image: {e}")
            return None
    
    def _create_multi_level_heatmap(self, intensity, base_threshold):
        """
        Create a multi-level heatmap with smooth color transitions.
        """
        height, width = intensity.shape
        heatmap = np.zeros((height, width, 4), dtype=np.uint8)

        levels = [
            (0.5, (0, 0, 0, 160)),
            (0.60, (255, 255, 0, 230)),
            (0.85, (255, 165, 0, 255)),
            (float("inf"), (255, 0, 0, 255))
        ]

        for y in range(height):
            for x in range(width):
                pixel_intensity = intensity[y, x]
                relative_intensity = pixel_intensity / base_threshold if base_threshold > 0 else 0
                
                for threshold_mult, color in levels:
                    if relative_intensity <= threshold_mult:
                        heatmap[y, x] = color
                        break

        return heatmap