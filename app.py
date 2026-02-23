"""
Flask Web Application for QR Code Generator
Runs locally on http://localhost:5000
"""
##DEV: Md Rashid Alam
##VERSION: 1.0.0
##LICENSE: MIT
##Date: 2024-06-01
##All rights reserved.

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import os
import sys
import io
import base64
import zipfile
import tempfile
import json
from datetime import datetime
from PIL import Image

# Import existing modules
from qr_utils import generate_qr, save_qr_image, build_vcard, validate_url_format, sanitize_filename
from batch_processor import validate_batch_data, process_batch_qr
import pandas as pd

def _resource_path(*parts):
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, *parts)


app = Flask(
    __name__,
    template_folder=_resource_path("templates"),
    static_folder=_resource_path("static")
)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()


@app.after_request
def add_no_cache_headers(response):
    """Prevent stale HTML/CSS/JS from being served from cache."""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

# Store generated files temporarily
TEMP_FILES = {}

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/generate_single', methods=['POST'])
def generate_single():
    """Generate a single QR code"""
    try:
        # Handle both JSON and FormData
        if request.content_type and 'multipart/form-data' in request.content_type:
            qr_data = request.form.get('data', '')
            fill_color = request.form.get('color', '#000000')
            back_color = request.form.get('bg_color', '#FFFFFF')
            error_correction_str = request.form.get('error_correction', 'Medium (15%)')
            size = int(request.form.get('size', 300))
            
            # Handle logo file
            logo_path = None
            if 'logo' in request.files:
                logo_file = request.files['logo']
                if logo_file.filename:
                    # Save temporarily
                    logo_path = os.path.join(app.config['UPLOAD_FOLDER'], f'temp_logo_{id(logo_file)}.png')
                    logo_file.save(logo_path)
        else:
            data = request.json
            qr_data = data.get('data', '')
            fill_color = data.get('color', '#000000')
            back_color = data.get('bg_color', '#FFFFFF')
            error_correction_str = data.get('error_correction', 'Medium (15%)')
            size = int(data.get('size', 300))
            logo_path = None
        
        if not qr_data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate URL if it looks like one
        if qr_data.startswith(('http://', 'https://', 'www.')):
            is_valid, message = validate_url_format(qr_data)
            if not is_valid:
                return jsonify({'error': message}), 400
        
        # Convert error correction string to constant
        from qr_utils import ERROR_CORRECT_DICT
        error_correction = ERROR_CORRECT_DICT.get(error_correction_str, ERROR_CORRECT_DICT['Medium (15%)'])
        
        # Calculate box_size from desired pixel size (minimum 5 for reliable scanning)
        box_size = max(5, round(size / 30))
        
        # Generate QR code
        qr_image = generate_qr(
            data=qr_data,
            fill_color=fill_color,
            back_color=back_color,
            error_correction=error_correction,
            logo_path=logo_path,
            box_size=box_size
        )
        
        # Clean up temporary logo
        if logo_path and os.path.exists(logo_path):
            os.remove(logo_path)
        
        if qr_image is None:
            return jsonify({'error': 'Failed to generate QR code'}), 500
        
        # Convert to base64 for preview
        buffer = io.BytesIO()
        qr_image.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        return jsonify({
            'success': True,
            'image': f'data:image/png;base64,{img_base64}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_vcard', methods=['POST'])
def generate_vcard():
    """Generate VCard QR code"""
    try:
        data = request.json
        
        # Parse full name into first and last
        full_name = data.get('full_name', '')
        name_parts = full_name.split(None, 1)  # Split on first space
        first_name = name_parts[0] if len(name_parts) > 0 else ''
        last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        # Build VCard data
        vcard_data = build_vcard(
            first_name=first_name,
            last_name=last_name,
            phone=data.get('phone', ''),
            email=data.get('email', ''),
            website=data.get('website', ''),
            company=data.get('organization', ''),
            job_title=data.get('title', '')
        )
        
        # Convert error correction
        from qr_utils import ERROR_CORRECT_DICT
        error_correction_str = data.get('error_correction', 'Medium (15%)')
        error_correction = ERROR_CORRECT_DICT.get(error_correction_str, ERROR_CORRECT_DICT['Medium (15%)'])
        
        # Calculate box_size from desired pixel size (minimum 5 for reliable scanning)
        size = int(data.get('size', 300))
        box_size = max(5, round(size / 30))
        
        # Generate QR code
        qr_image = generate_qr(
            data=vcard_data,
            fill_color=data.get('color', '#000000'),
            back_color=data.get('bg_color', '#FFFFFF'),
            error_correction=error_correction,
            box_size=box_size
        )
        
        if qr_image is None:
            return jsonify({'error': 'Failed to generate VCard QR code'}), 500
        
        # Convert to base64
        buffer = io.BytesIO()
        qr_image.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        return jsonify({
            'success': True,
            'image': f'data:image/png;base64,{img_base64}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/validate_batch', methods=['POST'])
def validate_batch():
    """Validate batch data before generation"""
    try:
        data = request.json
        rows = data.get('rows', [])
        
        if not rows:
            return jsonify({'error': 'No data provided'}), 400
        
        # Convert to DataFrame
        df = pd.DataFrame(rows)
        if 'rowId' in df.columns:
            df = df.drop(columns=['rowId'])
        
        # Ensure required columns
        if 'name' not in df.columns or 'link' not in df.columns:
            return jsonify({'error': 'Missing required columns: name, link'}), 400
        
        # Validate
        report = validate_batch_data(df)
        
        return jsonify({
            'success': True,
            'report': {
                'total_rows': report.total_rows,
                'valid_rows': report.valid_rows,
                'error_count': len(report.errors),
                'warning_count': len(report.warnings),
                'errors': report.errors,
                'warnings': report.warnings,
                'duplicate_filenames': report.duplicate_filenames,
                'invalid_urls': report.invalid_urls,
                'missing_logos': report.missing_logos,
                'too_long_data': report.too_long_data
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_batch', methods=['POST'])
def generate_batch():
    """Generate batch QR codes and return as ZIP"""
    temp_logo_paths = []  # Track temporary files for cleanup
    
    try:
        # Handle FormData
        if request.content_type and 'multipart/form-data' in request.content_type:
            rows = json.loads(request.form.get('rows', '[]'))
            options = json.loads(request.form.get('options', '{}'))
            
            # Handle default logo file
            default_logo_path = None
            if 'default_logo' in request.files:
                logo_file = request.files['default_logo']
                if logo_file.filename:
                    # Save temporarily
                    default_logo_path = os.path.join(app.config['UPLOAD_FOLDER'], f'temp_batch_logo_{id(logo_file)}.png')
                    logo_file.save(default_logo_path)
                    temp_logo_paths.append(default_logo_path)
            
            # Handle individual logo files for each row
            logo_map = {}  # Map rowId to logo path
            for key in request.files:
                if key.startswith('logo_'):
                    row_id = key.replace('logo_', '')
                    logo_file = request.files[key]
                    if logo_file.filename:
                        temp_logo_path = os.path.join(app.config['UPLOAD_FOLDER'], f'temp_row_logo_{row_id}_{id(logo_file)}.png')
                        logo_file.save(temp_logo_path)
                        logo_map[row_id] = temp_logo_path
                        temp_logo_paths.append(temp_logo_path)
            
            # Add logo paths to rows based on rowId
            for row in rows:
                row_id = str(row.get('rowId', ''))
                if row_id in logo_map:
                    row['logo_path'] = logo_map[row_id]
                else:
                    row['logo_path'] = ''
        else:
            data = request.json
            rows = data.get('rows', [])
            options = data.get('options', {})
            default_logo_path = None
        
        if not rows:
            return jsonify({'error': 'No data provided'}), 400
        
        # Convert to DataFrame
        df = pd.DataFrame(rows)
        if 'rowId' in df.columns:
            df = df.drop(columns=['rowId'])
        
        # Create temporary directory for QR codes
        temp_dir = tempfile.mkdtemp()
        
        # Convert error correction
        from qr_utils import ERROR_CORRECT_DICT
        error_correction_str = options.get('error_correction', 'Medium (15%)')
        error_correction = ERROR_CORRECT_DICT.get(error_correction_str, ERROR_CORRECT_DICT['Medium (15%)'])
        
        # Calculate box_size from desired pixel size (minimum 5 for reliable scanning)
        size = int(options.get('size', 300))
        box_size = max(5, round(size / 30))
        
        # Process batch
        successful, failed, failed_items = process_batch_qr(
            df=df,
            output_dir=temp_dir,
            error_correction=error_correction,
            fill_color=options.get('color', '#000000'),
            back_color=options.get('bg_color', '#FFFFFF'),
            default_logo_path=default_logo_path,
            output_format_key=options.get('format', 'PNG'),
            box_size=box_size
        )
        
        # Clean up temporary logo files
        for temp_logo in temp_logo_paths:
            if os.path.exists(temp_logo):
                os.remove(temp_logo)
        
        # Create ZIP file
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for filename in os.listdir(temp_dir):
                file_path = os.path.join(temp_dir, filename)
                zip_file.write(file_path, filename)
        
        zip_buffer.seek(0)
        
        # Store ZIP in memory for download
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        zip_filename = f'qr_codes_{timestamp}.zip'
        TEMP_FILES[zip_filename] = zip_buffer.getvalue()
        
        # Clean up temp directory
        for filename in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, filename))
        os.rmdir(temp_dir)
        
        return jsonify({
            'success': True,
            'successful': successful,
            'failed': failed,
            'download_url': f'/download/{zip_filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    """Download generated ZIP file"""
    if filename not in TEMP_FILES:
        return "File not found", 404
    
    file_data = TEMP_FILES[filename]
    
    # Clean up after sending
    del TEMP_FILES[filename]
    
    return send_file(
        io.BytesIO(file_data),
        mimetype='application/zip',
        as_attachment=True,
        download_name=filename
    )

@app.route('/api/download_template/<format>')
def download_template(format):
    """Download CSV or Excel template"""
    try:
        # Create template DataFrame
        template_data = {
            'name': ['example1', 'example2', 'example3'],
            'link': ['https://google.com', 'https://github.com', 'https://example.com']
        }
        df = pd.DataFrame(template_data)
        
        if format.lower() == 'csv':
            # Generate CSV
            output = io.StringIO()
            df.to_csv(output, index=False)
            output.seek(0)
            
            return send_file(
                io.BytesIO(output.getvalue().encode()),
                mimetype='text/csv',
                as_attachment=True,
                download_name='qr_batch_template.csv'
            )
        
        elif format.lower() == 'excel':
            # Generate Excel
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='QR Codes')
            output.seek(0)
            
            return send_file(
                output,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                as_attachment=True,
                download_name='qr_batch_template.xlsx'
            )
        
        else:
            return jsonify({'error': 'Invalid format. Use csv or excel'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload_csv', methods=['POST'])
def upload_csv():
    """Upload and parse CSV file"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Read CSV/Excel
        if file.filename.endswith('.csv'):
            df = pd.read_csv(file, dtype=str)
        elif file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file, dtype=str)
        else:
            return jsonify({'error': 'Unsupported file format'}), 400
        
        # Fill NaN with empty strings
        df = df.fillna('')
        
        # Convert to list of dicts
        rows = df.to_dict('records')
        
        return jsonify({
            'success': True,
            'rows': rows,
            'columns': list(df.columns)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*50)
    print("QR Code Generator - Web Interface")
    print("="*50)
    print("\nStarting server...")
    print("Open your browser to: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("="*50 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000)
