import os
import numpy as np
from PIL import Image
from flask import (
    Blueprint, render_template, session, 
    redirect, url_for, current_app, flash, request
)
# Import label and sum_labels for hard experiment
from scipy.ndimage import label, sum_labels
from project import dip_utils # Import your DIP logic

experiment_bp = Blueprint('experiment', __name__)



# --- EASY EXPERIMENT: SINGLE PIPELINE ---
@experiment_bp.route('/single_pipeline', methods=['POST'])
def run_single_pipeline():
    """
    (Easy Experiment)
    Runs one full pipeline (Noise Reduction + Edge Detection).
    """
    # FIXED: Added dip_utils. prefix
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))

    # Get parameters from form
    noise_method = request.form.get('noise_method', 'gaussian')
    noise_amount = request.form.get('noise_amount', 2.0, type=float)
    edge_method = request.form.get('edge_method', 'sobel')

    # Create label for the result
    label = f"{noise_method.capitalize()}({noise_amount}) + {edge_method.capitalize()}"

    # --- Run Pipeline ---
    # 1. Apply Noise Reduction
    if noise_method == 'none':
        blurred_array = gray_array
        label = f"None + {edge_method.capitalize()}"
    else:
        blurred_array = dip_utils.apply_noise_reduction(gray_array, noise_method, noise_amount)
    
    # 2. Apply Edge Detection
    _, _, magnitude_array = dip_utils.apply_edge_detection(blurred_array, edge_method)

    # 3. Save result
    # FIXED: Added dip_utils. prefix
    result_filename = dip_utils.process_and_save(magnitude_array, "easy_exp")
    
    return render_template('results_simple.html',
        title="Easy Experiment Result",
        operation_name=label,
        original_file=session['image_file'],
        result_file=result_filename
    )

# --- MEDIUM EXPERIMENT: MULTI-PIPELINE (HISTOGRAM) ---
@experiment_bp.route('/medium_experiment', methods=['POST'])
def run_medium_experiment():
    """
    (Medium Experiment)
    Compares two pipelines and generates an intensity histogram.
    """
    # FIXED: Added dip_utils. prefix
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))

    # --- Get Parameters for Experiment A ---
    noise_method_A = request.form.get('noise_method_A', 'gaussian')
    noise_amount_A = request.form.get('noise_amount_A', 2.0, type=float)
    edge_method_A = request.form.get('edge_method_A', 'sobel')

    # --- Get Parameters for Experiment B ---
    noise_method_B = request.form.get('noise_method_B', 'gaussian')
    noise_amount_B = request.form.get('noise_amount_B', 2.0, type=float)
    edge_method_B = request.form.get('edge_method_B', 'sobel')

    # --- Process Experiment A ---
    label_A = f"{noise_method_A.capitalize()}({noise_amount_A}) + {edge_method_A.capitalize()}"
    if noise_method_A == 'none':
        blur_array_A = gray_array
        label_A = f"None + {edge_method_A.capitalize()}"
    else:
        blur_array_A = dip_utils.apply_noise_reduction(gray_array, noise_method_A, noise_amount_A)
    
    _, _, magnitude_A = dip_utils.apply_edge_detection(blur_array_A, edge_method_A)
    # FIXED: Added dip_utils. prefix
    mag_A_filename = dip_utils.process_and_save(magnitude_A, "med_A_mag")

    # --- Process Experiment B ---
    label_B = f"{noise_method_B.capitalize()}({noise_amount_B}) + {edge_method_B.capitalize()}"
    if noise_method_B == 'none':
        blur_array_B = gray_array
        label_B = f"None + {edge_method_B.capitalize()}"
    else:
        blur_array_B = dip_utils.apply_noise_reduction(gray_array, noise_method_B, noise_amount_B)
        
    _, _, magnitude_B = dip_utils.apply_edge_detection(blur_array_B, edge_method_B)
    # FIXED: Added dip_utils. prefix
    mag_B_filename = dip_utils.process_and_save(magnitude_B, "med_B_mag")

    # --- Generate Comparison Histogram ---
    hist_filename = "histogram_compare.png"
    hist_path = os.path.join(current_app.config['UPLOAD_FOLDER'], hist_filename)
    dip_utils.generate_histogram_comparison(magnitude_A, label_A, magnitude_B, label_B, hist_path)

    return render_template('results_medium_experiment.html',
        mag_A_file=mag_A_filename,
        mag_B_file=mag_B_filename,
        label_A=label_A,
        label_B=label_B,
        hist_file=hist_filename
    )


# --- HARD EXPERIMENT: QUANTITATIVE ANALYSIS ---
@experiment_bp.route('/hard_experiment', methods=['POST'])
def run_hard_experiment():
    """
    (Hard Experiment)
    Runs a full quantitative and qualitative comparison between two pipelines.
    Generates Overlays, Difference Images, and Component Statistics.
    """
    # FIXED: Added dip_utils. prefix
    gray_array = dip_utils.get_base_image_array()
    if gray_array is None:
        return redirect(url_for('main.index'))

    # --- Get Parameters for Experiment A ---
    noise_method_A = request.form.get('noise_method_A', 'gaussian')
    noise_amount_A = request.form.get('noise_amount_A', 2.0, type=float)
    edge_method_A = request.form.get('edge_method_A', 'sobel')

    # --- Get Parameters for Experiment B ---
    noise_method_B = request.form.get('noise_method_B', 'gaussian')
    noise_amount_B = request.form.get('noise_amount_B', 2.0, type=float)
    edge_method_B = request.form.get('edge_method_B', 'sobel')

    # --- Process Experiment A ---
    label_A = f"{noise_method_A.capitalize()}({noise_amount_A}) + {edge_method_A.capitalize()}"
    if noise_method_A == 'none':
        blur_array_A = gray_array
        label_A = f"None + {edge_method_A.capitalize()}"
    else:
        blur_array_A = dip_utils.apply_noise_reduction(gray_array, noise_method_A, noise_amount_A)
    
    _, _, magnitude_A = dip_utils.apply_edge_detection(blur_array_A, edge_method_A)
    # FIXED: Added dip_utils. prefix
    mag_A_filename = dip_utils.process_and_save(magnitude_A, "hard_A_mag")

    # --- Process Experiment B ---
    label_B = f"{noise_method_B.capitalize()}({noise_amount_B}) + {edge_method_B.capitalize()}"
    if noise_method_B == 'none':
        blur_array_B = gray_array
        label_B = f"None + {edge_method_B.capitalize()}"
    else:
        blur_array_B = dip_utils.apply_noise_reduction(gray_array, noise_method_B, noise_amount_B)
        
    _, _, magnitude_B = dip_utils.apply_edge_detection(blur_array_B, edge_method_B)
    # FIXED: Added dip_utils. prefix
    mag_B_filename = dip_utils.process_and_save(magnitude_B, "hard_B_mag")

    # --- 1. Generate Overlays ---
    overlay_A_filename = "overlay_A.png"
    overlay_A_path = os.path.join(current_app.config['UPLOAD_FOLDER'], overlay_A_filename)
    dip_utils.create_overlay_image(gray_array, magnitude_A, overlay_A_path)
    
    overlay_B_filename = "overlay_B.png"
    overlay_B_path = os.path.join(current_app.config['UPLOAD_FOLDER'], overlay_B_filename)
    dip_utils.create_overlay_image(gray_array, magnitude_B, overlay_B_path)

    # --- 2. Generate Difference Image ---
    diff_array = np.abs(magnitude_A - magnitude_B)
    # FIXED: Added dip_utils. prefix
    diff_filename = dip_utils.process_and_save(diff_array, "hard_diff")
    
    # --- 3. Calculate Component Statistics ---
    
    # --- Stats for A ---
    threshold_A = np.mean(magnitude_A[magnitude_A > 0]) if np.any(magnitude_A > 0) else 0
    count_A = np.sum(magnitude_A > threshold_A)
    binary_A = magnitude_A > threshold_A
    labeled_A, num_features_A = label(binary_A)
    if num_features_A > 0:
        segment_sizes_A = sum_labels(binary_A, labels=labeled_A, index=np.arange(1, num_features_A + 1))
        avg_segment_size_A = np.mean(segment_sizes_A)
        largest_segment_A = np.max(segment_sizes_A)
    else:
        avg_segment_size_A = 0
        largest_segment_A = 0

    # --- Stats for B ---
    threshold_B = np.mean(magnitude_B[magnitude_B > 0]) if np.any(magnitude_B > 0) else 0
    count_B = np.sum(magnitude_B > threshold_B)
    binary_B = magnitude_B > threshold_B
    labeled_B, num_features_B = label(binary_B)
    if num_features_B > 0:
        segment_sizes_B = sum_labels(binary_B, labels=labeled_B, index=np.arange(1, num_features_B + 1))
        avg_segment_size_B = np.mean(segment_sizes_B)
        largest_segment_B = np.max(segment_sizes_B)
    else:
        avg_segment_size_B = 0
        largest_segment_B = 0

    return render_template('results_hard_experiment.html',
        # --- Image Files ---
        mag_A_file=mag_A_filename,
        overlay_A_file=overlay_A_filename,
        mag_B_file=mag_B_filename,
        overlay_B_file=overlay_B_filename,
        label_A=label_A,
        label_B=label_B,
        # --- Difference Image ---
        diff_file=diff_filename,
        # --- Component Stats Table ---
        count_A=f"{count_A:,}",
        total_segments_A=f"{num_features_A:,}",
        avg_segment_size_A=f"{avg_segment_size_A:.2f}",
        largest_segment_A=f"{largest_segment_A:,}",
        count_B=f"{count_B:,}",
        total_segments_B=f"{num_features_B:,}",
        avg_segment_size_B=f"{avg_segment_size_B:.2f}",
        largest_segment_B=f"{largest_segment_B:,}"
    )