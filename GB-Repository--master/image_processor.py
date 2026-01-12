#!/usr/bin/env python3

from tensorflow.keras.models import load_model
from werkzeug.utils import secure_filename
from dataclasses import dataclass
from typing import Optional, Tuple
from PIL import Image
import numpy as np
import os

from config import Config
from ela_analyzer import ELAAnalyzer



@dataclass
class ProcessingResult:
    """Result of image processing operation."""
    success: bool
    result_text: str
    is_forgery: bool = False
    forgery_score: float = 0.0
    ela_image_filename: Optional[str] = None
    overlay_image_filename: Optional[str] = None
    web_compatible_filename: Optional[str] = None


class ImageProcessor:
    """Handles image processing for forgery detection."""
    
    def __init__(self, model_path: str):
        """
        Initialize the image processor.
        
        Args:
            model_path: Path to the trained Keras model
        """
        self.model = load_model(model_path)
        self.ela_analyzer = ELAAnalyzer()
        self.config = Config()
        self.web_compatible_formats = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    
    def _convert_to_web_compatible(self, image_path: str) -> Tuple[str, Optional[str]]:
        """
        Convert image to web-compatible format if needed.
        
        Args:
            image_path: Path to the original image
            
        Returns:
            Tuple of (path_to_use, web_compatible_filename)
            - path_to_use: Path to the image that should be used for processing
            - web_compatible_filename: Filename of web-compatible version if conversion was needed
        """
        _, ext = os.path.splitext(image_path.lower())
        base_name = os.path.basename(image_path)
        
        if ext in self.web_compatible_formats:
            return image_path, secure_filename(base_name)
        
        try:
            
            with Image.open(image_path) as img:            
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                
                base_name = os.path.splitext(base_name)[0]
                web_filename = f"web_{secure_filename(base_name)}.png"
                web_path = os.path.join(self.config.UPLOAD_FOLDER, web_filename)
                
                img.save(web_path, "PNG")
                
                return web_path, web_filename
            
        except Exception as e:
            print(f"Error converting image to web-compatible format: {e}")
            return image_path, None
    
    def process_image(self, image_path: str) -> ProcessingResult:
        """
        Process an image for forgery detection.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            ProcessingResult containing analysis results
        """
        try:
            processing_path, web_compatible_filename = self._convert_to_web_compatible(image_path)
            
            prepared_image = self._prepare_image_for_model(processing_path)
            
            prediction = self.model.predict(prepared_image)
            forgery_score = float(prediction[0][1])
            
            is_forgery = forgery_score > self.config.FORGERY_THRESHOLD
            
            result = ProcessingResult(
                success=True,
                result_text="Image Was Forged" if is_forgery else "Image Is Authentic",
                is_forgery=is_forgery,
                forgery_score=forgery_score,
                web_compatible_filename=web_compatible_filename
            )
            
            if is_forgery:
                ela_image = self.ela_analyzer.convert_to_ela_image(
                    processing_path, self.config.ELA_QUALITY
                )
                
                ela_filename = f"ela_{os.path.basename(processing_path)}"
                ela_path = os.path.join(self.config.UPLOAD_FOLDER, ela_filename)
                ela_image.save(ela_path)
                result.ela_image_filename = ela_filename
                
                overlay_path = self.ela_analyzer.create_overlay_image(
                    processing_path, ela_image, self.config.UPLOAD_FOLDER
                )
                if overlay_path:
                    result.overlay_image_filename = os.path.basename(overlay_path)
            
            return result
            
        except Exception as e:
            print(f"Error processing image {image_path}: {e}")
            return ProcessingResult(
                success=False,
                result_text="Error processing image",
            )
    
    def _prepare_image_for_model(self, image_path: str) -> np.ndarray:
        """
        Prepare image for model prediction.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image array ready for model input
        """
        ela_image = self.ela_analyzer.convert_to_ela_image(
            image_path, self.config.ELA_QUALITY
        )
        
        resized_image = ela_image.resize(self.config.IMAGE_SIZE)
        image_array = np.array(resized_image).flatten() / 255.0
        
        return image_array.reshape(-1, *self.config.IMAGE_SIZE, 3)