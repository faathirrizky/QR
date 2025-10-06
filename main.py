"""
Flask QR Code Generator Web App
A web-based URL to QR code generator

Required installation:
pip install flask qrcode pillow
"""

from flask import Flask, render_template, request, send_file, jsonify, url_for
import qrcode
import os
import io
import base64
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'qr_codes'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def validate_url(url):
    """Clean up the URL without adding protocol."""
    return url.strip()

def get_domain_name(url):
    """Extract clean domain name for filename."""
    try:
        # Remove protocols if present
        clean_url = url.replace('https://', '').replace('http://', '')
        clean_url = clean_url.replace('www.', '')
        domain = clean_url.split('/')[0]
        domain = domain.split(':')[0]
        # Keep only letters, numbers, and hyphens
        domain = ''.join(c if c.isalnum() or c == '-' else '_' for c in domain)
        return domain if domain else "qr_code"
    except:
        return "qr_code"

def generate_qr_code_image(url):
    """Generate QR code image and return as base64 string and file path."""
    # Clean the URL
    formatted_url = validate_url(url)
    
    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    
    qr.add_data(formatted_url)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Create filename
    domain = get_domain_name(formatted_url)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{domain}_{timestamp}.png"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    # Save image to file
    img.save(filepath)
    
    # Convert image to base64 for web display
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
    
    return {
        'base64': img_base64,
        'filename': filename,
        'filepath': filepath,
        'url': formatted_url
    }

@app.route('/')
def index():
    """Main page with QR code generator form."""
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate_qr():
    """Generate QR code from submitted URL."""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'Please enter a URL!'}), 400
        
        # Generate QR code
        qr_data = generate_qr_code_image(url)
        
        return jsonify({
            'success': True,
            'image': qr_data['base64'],
            'filename': qr_data['filename'],
            'url': qr_data['url'],
            'download_url': url_for('download_qr', filename=qr_data['filename'])
        })
        
    except Exception as e:
        return jsonify({'error': f'Error creating QR code: {str(e)}'}), 500

@app.route('/download/<filename>')
def download_qr(filename):
    """Download QR code file."""
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True, download_name=filename)
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'error': f'Error downloading file: {str(e)}'}), 500

@app.template_global()
def static_url(filename):
    """Generate static file URLs."""
    return url_for('static', filename=filename)

if __name__ == '__main__':
    print("🔗 Flask QR Code Generator Starting...")
    print("📱 Open your browser and go to: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000) 