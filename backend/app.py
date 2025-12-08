from flask import Flask, request, send_file, jsonify, send_from_directory
from flask_cors import CORS
from pylovepdf.ilovepdf import ILovePdf
import tempfile
import os
import shutil

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

# ⚠️ IMPORTANT: Get your keys at https://developer.ilovepdf.com/
# Free plan: 250 requests/month
ILOVEPDF_PUBLIC_KEY = os.environ.get('ILOVEPDF_PUBLIC_KEY', '')
ILOVEPDF_SECRET_KEY = os.environ.get('ILOVEPDF_SECRET_KEY', '')

@app.route('/')
def index():
    frontend_path = os.path.join(os.path.dirname(__file__), 'frontend')
    return send_from_directory(frontend_path, 'index.html')

@app.route('/health')
def health():
    return "OK"

@app.route('/compress', methods=['POST'])
def compress():
    logs = []

    if not ILOVEPDF_PUBLIC_KEY or not ILOVEPDF_SECRET_KEY:
        return jsonify({"error": "iLovePDF API keys not configured"}), 500

    file = request.files.get('file')
    logs.append(f"1. File object: {file}")
    logs.append(f"2. File type: {type(file)}")

    if not file:
        return jsonify({"error": "File not found", "logs": logs}), 400

    logs.append(f"3. Filename: {file.filename}")
    logs.append(f"4. Content type: {file.content_type}")

    if not file.filename.lower().endswith('.pdf'):
        return jsonify({"error": "PDF files only", "logs": logs}), 400

    input_path = None
    output_folder = None

    try:
        # Create temporary file for input PDF
        input_fd, input_path = tempfile.mkstemp(suffix=".pdf")
        logs.append(f"5. Temp path: {input_path}")

        try:
            # Read data from FileStorage
            file_data = file.read()
            logs.append(f"6. File data read, size: {len(file_data)} bytes")

            # Write to temporary file
            os.write(input_fd, file_data)
            os.close(input_fd)

            logs.append(f"7. File saved successfully")

            # Check saved file size
            saved_size = os.path.getsize(input_path)
            logs.append(f"8. Saved file size: {saved_size} bytes ({saved_size / 1024 / 1024:.2f} MB)")

            if saved_size == 0:
                raise Exception("File is empty after saving")

            if saved_size < 100:
                raise Exception(f"File too small: {saved_size} bytes - upload error may have occurred")
        except:
            os.close(input_fd)
            raise

        logs.append(f"9. Initializing iLovePDF...")

        # Initialize iLovePDF
        ilovepdf = ILovePdf(ILOVEPDF_PUBLIC_KEY, verify_ssl=True)

        logs.append(f"10. Creating compress task...")

        # Create compression task
        task = ilovepdf.new_task('compress')
        task.add_file(input_path)

        logs.append(f"11. File added to task")

        # Create temporary folder for result
        output_folder = tempfile.mkdtemp()
        task.set_output_folder(output_folder)

        logs.append(f"12. Output folder: {output_folder}")
        logs.append(f"13. Executing compression...")

        # Execute compression
        task.execute()

        logs.append(f"14. Compression executed, downloading result...")

        # Download result
        task.download()

        logs.append(f"15. Download complete, checking output folder...")

        # Find downloaded file in folder
        output_files = os.listdir(output_folder)
        logs.append(f"16. Files in output folder: {output_files}")

        if not output_files:
            raise Exception("File was not downloaded - folder is empty")

        output_path = os.path.join(output_folder, output_files[0])

        # Check that file exists and is not empty
        if not os.path.exists(output_path):
            raise Exception(f"File not found: {output_path}")

        output_size = os.path.getsize(output_path)
        if output_size == 0:
            raise Exception("Compressed file is empty")

        logs.append(f"17. Output file: {output_path}, size: {output_size} bytes")

        # Get size information
        original_size = os.path.getsize(input_path)
        compressed_size = output_size
        reduction = round((1 - compressed_size / original_size) * 100, 1)

        logs.append(f"18. Compression stats: {original_size} -> {compressed_size} bytes ({reduction}% reduction)")

        response = send_file(
            output_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"[Compressed] {file.filename}"
        )

        # Add headers with compression information
        response.headers['X-Original-Size'] = str(original_size)
        response.headers['X-Compressed-Size'] = str(compressed_size)
        response.headers['X-Reduction-Percent'] = str(reduction)

        logs.append(f"19. Sending response...")

        return response

    except Exception as e:
        import traceback
        logs.append(f"ERROR: {str(e)}")
        logs.append(f"TRACEBACK: {traceback.format_exc()}")
        return jsonify({"error": f"Compression error: {str(e)}", "logs": logs}), 500

    finally:
        # Clean up temporary files
        if input_path and os.path.exists(input_path):
            try:
                os.remove(input_path)
                logs.append(f"CLEANUP: Removed input file {input_path}")
            except Exception as e:
                logs.append(f"CLEANUP WARNING: Could not remove input file: {e}")

        # Clean up result folder
        if output_folder and os.path.exists(output_folder):
            try:
                shutil.rmtree(output_folder)
                logs.append(f"CLEANUP: Removed output folder {output_folder}")
            except Exception as e:
                logs.append(f"CLEANUP WARNING: Could not remove output folder: {e}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)