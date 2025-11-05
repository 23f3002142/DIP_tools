import os
import numpy as np
from PIL import Image
from flask import (
    Blueprint, render_template, request, session, 
    redirect, url_for, current_app, flash
)
# FIXED: Changed to absolute import for consistency
from project import dip_utils

simple_ops_bp = Blueprint('simple_ops', __name__)

# --- NEW HELPER to load a COLOR image ---
def get_base_color_array():
    """Loads the original image as a 3-channel numpy array."""
    if 'image_file' not in session:
        flash("Please upload an image first.", "warning")
        return None
    
    image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], session['image_file'])
    
    try:
        # Load as RGB
        pil_image = Image.open(image_path).convert('RGB')
        return np.array(pil_image, dtype=np.float32)
    except FileNotFoundError:
        flash(f"Error: Image file not found at {image_path}. Please re-upload.", "danger")
        session.pop('image_file', None)
        return None
    except Exception as e:
        flash(f"An error occurred while opening the image: {e}", "danger")
        session.pop('image_file', None)
        return None


@simple_ops_bp.route('/grayscale')
def apply_grayscale():
    # FIXED: Load the color array manually
    base_array = get_base_color_array()
    if base_array is None:
        return redirect(url_for('main.index'))
    
    gray_array = dip_utils.apply_grayscale(base_array)
    # FIXED: Added dip_utils. prefix
    result_filename = dip_utils.process_and_save(gray_array, 'grayscale')
    
    return render_template('results_simple.html',
        op_name='Grayscale Conversion',
        original_file=session['original_image'],
        result_file=result_filename
    )

@simple_ops_bp.route('/brightness', methods=['POST'])
def apply_brightness():
    value = request.form.get('value', 20, type=int)
    # FIXED: Load the color array manually
    base_array = get_base_color_array()
    if base_array is None:
        return redirect(url_for('main.index'))
    
    bright_array = dip_utils.apply_brightness(base_array, value)
    # FIXED: Added dip_utils. prefix
    result_filename = dip_utils.process_and_save(bright_array, 'brightness')
    
    return render_template('results_simple.html',
        op_name=f'Brightness (Value: {value})',
        original_file=session['original_image'],
        result_file=result_filename
    )

# --- ROUTE for single Noise Filters ---
@simple_ops_bp.route('/apply_noise_filter', methods=['POST'])
def apply_noise_filter():
    method = request.form.get('noise_method', 'gaussian')
    amount = request.form.get('noise_amount', 5.0, type=float)
    
    # FIXED: Added dip_utils. prefix (and removed wrong parameter)
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))
    
    filtered_array = dip_utils.apply_noise_reduction(gray_array, method, amount)
    # FIXED: Added dip_utils. prefix
    result_filename = dip_utils.process_and_save(filtered_array, f"{method}_{amount}")
    
    op_name = f"Noise Reduction: {method.capitalize()} (Amount: {amount})"
    return render_template('results_simple.html',
        op_name=op_name,
        original_file=session['original_image'],
        result_file=result_filename
    )

# --- ROUTE for single Edge Filters ---
@simple_ops_bp.route('/apply_edge_filter', methods=['POST'])
def apply_edge_filter():
    method = request.form.get('edge_method', 'sobel')
    
    # FIXED: Added dip_utils. prefix (and removed wrong parameter)
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))
    
    _, _, magnitude_array = dip_utils.apply_edge_detection(gray_array, method)
    # FIXED: Added dip_utils. prefix
    result_filename = dip_utils.process_and_save(magnitude_array, f"{method}")
    
    op_name = f"Edge Detection: {method.capitalize()}"
    return render_template('results_simple.html',
        op_name=op_name,
        original_file=session['original_image'],
        result_file=result_filename
    )

# --- NEW: BLUR COMPARISON ROUTE (MOVED FROM EXPERIMENT) ---
@simple_ops_bp.route('/blur_comparison', methods=['POST'])
def run_blur_comparison():
    """Compares all three blur filters side-by-side."""
    # FIXED: Added dip_utils. prefix (and removed wrong parameter)
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))
        
    amount = request.form.get('noise_amount', 5.0, type=float)
    
    # Run all 3 filters
    gauss_array = dip_utils.apply_noise_reduction(gray_array, 'gaussian', amount)
    mean_array = dip_utils.apply_noise_reduction(gray_array, 'mean', int(amount))
    median_array = dip_utils.apply_noise_reduction(gray_array, 'median', int(amount))
    
    # Save all 3 results
    # FIXED: Added dip_utils. prefix
    gauss_file = dip_utils.process_and_save(gauss_array, f"gauss_compare_{amount}")
    mean_file = dip_utils.process_and_save(mean_array, f"mean_compare_{amount}")
    median_file = dip_utils.process_and_save(median_array, f"median_compare_{amount}")
    
    return render_template('results_blur_compare.html',
        original_file=session['original_image'],
        gauss_file=gauss_file,
        mean_file=mean_file,
        median_file=median_file,
        amount=amount
    )

# --- NEW: EDGE COMPARISON ROUTE (MOVED FROM EXPERIMENT) ---
@simple_ops_bp.route('/edge_comparison', methods=['POST'])
def run_edge_comparison():
    """Compares all three edge detectors side-by-side."""
    # FIXED: Added dip_utils. prefix (and removed wrong parameter)
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))
        
    # Run all 3 detectors
    _, _, sobel_mag = dip_utils.apply_edge_detection(gray_array, 'sobel')
    _, _, prewitt_mag = dip_utils.apply_edge_detection(gray_array, 'prewitt')
    _, _, laplacian_mag = dip_utils.apply_edge_detection(gray_array, 'laplacian')
    
    # Save all 3 results
    # FIXED: Added dip_utils. prefix
    sobel_file = dip_utils.process_and_save(sobel_mag, "sobel_compare")
    prewitt_file = dip_utils.process_and_save(prewitt_mag, "prewitt_compare")
    laplacian_file = dip_utils.process_and_save(laplacian_mag, "laplacian_compare")
    
    return render_template('results_edge_compare.html',
        original_file=session['original_image'],
        sobel_file=sobel_file,
        prewitt_file=prewitt_file,
        laplacian_file=laplacian_file
    )