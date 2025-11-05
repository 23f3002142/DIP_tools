import os
from flask import Flask

def create_app():
    # Create the Flask app instance
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = 'your_super_secret_key_for_sessions'
    # Set the path for uploads relative to the 'project' folder
    app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')

    # Register Blueprints
    from .main import main_bp
    app.register_blueprint(main_bp)

    from .simple_ops import simple_ops_bp
    app.register_blueprint(simple_ops_bp, url_prefix='/simple')

    from .experiment import experiment_bp
    app.register_blueprint(experiment_bp, url_prefix='/experiment')

    return app