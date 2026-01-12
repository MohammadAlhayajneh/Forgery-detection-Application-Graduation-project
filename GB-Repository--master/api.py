
#!/usr/bin/env python3

from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import os
from utils import allowed_file



api_bp = Blueprint('api', __name__, url_prefix='/api')

def create_api_routes(app, image_processor):
    """Create API routes with access to app config and image processor."""
    
    @api_bp.route("/analyze", methods=["POST"])
    def analyze():
        """API endpoint for image analysis."""

        if "file" not in request.files:
            return jsonify({
                "success": False,
                "error": "No file provided"
            }), 400
        
        file = request.files["file"]
        
        if file.filename == "":
            return jsonify({
                "success": False,
                "error": "No file selected"
            }), 400
        
        if not file or not allowed_file(file.filename, app.config["ALLOWED_EXTENSIONS"]):
            return jsonify({
                "success": False,
                "error": "This file type is not supported"
            }), 400
        
        try:
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(file_path)
            
            result = image_processor.process_image(file_path)
            
            response_data = {
                "success": result.success
            }
            
            if result.success:
                response_data.update({
                    "is_forgery": result.is_forgery,
                    "forgery_score": result.forgery_score
                })
                
              
                if result.is_forgery:
                    response_data["overlay_image_url"] = f"{request.host_url}{app.config["UPLOAD_FOLDER"]}/{result.overlay_image_filename}"
                    response_data["ela_image_url"] = f"{request.host_url}{app.config["UPLOAD_FOLDER"]}/{result.ela_image_filename}"

            else:
                response_data["error"] = "Error processing image"
            
            return jsonify(response_data), 200 if result.success else 500
            
        except Exception as e:
            print(f"Error processing API request: {e}")
            return jsonify({
                "success": False,
                "error": f"Error processing image: {str(e)}"
            }), 500
    
    return api_bp