import os
import time
import zipfile
import io
import shutil
import mimetypes
from datetime import datetime
from flask import Flask, request, render_template_string, redirect, url_for, send_file, send_from_directory
from werkzeug.utils import secure_filename
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)

# --- Configuration ---
UPLOAD_FOLDER = 'vault_files'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
MAX_AGE_SECONDS = 24 * 60 * 60 

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# --- Auto-Cleanup ---
def cleanup_old_files():
    now = time.time()
    for item in os.listdir(UPLOAD_FOLDER):
        path = os.path.join(UPLOAD_FOLDER, item)
        if (now - os.path.getctime(path)) > MAX_AGE_SECONDS:
            if os.path.isdir(path): shutil.rmtree(path)
            else: os.remove(path)

scheduler = BackgroundScheduler()
scheduler.add_job(func=cleanup_old_files, trigger="interval", minutes=30)
scheduler.start()

# --- UI Template ---
HTML_TEMPLATE = '''
<!doctype html>
<html>
<head>
    <title>CodeX Vault</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        :root { --radium: #39ff14; --bg: #080808; --dim: rgba(255,255,255,0.1); }
        body { margin: 0; background: var(--bg); color: white; font-family: 'Segoe UI', sans-serif; display: flex; justify-content: center; min-height: 100vh; }
        .glow { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: radial-gradient(600px circle at var(--x) var(--y), rgba(57, 255, 20, 0.15), transparent 40%); z-index: -1; pointer-events: none; }
        .card { width: 90%; max-width: 750px; padding: 40px 0; display: flex; flex-direction: column; }
        
        h1 { color: var(--radium); text-align: center; text-transform: uppercase; letter-spacing: 4px; margin-bottom: 30px; font-weight: 900; text-shadow: 0 0 10px rgba(57, 255, 20, 0.3); }

        .upload-section { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 30px; }
        .up-box { border: 1px solid var(--dim); padding: 20px; text-align: center; border-radius: 8px; cursor: pointer; transition: 0.3s; background: rgba(255,255,255,0.02); }
        .up-box:hover { border-color: var(--radium); background: rgba(57, 255, 20, 0.05); }

        .entry { background: rgba(255,255,255,0.03); border: 1px solid var(--dim); padding: 12px 18px; border-radius: 8px; display: flex; align-items: center; margin-bottom: 10px; }
        .entry:hover { border-color: rgba(57, 255, 20, 0.4); }
        
        .entry-info { flex-grow: 1; display: flex; flex-direction: column; min-width: 0; }
        .name-wrapper { display: flex; align-items: center; gap: 8px; }
        .entry-name { font-weight: 600; color: #fff; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .share-icon { cursor: pointer; font-size: 14px; color: var(--radium); opacity: 0.5; transition: 0.2s; }
        .share-icon:hover { opacity: 1; transform: scale(1.2); }
        .entry-meta { font-size: 11px; color: #888; margin-top: 2px; }

        .actions { display: flex; gap: 8px; }
        .btn { padding: 6px 12px; border-radius: 4px; text-decoration: none; font-size: 11px; font-weight: bold; border: 1px solid #444; color: #ccc; background: transparent; transition: 0.2s; }
        .btn:hover { border-color: var(--radium); color: var(--radium); }
        .btn-view { border-color: var(--radium); color: var(--radium); }
        .btn-del { border-color: #444; color: #666; }
        .btn-del:hover { border-color: #ff4d4d; color: #ff4d4d; }
        
        .footer { text-align: center; margin-top: 40px; font-size: 12px; color: #555; letter-spacing: 1px; }
        .footer b { color: var(--radium); opacity: 0.8; }

        #toast { visibility: hidden; min-width: 150px; background-color: var(--radium); color: #000; text-align: center; border-radius: 4px; padding: 8px; position: fixed; z-index: 100; bottom: 30px; font-size: 12px; font-weight: bold; }
        #toast.show { visibility: visible; animation: fadein 0.5s, fadeout 0.5s 2.5s; }
        @keyframes fadein { from {bottom: 0; opacity: 0;} to {bottom: 30px; opacity: 1;} }
        @keyframes fadeout { from {bottom: 30px; opacity: 1;} to {bottom: 0; opacity: 0;} }

        .hidden { display: none; }
    </style>
</head>
<body>
    <div id="toast">Link Copied!</div>
    <div class="glow"></div>
    <div class="card">
        <h1>☢️ CodeX VAULT</h1>

        <div class="upload-section">
            <div class="up-box" onclick="document.getElementById('file-in').click()">
                <div style="font-size: 20px;">📄</div>
                <div style="font-size: 15px; margin-top: 15px; font-weight: bold;">ADD FILES</div>
                <form method="post" action="/upload" enctype="multipart/form-data" id="file-form" class="hidden">
                    <input type="file" name="files" id="file-in" multiple onchange="this.form.submit()">
                </form>
            </div>
            <div class="up-box" onclick="document.getElementById('folder-in').click()">
                <div style="font-size: 20px;">📂</div>
                <div style="font-size: 15px; margin-top: 15px; font-weight: bold;">ADD FOLDER</div>
                <form method="post" action="/upload" enctype="multipart/form-data" id="folder-form" class="hidden">
                    <input type="file" name="files" id="folder-in" webkitdirectory directory onchange="this.form.submit()">
                </form>
            </div>
        </div>

        <div id="items">
            {% for item in items %}
            <div class="entry">
                <div style="font-size: 20px; margin-right: 15px;">{{ item.icon }}</div>
                <div class="entry-info">
                    <div class="name-wrapper">
                        <span class="entry-name">{{ item.name }}</span>
                        <span class="share-icon" title="Copy Share Link" onclick="copyLink('{{ item.link }}')">🔗</span>
                    </div>
                    <span class="entry-meta">{{ item.size }} • {{ item.time }}</span>
                </div>
                <div class="actions">
                    {% if item.is_dir %}
                        <a href="/download_dir/{{ item.name }}" class="btn">DOWNLOAD</a>
                    {% else %}
                        <a href="/view/{{ item.name }}" target="_blank" class="btn btn-view">VIEW</a>
                        <a href="/download_file/{{ item.name }}" class="btn">DOWNLOAD</a>
                    {% endif %}
                    <a href="/delete/{{ item.name }}" class="btn btn-del">✕</a>
                </div>
            </div>
            {% endfor %}
        </div>

        <div class="footer">
            Developed by <b>Ajay Kumar Prajapati</b>
        </div>
    </div>

    <script>
        document.addEventListener('mousemove', e => {
            document.body.style.setProperty('--x', e.clientX + 'px');
            document.body.style.setProperty('--y', e.clientY + 'px');
        });

        function copyLink(url) {
            const fullUrl = window.location.origin + url;
            navigator.clipboard.writeText(fullUrl).then(() => {
                const t = document.getElementById("toast");
                t.className = "show";
                setTimeout(() => { t.className = ""; }, 3000);
            });
        }
    </script>
</body>
</html>
'''

# --- Backend Logic ---

def get_item_info(name):
    path = os.path.join(UPLOAD_FOLDER, name)
    is_dir = os.path.isdir(path)
    
    if is_dir:
        size_bytes = sum(os.path.getsize(os.path.join(r, f)) for r, d, fs in os.walk(path) for f in fs)
        icon = "📂"
        link = url_for('download_dir', name=name)
    else:
        size_bytes = os.path.getsize(path)
        icon = "📄"
        ext = name.lower().split('.')[-1]
        if ext in ['jpg', 'png', 'gif', 'webp']: icon = "🖼️"
        elif ext in ['mp4', 'mov', 'webm']: icon = "🎬"
        link = url_for('download_file', name=name)

    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024: break
        size_bytes /= 1024
    
    return {
        'name': name, 'is_dir': is_dir, 'icon': icon,
        'size': f"{size_bytes:.1f}{unit}", 'link': link,
        'time': datetime.fromtimestamp(os.path.getctime(path)).strftime('%H:%M')
    }

@app.route('/')
def index():
    raw_items = os.listdir(UPLOAD_FOLDER) if os.path.exists(UPLOAD_FOLDER) else []
    items = [get_item_info(name) for name in raw_items]
    items.sort(key=lambda x: os.path.getctime(os.path.join(UPLOAD_FOLDER, x['name'])), reverse=True)
    return render_template_string(HTML_TEMPLATE, items=items)

@app.route('/upload', methods=['POST'])
def upload():
    files = request.files.getlist('files')
    if not files or not files[0].filename:
        return redirect(url_for('index'))

    first_name = files[0].filename
    if '/' in first_name:
        folder_name = secure_filename(first_name.split('/')[0])
        target_path = os.path.join(UPLOAD_FOLDER, folder_name)
        os.makedirs(target_path, exist_ok=True)
        for f in files:
            fname = secure_filename(os.path.basename(f.filename))
            f.save(os.path.join(target_path, fname))
    else:
        for f in files:
            f.save(os.path.join(UPLOAD_FOLDER, secure_filename(f.filename)))
    return redirect(url_for('index'))

@app.route('/view/<name>')
def view_file(name):
    return send_from_directory(UPLOAD_FOLDER, name)

@app.route('/download_file/<name>')
def download_file(name):
    return send_from_directory(UPLOAD_FOLDER, name, as_attachment=True)

@app.route('/download_dir/<name>')
def download_dir(name):
    path = os.path.join(UPLOAD_FOLDER, secure_filename(name))
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(path):
            for file in files:
                file_path = os.path.join(root, file)
                zf.write(file_path, arcname=os.path.relpath(file_path, path))
    memory_file.seek(0)
    return send_file(memory_file, mimetype='application/zip', as_attachment=True, download_name=f"{name}.zip")

@app.route('/delete/<name>')
def delete(name):
    path = os.path.join(UPLOAD_FOLDER, secure_filename(name))
    if os.path.isdir(path): shutil.rmtree(path)
    else: os.remove(path)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)