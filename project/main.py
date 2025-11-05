import os
from flask import (
    Blueprint, render_template, request, redirect, 
    url_for, session, current_app, flash, send_from_directory
)
from werkzeug.utils import secure_filename
import time

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Renders the main dashboard."""
    original_image = session.get('original_image')
    return render_template('index.html', image_file=original_image)

@main_bp.route('/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('main.index'))
    
    file = request.files['image']
    if file.filename == '':
        flash('No selected file', 'danger')
        return redirect(url_for('main.index'))

    if file:
        filename = f"{int(time.time())}_{secure_filename(file.filename)}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)

        # ✅ FIX: Set both keys for consistency across routes
        session['original_image'] = filename
        session['image_file'] = filename   # <--- this line is what fixes your issue

        flash('Image successfully uploaded!', 'success')
        
    return redirect(url_for('main.index'))


@main_bp.route('/clear_session')
def clear_session():
    session.pop('original_image', None)
    session.pop('image_file', None)
    flash('Current image cleared. Ready for a new upload.', 'info')
    return redirect(url_for('main.index'))


@main_bp.route('/clear_history')
def clear_history():
    """Clears the session and deletes all uploaded/generated files."""
    
    upload_folder = current_app.config['UPLOAD_FOLDER']
    
    # Delete all files in the uploads folder
    for filename in os.listdir(upload_folder):
        file_path = os.path.join(upload_folder, filename)
        try:
            if os.path.isfile(file_path):
                os.unlink(file_path)
        except Exception as e:
            print(f"Error deleting file {file_path}: {e}")
            flash(f"Error deleting file: {filename}", 'danger')

    # Clear the user's session
    session.clear()
    flash('History cleared. Please upload a new image.', 'info')
    
    return redirect(url_for('main.index'))

# --- THIS IS THE NEW DOWNLOAD ROUTE ---
@main_bp.route('/download/<path:filename>')
def download_file(filename):
    """Provides a download for the specified file."""
    upload_folder = current_app.config['UPLOAD_FOLDER']
    
    # send_from_directory handles the file sending.
    # as_attachment=True tells the browser to open a download dialog.
    try:
        return send_from_directory(upload_folder, filename, as_attachment=True)
    except FileNotFoundError:
        flash('File not found and could not be downloaded.', 'danger')
        return redirect(url_for('main.index'))
# -------------------------------------

