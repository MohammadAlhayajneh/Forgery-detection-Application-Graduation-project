#!/usr/bin/env python3

from flask import Flask, render_template, request, send_from_directory
from werkzeug.utils import secure_filename
import os

from utils import allowed_file, ensure_directory_exists
from image_processor import ImageProcessor
from api import create_api_routes
from config import Config



def create_app():
    """Application factory pattern."""
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config.from_object(Config)
    
    ensure_directory_exists(app.config["UPLOAD_FOLDER"])
    
    image_processor = ImageProcessor(app.config["MODEL_PATH"])

    api_blueprint = create_api_routes(app, image_processor)
    app.register_blueprint(api_blueprint)
    
    @app.route("/", methods=["GET", "POST"])
    def upload_file():
        """Handle file upload and processing."""
        if request.method == "GET":
            return render_template("index.html")
        
        if "file" not in request.files:
            return render_template("index.html", error="No file selected")
        
        file = request.files["file"]
        if file.filename == "":
            return render_template("index.html", error="No file selected")
        
        if not file or not allowed_file(file.filename, app.config["ALLOWED_EXTENSIONS"]):
            return render_template("index.html", 
                                 error="This file type is not supported")
        
        try:
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(file_path)
            
            result = image_processor.process_image(file_path)
            
            if not result.success:
                return render_template("index.html", error="Error processing image.")
            
            template_data = {
                "original_image": result.web_compatible_filename,
                "result": result.result_text
            }
            
            if result.is_forgery:
                template_data.update({
                    "ela_image": result.ela_image_filename,
                    "overlay_image": result.overlay_image_filename
                })
            
            return render_template("index.html", **template_data)
            
        except Exception as e:
            print(f"Error processing upload: {e}")
            return render_template("index.html", error="Error processing image")
    
    @app.route("/uploads/<filename>")
    def uploads(filename):
        """Serve uploaded files."""
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)
    
    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=False)