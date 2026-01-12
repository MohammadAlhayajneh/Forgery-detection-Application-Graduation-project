#!/usr/bin/env python3

from typing import Set
import os



def allowed_file(filename: str, allowed_extensions: Set[str]) -> bool:
    """
    Check if a filename has an allowed extension.
    
    Args:
        filename: Name of the file to check
        allowed_extensions: Set of allowed file extensions
        
    Returns:
        True if the file extension is allowed, False otherwise
    """
    return ("." in filename and 
            filename.rsplit(".", 1)[1].lower() in allowed_extensions)


def ensure_directory_exists(directory_path: str) -> None:
    """
    Ensure that a directory exists, creating it if necessary.
    
    Args:
        directory_path: Path to the directory to create
    """
    if not os.path.exists(directory_path):
        os.makedirs(directory_path)