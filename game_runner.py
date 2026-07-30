import os
import subprocess
import requests
import minecraft_launcher_lib

MINECRAFT_VERSION = "1.21.1"
NEOFORGE_VERSION = "21.1.70"
INSTALLER_URL = f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{NEOFORGE_VERSION}/neoforge-{NEOFORGE_VERSION}-installer.jar"

def get_minecraft_dir():
    # Use standard minecraft directory or custom
    # For a custom launcher, using the default .minecraft is usually fine
    # but to avoid corrupting vanilla, let's use .cubelauncher
    appdata = os.getenv("APPDATA")
    if appdata:
        return os.path.join(appdata, ".cubelauncher")
    return minecraft_launcher_lib.utils.get_minecraft_directory().replace(".minecraft", ".cubelauncher")

def install_neoforge(minecraft_dir, status_callback=None):
    if status_callback: status_callback("Checking NeoForge installation...")
    
    versions_dir = os.path.join(minecraft_dir, "versions")
    os.makedirs(versions_dir, exist_ok=True)
    
    # Check if installed
    installed_versions = os.listdir(versions_dir)
    target_version_id = None
    for v in installed_versions:
        if "neoforge" in v.lower() and NEOFORGE_VERSION in v:
            target_version_id = v
            break
            
    if target_version_id:
        return target_version_id
        
    if status_callback: status_callback("Downloading NeoForge installer...")
    installer_path = os.path.join(minecraft_dir, "neoforge-installer.jar")
    try:
        r = requests.get(INSTALLER_URL, stream=True)
        r.raise_for_status()
        with open(installer_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    except Exception as e:
        if status_callback: status_callback(f"Failed to download installer: {e}")
        return None
        
    if status_callback: status_callback("Installing NeoForge... (Wait ~1-2 mins)")
    try:
        # Run java installer silently
        subprocess.run(
            ["java", "-jar", installer_path, "--installClient", minecraft_dir], 
            check=True, 
            capture_output=True
        )
    except subprocess.CalledProcessError as e:
        if status_callback: status_callback(f"Installation failed. Is Java installed? Error: {e.stderr.decode('utf-8', errors='ignore')}")
        return None
        
    if os.path.exists(installer_path):
        os.remove(installer_path)
        
    # Find the new version folder
    installed_versions = os.listdir(versions_dir)
    for v in installed_versions:
        if "neoforge" in v.lower() and NEOFORGE_VERSION in v:
            return v
            
    if status_callback: status_callback("NeoForge installed, but folder not found!")
    return None

def launch_game(options, status_callback=None):
    minecraft_dir = get_minecraft_dir()
    
    # 1. Install vanilla (NeoForge installer might need it, or we do it just in case)
    if status_callback: status_callback("Verifying vanilla Minecraft...")
    minecraft_launcher_lib.install.install_minecraft_version(MINECRAFT_VERSION, minecraft_dir)
    
    # 2. Install NeoForge
    version_id = install_neoforge(minecraft_dir, status_callback)
    if not version_id:
        return False
        
    # 3. Get launch command
    if status_callback: status_callback("Preparing to launch...")
    try:
        command = minecraft_launcher_lib.command.get_minecraft_command(version_id, minecraft_dir, options)
    except Exception as e:
        if status_callback: status_callback(f"Launch error: {e}")
        return False
        
    if status_callback: status_callback("Starting game process...")
    # Hide window on windows
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        
    subprocess.Popen(command, startupinfo=startupinfo, cwd=minecraft_dir)
    return True
