"""
QR Code Utilities Module
Contains shared functions for QR code generation, validation, and utilities
"""

import os
import re
import traceback
import tkinter.messagebox as mb
from PIL import Image
import qrcode

# Configuration
DEBUG_MODE = os.getenv("QR_DEBUG", "").strip().lower() in ("1", "true", "yes")

ERROR_CORRECT_DICT = {
    "Low (7%)": qrcode.constants.ERROR_CORRECT_L,
    "Medium (15%)": qrcode.constants.ERROR_CORRECT_M,
    "Quartile (25%)": qrcode.constants.ERROR_CORRECT_Q,
    "High (30%)": qrcode.constants.ERROR_CORRECT_H,
}

SUPPORTED_FORMATS = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "BMP": ".bmp"
}

# QR Code constraints
QR_MAX_CAPACITY = 2953  # Max chars with high error correction
QR_DATA_WARNING_THRESHOLD = 1000  # Warn if data exceeds this


def debug_print(message):
    """Print debug messages if DEBUG_MODE is enabled"""
    if DEBUG_MODE:
        print(f"DEBUG: {message}")


def validate_hex_color(color_str):
    """
    Validate and return a proper hex color code
    Returns a default color if invalid
    """
    pattern = r'^#(?:[0-9a-fA-F]{3}){1,2}$'
    if re.match(pattern, color_str):
        return color_str
    
    debug_print(f"Invalid color format: '{color_str}'. Using default instead.")
    return "#000000" if "back" not in color_str.lower() else "#FFFFFF"


def sanitize_filename(filename):
    """
    Sanitize filename by removing invalid characters
    Efficiency: Single pass with list comprehension
    """
    if not filename:
        return "qr_code"
    
    safe_name = "".join(
        c if c.isalnum() or c in (' ', '_', '-') else '_' 
        for c in filename
    ).rstrip().replace(' ', '_')
    
    return safe_name if safe_name else "qr_code"


def validate_url_format(url):
    """
    Validate if a string looks like a URL or valid data
    Returns: (is_valid: bool, message: str)
    """
    if not url:
        return False, "Empty URL/data"
    
    # Check QR code capacity
    if len(url) > QR_MAX_CAPACITY:
        return False, f"Data exceeds QR code maximum capacity ({QR_MAX_CAPACITY} characters)"
    
    # Check for common URL patterns
    url_lower = url.lower()
    url_protocols = ('http://', 'https://', 'ftp://', 'mailto:', 'tel:', 'sms:')
    
    if url_lower.startswith(url_protocols):
        return True, "Valid URL format"
    
    # Check for URL patterns without protocol
    url_patterns = ('.com', '.org', '.net', '.gov', '.edu', '.io', 'www.')
    if any(pattern in url_lower for pattern in url_patterns):
        return True, "Possible URL (missing protocol)"
    
    # Accept any non-URL data (plain text, etc.)
    return True, "Valid data (non-URL)"


def escape_vcard_field(field):
    """
    Escape special characters in vCard fields
    Efficiency: Chain replace operations
    """
    if not field:
        return ""
    return field.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def process_logo(img, logo_path):
    """
    Process and embed logo into QR code image
    Efficiency: Opens logo only once, reuses PIL operations
    Returns: Modified image
    """
    if not logo_path or not os.path.exists(logo_path):
        return img
    
    try:
        logo = Image.open(logo_path)
        debug_print(f"Logo loaded: {logo_path}")
        
        # Calculate logo size (1/5 of QR code for better readability)
        qr_width, qr_height = img.size
        logo_max_size = min(qr_width, qr_height) // 5
        
        # Resize logo efficiently
        logo.thumbnail((logo_max_size, logo_max_size), Image.LANCZOS)
        
        # Center position
        pos = ((qr_width - logo.width) // 2, (qr_height - logo.height) // 2)
        
        # Paste with mask if RGBA, otherwise direct paste
        if logo.mode == 'RGBA':
            img.paste(logo, pos, mask=logo)
            debug_print("Logo pasted with alpha mask")
        else:
            img.paste(logo, pos)
            debug_print("Logo pasted without mask")
        
        return img
        
    except Exception as e:
        debug_print(f"Logo processing failed: {e}\n{traceback.format_exc()}")
        mb.showwarning("Logo Error", f"Could not process logo: {os.path.basename(logo_path)}")
        return img


def generate_qr(data, error_correction, fill_color, back_color, logo_path=None, box_size=10):
    """
    Generate QR code with optional logo
    Efficiency: Validates colors once, processes logo separately
    Args:
        box_size: Size of each QR code box in pixels (default 10)
    """
    debug_print(f"Generating QR code with data length: {len(data)}, box_size: {box_size}")
    
    # Validate colors once
    fill_color = validate_hex_color(fill_color)
    back_color = validate_hex_color(back_color)
    
    try:
        # Create QR code
        qr = qrcode.QRCode(
            error_correction=error_correction,
            box_size=box_size,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        # Generate image
        img = qr.make_image(fill_color=fill_color, back_color=back_color).convert("RGB")
        debug_print(f"Base QR generated: {img.size}")
        
        # Process logo if provided
        if logo_path:
            img = process_logo(img, logo_path)
        
        debug_print("QR generation complete")
        return img
        
    except Exception as e:
        debug_print(f"Error in generate_qr: {e}\n{traceback.format_exc()}")
        raise


def save_qr_image(img, filepath, format_key):
    """
    Save QR code image with proper format handling
    Efficiency: Single save operation with format conversion if needed
    """
    try:
        # Handle JPEG transparency issue
        if format_key == "JPEG" and img.mode == 'RGBA':
            debug_print("Converting RGBA to RGB for JPEG")
            img = img.convert('RGB')
        
        img.save(filepath, format_key)
        debug_print(f"QR code saved: {filepath}")
        return True
        
    except Exception as e:
        debug_print(f"Save error: {e}\n{traceback.format_exc()}")
        raise


def build_vcard(first_name, last_name, phone="", email="", website="", 
                company="", job_title="", street="", city="", 
                state="", zip_code="", country=""):
    """
    Build VCard 3.0 formatted string
    Efficiency: List append instead of string concatenation
    """
    vcard_parts = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{escape_vcard_field(last_name)};{escape_vcard_field(first_name)};;;",
        f"FN:{first_name} {last_name}"
    ]
    
    if company:
        vcard_parts.append(f"ORG:{escape_vcard_field(company)}")
    
    if job_title:
        vcard_parts.append(f"TITLE:{escape_vcard_field(job_title)}")
    
    if phone:
        # Clean phone number
        cleaned_phone = ''.join(c for c in phone if c.isdigit() or c in '+-.')
        vcard_parts.append(f"TEL;TYPE=CELL:{cleaned_phone}")
    
    if email:
        vcard_parts.append(f"EMAIL:{email}")
    
    if website:
        # Ensure website has protocol
        if not website.startswith(('http://', 'https://')):
            website = 'https://' + website
        vcard_parts.append(f"URL:{website}")
    
    # Add address if any component exists
    if any([street, city, state, zip_code, country]):
        vcard_parts.append(
            f"ADR:;;{escape_vcard_field(street)};{escape_vcard_field(city)};"
            f"{escape_vcard_field(state)};{escape_vcard_field(zip_code)};"
            f"{escape_vcard_field(country)}"
        )
    
    vcard_parts.append("END:VCARD")
    
    return '\n'.join(vcard_parts)
