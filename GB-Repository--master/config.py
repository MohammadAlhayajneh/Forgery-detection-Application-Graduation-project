#!/usr/bin/env python3

import os



class Config:
    """Application configuration."""
    
    UPLOAD_FOLDER = "uploads"
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "tif", "tiff", "jfif", "bmp"}
    
    MODEL_PATH = "./models/ela-cnn.keras"
    
    ELA_QUALITY = 98
    IMAGE_SIZE = (128, 128)
    FORGERY_THRESHOLD = 0.8
    
    PERCENTILE_THRESHOLD = 95