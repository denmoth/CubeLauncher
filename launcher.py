import threading
import customtkinter as ctk
import tkinter.messagebox
import auth
import github_sync
import game_runner

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class LauncherApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("CubeLauncher - 1.21.1 NeoForge")
        self.geometry("600x400")
        self.resizable(False, False)
        
        self.login_data = auth.load_session()
        self.is_ms_login = self.login_data is not None
        
        self._build_ui()
        
        # Try refreshing session if it exists
        if self.is_ms_login:
            self.status_label.configure(text="Refreshing Microsoft Session...")
            threading.Thread(target=self._refresh_session, daemon=True).start()

    def _build_ui(self):
        # Main Frame
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Title
        self.title_label = ctk.CTkLabel(self.main_frame, text="CubeLauncher", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.pack(pady=10)
        
        # Auth Section
        self.auth_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.auth_frame.pack(pady=10, fill="x", padx=40)
        
        self.tabview = ctk.CTkTabview(self.auth_frame, height=120)
        self.tabview.pack(fill="x")
        
        self.tabview.add("Offline")
        self.tabview.add("Microsoft")
        
        # Offline Tab
        self.username_entry = ctk.CTkEntry(self.tabview.tab("Offline"), placeholder_text="Username")
        self.username_entry.pack(pady=20)
        
        # Microsoft Tab
        self.ms_status_label = ctk.CTkLabel(self.tabview.tab("Microsoft"), text="Not logged in")
        self.ms_status_label.pack(pady=5)
        
        self.ms_login_btn = ctk.CTkButton(self.tabview.tab("Microsoft"), text="Login with Microsoft", command=self.start_ms_login)
        self.ms_login_btn.pack(pady=5)
        
        if self.is_ms_login and self.login_data:
            self.tabview.set("Microsoft")
            self.ms_status_label.configure(text=f"Logged in as {self.login_data.get('name', 'Unknown')}")
            
        # Play Button
        self.play_btn = ctk.CTkButton(self.main_frame, text="PLAY", font=ctk.CTkFont(size=20, weight="bold"), height=50, command=self.on_play)
        self.play_btn.pack(pady=20)
        
        # Progress and Status
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.pack(fill="x", padx=40, pady=(10,0))
        self.progress_bar.set(0)
        
        self.status_label = ctk.CTkLabel(self.main_frame, text="Ready", text_color="gray")
        self.status_label.pack(pady=5)
        
    def _refresh_session(self):
        new_data = auth.refresh_ms_login()
        if new_data:
            self.login_data = new_data
            self.after(0, lambda: self.ms_status_label.configure(text=f"Logged in as {self.login_data.get('name')}"))
            self.after(0, lambda: self.status_label.configure(text="Ready"))
        else:
            self.is_ms_login = False
            self.login_data = None
            self.after(0, lambda: self.ms_status_label.configure(text="Session expired. Please log in again."))
            self.after(0, lambda: self.status_label.configure(text="Session expired"))
            
    def start_ms_login(self):
        url = auth.get_ms_login_url()
        # Open dialog to paste URL
        dialog = ctk.CTkInputDialog(text=f"1. A browser will open.\n2. Log in to Microsoft.\n3. Copy the blank page URL you are redirected to.\n\nPlease paste the copied URL here:", title="Microsoft Login")
        # Open browser
        import webbrowser
        webbrowser.open(url)
        
        redirected_url = dialog.get_input()
        if redirected_url:
            self.status_label.configure(text="Logging in...")
            threading.Thread(target=self._process_ms_login, args=(redirected_url,), daemon=True).start()
            
    def _process_ms_login(self, url):
        try:
            data = auth.ms_login_from_url(url)
            self.login_data = data
            self.is_ms_login = True
            self.after(0, lambda: self.ms_status_label.configure(text=f"Logged in as {data.get('name')}"))
            self.after(0, lambda: self.status_label.configure(text="Ready"))
            self.after(0, lambda: self.tabview.set("Microsoft"))
        except Exception as e:
            self.after(0, lambda: self.status_label.configure(text=f"Login error: {e}"))
            
    def set_status(self, text):
        self.after(0, lambda: self.status_label.configure(text=text))
        
    def set_progress(self, value):
        self.after(0, lambda: self.progress_bar.set(value))

    def on_play(self):
        current_tab = self.tabview.get()
        if current_tab == "Offline":
            username = self.username_entry.get().strip()
            if not username:
                tkinter.messagebox.showerror("Error", "Please enter a username!")
                return
            options = auth.get_offline_options(username)
        else:
            if not self.is_ms_login or not self.login_data:
                tkinter.messagebox.showerror("Error", "Please log in with Microsoft first!")
                return
            options = auth.get_ms_options(self.login_data)
            
        self.play_btn.configure(state="disabled")
        self.progress_bar.set(0)
        
        threading.Thread(target=self._launch_sequence, args=(options,), daemon=True).start()
        
    def _launch_sequence(self, options):
        # 1. Sync mods
        mcdir = game_runner.get_minecraft_dir()
        self.set_status("Starting sync...")
        success = github_sync.sync_mods(mcdir, self.set_progress, self.set_status)
        if not success:
            self.after(0, lambda: tkinter.messagebox.showwarning("Warning", "Failed to sync mods. Proceeding anyway..."))
            
        # 2. Launch game
        success = game_runner.launch_game(options, self.set_status)
        if success:
            self.set_status("Game is running!")
            self.after(2000, self.destroy) # close launcher
        else:
            self.after(0, lambda: self.play_btn.configure(state="normal"))

if __name__ == "__main__":
    app = LauncherApp()
    app.mainloop()
