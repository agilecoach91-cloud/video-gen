"""
Video Generator Web App - Replit Version
Run on Replit: https://replit.com

1. Create a new Python repl
2. Copy this file as main.py
3. Create templates/index.html with the HTML content
4. Add requirements.txt
5. Click Run
"""

import os
import json
import uuid
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import threading

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'output')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'bmp', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_files():
    if 'images' not in request.files:
        return jsonify({'error': 'No images uploaded'}), 400

    files = request.files.getlist('images')
    uploaded = []
    session_id = str(uuid.uuid4())
    session_folder = os.path.join(UPLOAD_FOLDER, session_id)
    os.makedirs(session_folder, exist_ok=True)

    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(session_folder, filename)
            file.save(filepath)
            uploaded.append({
                'filename': filename,
                'path': filepath,
                'url': f'/files/{session_id}/{filename}'
            })

    return jsonify({'session_id': session_id, 'files': uploaded, 'count': len(uploaded)})

@app.route('/files/<session_id>/<filename>')
def get_file(session_id, filename):
    return send_from_directory(os.path.join(UPLOAD_FOLDER, session_id), filename)

@app.route('/generate', methods=['POST'])
def generate_video():
    data = request.json
    session_id = data.get('session_id')
    images = data.get('images', [])
    settings = data.get('settings', {})

    if not images:
        return jsonify({'error': 'No images configured'}), 400

    # Create video using FFmpeg-based approach (more reliable on Replit)
    output_filename = f"video_{session_id}.mp4"
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)

    # Build FFmpeg command
    image_paths = [img['path'] for img in images]
    durations = [img['duration'] for img in images]

    # Simple approach: concatenate images with crossfades
    # For Replit, we'll use a simpler moviepy approach
    def run_generator():
        try:
            from moviepy.editor import ImageClip, CompositeVideoClip, concatenate_videoclips

            clips = []
            current_time = 0
            transition = settings.get('transition_duration', 1.0)

            for i, img in enumerate(images):
                clip = ImageClip(img['path'], duration=img['duration'])
                clip = clip.resize((settings.get('width', 1920), settings.get('height', 1080)))

                if i > 0:
                    clip = clip.crossfadein(transition)

                clip = clip.with_start(current_time)
                clips.append(clip)
                current_time += img['duration']

            final = CompositeVideoClip(clips)
            final.write_videofile(output_path, fps=settings.get('fps', 30), codec='libx264')
        except Exception as e:
            print(f"Error: {e}")

    thread = threading.Thread(target=run_generator)
    thread.start()

    return jsonify({'status': 'processing', 'output_url': f'/output/{output_filename}', 'session_id': session_id})

@app.route('/output/<filename>')
def get_output(filename):
    return send_from_directory(OUTPUT_FOLDER, filename)

@app.route('/status/<session_id>')
def get_status(session_id):
    output_path = os.path.join(OUTPUT_FOLDER, f"video_{session_id}.mp4")
    if os.path.exists(output_path):
        return jsonify({'status': 'complete', 'url': f'/output/video_{session_id}.mp4'})
    return jsonify({'status': 'processing'})

if __name__ == '__main__':
    print("\n" + "="*50)
    print("Video Generator Web Interface")
    print("="*50)
    print(f"Open: https://{os.environ.get('REPL_SLUG', 'localhost')}.{os.environ.get('REPL_OWNER', 'localhost')}.repl.co")
    print("Or use the built-in Replit preview\n")
    app.run(host='0.0.0.0', port=5000)
