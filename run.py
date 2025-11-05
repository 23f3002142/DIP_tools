from project import create_app
import os

app = create_app()

if __name__ == '__main__':
    # Ensure the upload folder exists
    upload_path = os.path.join(app.config['UPLOAD_FOLDER'])
    os.makedirs(upload_path, exist_ok=True)
    
    app.run(debug=True)
