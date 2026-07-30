import os
import hashlib
import json
import requests
import urllib.parse

# Using raw.githubusercontent or github pages url. 
# REPLACE THIS URL with the actual URL to the index.json
INDEX_URL = "https://raw.githubusercontent.com/Denmoth/CubeLauncher/main/index.json"
MODS_BASE_URL = "https://raw.githubusercontent.com/Denmoth/CubeLauncher/main/mods/"
# If using GitHub Pages, it would be "https://denmoth.github.io/CubeLauncher/index.json" and ".../mods/"

def get_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()

def sync_mods(minecraft_dir, progress_callback=None, status_callback=None):
    mods_dir = os.path.join(minecraft_dir, "mods")
    os.makedirs(mods_dir, exist_ok=True)
    
    if status_callback:
        status_callback("Fetching index...")
        
    try:
        response = requests.get(INDEX_URL, timeout=10)
        response.raise_for_status()
        index_data = response.json()
    except Exception as e:
        if status_callback:
            status_callback(f"Failed to fetch index: {e}")
        return False
        
    remote_files = index_data.get("files", {})
    
    # Check local files and delete obsolete ones
    if status_callback:
        status_callback("Checking local files...")
    
    local_files = []
    for f in os.listdir(mods_dir):
        path = os.path.join(mods_dir, f)
        if os.path.isfile(path):
            local_files.append(f)
            
    for f in local_files:
        if f not in remote_files:
            os.remove(os.path.join(mods_dir, f))
            
    # Download missing or changed files
    total_files = len(remote_files)
    processed = 0
    
    for filename, info in remote_files.items():
        local_path = os.path.join(mods_dir, filename)
        needs_download = False
        
        if not os.path.exists(local_path):
            needs_download = True
        else:
            local_hash = get_hash(local_path)
            if local_hash != info["hash"]:
                needs_download = True
                
        if needs_download:
            if status_callback:
                status_callback(f"Downloading {filename}...")
            
            # Encode filename for URL (handles spaces in mod names)
            encoded_filename = urllib.parse.quote(filename)
            file_url = MODS_BASE_URL + encoded_filename
            
            try:
                r = requests.get(file_url, stream=True)
                r.raise_for_status()
                with open(local_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            except Exception as e:
                if status_callback:
                    status_callback(f"Failed to download {filename}: {e}")
                return False
                
        processed += 1
        if progress_callback:
            progress_callback(processed / total_files)
            
    if status_callback:
        status_callback("Mods are synchronized!")
        
    return True
