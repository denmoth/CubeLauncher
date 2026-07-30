import os
import json
import urllib.parse
import minecraft_launcher_lib

CLIENT_ID = "00000000402b5328"
REDIRECT_URI = "https://login.live.com/oauth20_desktop.srf"
SESSION_FILE = "local_account.json"

def get_offline_options(username):
    """Returns options dict for offline launch."""
    return {
        "username": username,
        "uuid": "00000000-0000-0000-0000-000000000000",
        "token": ""
    }

def get_ms_login_url():
    """Returns the URL the user needs to visit to log in."""
    return minecraft_launcher_lib.microsoft_account.get_login_url(CLIENT_ID, REDIRECT_URI)

def extract_auth_code(url):
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    if 'code' in params:
        return params['code'][0]
    return None

def ms_login_from_url(url):
    """Completes the Microsoft login given the redirected URL."""
    code = extract_auth_code(url)
    if not code:
        raise ValueError("Invalid URL: No authorization code found.")
    
    login_data = minecraft_launcher_lib.microsoft_account.complete_login(CLIENT_ID, None, REDIRECT_URI, code)
    save_session(login_data)
    return login_data

def refresh_ms_login():
    """Attempts to refresh an existing Microsoft session. Returns login_data or None."""
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                data = json.load(f)
            if "refresh_token" in data:
                # complete_refresh signature: client_id, client_secret, redirect_uri, refresh_token
                new_data = minecraft_launcher_lib.microsoft_account.complete_refresh(CLIENT_ID, None, REDIRECT_URI, data["refresh_token"])
                save_session(new_data)
                return new_data
        except Exception as e:
            print(f"Failed to refresh session: {e}")
    return None

def save_session(login_data):
    # login_data is a dict (or dict-like object)
    # We store it as json
    with open(SESSION_FILE, "w") as f:
        # Convert to dict in case it's a typed dict or object
        json.dump(dict(login_data), f)

def load_session():
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                return json.load(f)
        except:
            return None
    return None

def get_ms_options(login_data):
    """Converts the login data into options for launching Minecraft."""
    return {
        "username": login_data.get("name"),
        "uuid": login_data.get("id"),
        "token": login_data.get("access_token")
    }
