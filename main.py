from flask import Flask, request, send_file, jsonify
from PyPDF2 import PdfMerger
import requests
import io
from datetime import datetime
import json
import os

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'ok',
        'service': 'PDF Merger',
        'timestamp': datetime.now().isoformat()
    }), 200

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'service': 'Unicommerce PDF Merger',
        'status': 'running',
        'endpoints': {
            '/merge-pdfs': 'POST',
            '/health': 'GET'
        }
    }), 200

@app.route('/merge-pdfs', methods=['POST'])
def merge_pdfs():
    try:
        if request.is_json:
            data = request.json
        else:
            raw_data = request.get_data(as_text=True)
            try:
                data = json.loads(raw_data)
            except:
                return jsonify({'error': 'Invalid JSON'}), 400
        
        channel = data.get('channel', 'UNKNOWN')
        labels = data.get('labels', [])
        
        if isinstance(labels, dict):
            labels = [labels]
        
        if not labels:
            return jsonify({'error': 'No labels provided'}), 400
        
        print(f"✓ Processing {len(labels)} labels for {channel}")
        
        merger = PdfMerger()
        successful = 0
        
        for idx, label in enumerate(labels):
            url = label.get('shippingLabelLink')
            if not url:
                continue
            
            try:
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()
                merger.append(io.BytesIO(resp.content))
                successful += 1
                print(f"✓ Added PDF {idx+1}")
            except Exception as e:
                print(f"✗ Error PDF {idx+1}: {e}")
                continue
        
        if successful == 0:
            return jsonify({'error': 'No PDFs merged'}), 400
        
        output = io.BytesIO()
        merger.write(output)
        output.seek(0)
        merger.close()
        
        print(f"✓ Merged {successful} PDFs successfully")
        
        filename = f"{datetime.now().strftime('%d-%m-%Y')}-{channel}-Labels.pdf"
        
        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port, debug=False)
