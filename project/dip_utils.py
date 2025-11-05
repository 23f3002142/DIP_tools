import os
import numpy as np
from PIL import Image
from flask import current_app, session, flash, redirect, url_for
from scipy.ndimage import (
    gaussian_filter, uniform_filter, median_filter, 
    convolve, laplace, label, sum_labels
)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
# --- Helper ---

def get_base_image_array():
    """
    Gets the stored original image as a grayscale numpy array.
    This is the single source of truth for loading images.
    """
    if 'image_file' not in session:
        flash("Please upload an image first.", "warning")
        return None
    
    image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], session['image_file'])
    
    try:
        pil_image = Image.open(image_path).convert('L') # Convert to grayscale
        return np.array(pil_image, dtype=np.float32)
    except FileNotFoundError:
        flash(f"Error: Image file not found at {image_path}. Please re-upload.", "danger")
        session.pop('image_file', None)
        return None
    except Exception as e:
        flash(f"An error occurred while opening the image: {e}", "danger")
        session.pop('image_file', None)
        return None

def process_and_save(array, name_suffix):
    """Saves a numpy array as an image and returns its filename."""
    if 'image_file' not in session:
        flash("Error: Session expired. Please re-upload.", "danger")
        return None
        
    filename = f"{name_suffix}_{session['image_file']}"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    save_array_as_image(array, save_path)
    return filename

def save_array_as_image(array, save_path):
    """Normalizes a NumPy array to 0-255 and saves it as an image."""
    # Handle the case where the array is all the same value (e.g., all black)
    if np.max(array) == np.min(array):
        # If it's all zero, just cast it. If all non-zero, scale to 128.
        normalized_array = array.astype(np.uint8) if np.max(array) == 0 else (array / np.max(array)) * 128
    else:
        # Standard normalization
        normalized_array = (array - np.min(array)) / (np.max(array) - np.min(array))
    
    image_array = (normalized_array * 255).astype(np.uint8)
    img = Image.fromarray(image_array)
    img.save(save_path)

# --- Simple Transformations ---

def apply_grayscale(array):
    """Converts a 3-channel RGB array to 1-channel grayscale."""
    if array.ndim == 3:
        # Standard RGB weights
        return np.dot(array[...,:3], [0.2989, 0.5870, 0.1140])
    return array # Already grayscale

def apply_brightness(array, value):
    """Adds a value to all pixels, clipping at 0 and 255."""
    bright_array = array + value
    return np.clip(bright_array, 0, 255)

# --- NEW: Noise Reduction Filters ---

def apply_noise_reduction(array, method, amount):
    """
    Applies a chosen noise reduction filter.
    'amount' is sigma for Gaussian and size for Mean/Median.
    """
    if method == 'gaussian':
        # Amount is sigma
        return gaussian_filter(array, sigma=amount)
    elif method == 'mean':
        # Amount is box size
        return uniform_filter(array, size=int(amount))
    elif method == 'median':
        # Amount is box size
        return median_filter(array, size=int(amount))
    return array

# --- NEW: Edge Detection Filters ---

def apply_edge_detection(array, method):
    """
    Applies a chosen edge detection algorithm.
    Returns Gx, Gy, Magnitude.
    """
    if method == 'sobel':
        kernel_gx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        kernel_gy = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
        gx = convolve(array, kernel_gx)
        gy = convolve(array, kernel_gy)
        magnitude = np.sqrt(gx**2 + gy**2)
        return gx, gy, magnitude
        
    elif method == 'prewitt':
        kernel_gx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]])
        kernel_gy = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]])
        gx = convolve(array, kernel_gx)
        gy = convolve(array, kernel_gy)
        magnitude = np.sqrt(gx**2 + gy**2)
        return gx, gy, magnitude
        
    elif method == 'laplacian':
        # Laplacian is a 2nd derivative, it doesn't have Gx/Gy.
        # It's also very noisy, so it's a great comparison.
        lap = laplace(array)
        # We return it as magnitude. Gx/Gy are just 0.
        return np.zeros_like(array), np.zeros_like(array), np.abs(lap)
        
    return np.zeros_like(array), np.zeros_like(array), np.zeros_like(array)

def generate_histogram_comparison(array_a, label_a, array_b, label_b, save_path):
    """
    Generates a comparison histogram plot for two raw magnitude arrays
    and saves it to a file.
    """
    try:
        # Set a clean, professional style
        plt.style.use('seaborn-v0_8-darkgrid')
        
        # Create a new figure
        fig, ax = plt.subplots(figsize=(10, 6))

        # We use np.histogram to get the data first
        # We'll use 256 bins for intensity levels
        # We need to find the max intensity across BOTH arrays for a fair comparison
        max_intensity = max(np.max(array_a), np.max(array_b))
        if max_intensity == 0:
             max_intensity = 255 # Handle all-black images
        
        bins = np.linspace(0, max_intensity, 256)
        
        # Calculate histograms
        hist_a, _ = np.histogram(array_a.ravel(), bins=bins)
        hist_b, _ = np.histogram(array_b.ravel(), bins=bins)

        # Plot as lines
        # We plot the log to see the details better, as most values will be near 0
        ax.plot(bins[:-1], np.log1p(hist_a), label=f'{label_a} (Log Scale)')
        ax.plot(bins[:-1], np.log1p(hist_b), label=f'{label_b} (Log Scale)')
        
        ax.set_title('Edge Intensity Distribution Comparison')
        ax.set_xlabel('Edge Intensity (Magnitude)')
        ax.set_ylabel('Frequency (Log Scale)')
        ax.legend()
        ax.grid(True)
        
        # Save the figure
        plt.savefig(save_path, bbox_inches='tight')
        
    except Exception as e:
        print(f"Error generating histogram: {e}")
    finally:
        # Clear the figure from memory
        plt.clf()
        plt.close(fig)

def create_overlay_image(gray_array, magnitude_array, save_path):
    """
    Overlays a red edge map on top of the original grayscale image.
    """
    try:
        # 1. Normalize grayscale to 0-255 uint8 for the base image
        norm_gray = (gray_array - np.min(gray_array)) / (np.max(gray_array) - np.min(gray_array)) * 255
        norm_gray = norm_gray.astype(np.uint8)
        
        # 2. Create a 3-channel (color) version of the grayscale image
        color_overlay = np.stack([norm_gray] * 3, axis=-1)
        
        # 3. Create a binary mask of the strong edges
        # We'll use a simple mean threshold on the magnitude
        threshold = np.mean(magnitude_array[magnitude_array > 0]) if np.any(magnitude_array > 0) else 0
        edge_mask = magnitude_array > threshold
        
        # 4. "Paint" the edge pixels red
        color_overlay[edge_mask] = [255, 0, 0] # [R, G, B]
        
        # 5. Save the final image
        img = Image.fromarray(color_overlay, 'RGB')
        img.save(save_path)
        
    except Exception as e:
        print(f"Error creating overlay: {e}")

