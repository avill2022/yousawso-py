import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import vlc
import os
import sys
import time
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scanner import VideoScanner, Video
from selecter import Selecter

class MinimalVideoPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("Yousawso - Fullscreen Player")
        self.root.geometry("1024x768")
        self.root.resizable(True, True)
        
        self.bg_color = '#000000'
        self.panel_bg = '#1e1e24'
        self.fg_color = '#ffffff'
        self.accent_color = '#00e5ff'
        
        self.root.configure(bg=self.bg_color)
        
        # VLC initialization
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        
        self.scanner = None
        self.video_folders = []
        self.current_folder = ""
        self.current_video = None
        self.folder_videos = []
        
        self.playing = False
        self.current_volume = 50
        self.player.audio_set_volume(self.current_volume)
        
        self.setup_styles()
        self.setup_ui()
        self.initial_load()
        self.update_timer()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Cyber.Horizontal.TProgressbar", 
                        background=self.accent_color,
                        troughcolor=self.bg_color, 
                        bordercolor=self.panel_bg, 
                        thickness=4)

    def setup_ui(self):
        # --- Bottom Player Bar ---
        self.bottom_bar = tk.Frame(self.root, bg=self.panel_bg, height=60)
        self.bottom_bar.pack(side='bottom', fill='x')
        self.bottom_bar.pack_propagate(False)

        # --- Video Display Area ---
        self.video_frame = tk.Frame(self.root, bg='black')
        self.video_frame.pack(fill='both', expand=True, side='top')

        btn_opts = {'bg': self.panel_bg, 'fg': self.fg_color, 'activebackground': self.bg_color, 'activeforeground': self.accent_color, 'bd': 0, 'cursor': 'hand2', 'font': ('Helvetica', 12, 'bold')}

        # Bottom Bar: Left (Load Folder)
        load_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        load_frame.pack(side='left', padx=20, pady=15)
        
        tk.Button(load_frame, text="📂 Load Folder", command=self.scan_new_folder, **btn_opts).pack(side='left')

        # Bottom Bar: Center (Folder Navigation)
        nav_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        nav_frame.pack(side='left', expand=True, fill='x', padx=20, pady=15)
        
        tk.Button(nav_frame, text="◁ Prev", command=self.prev_folder, **btn_opts).pack(side='left')
        
        self.lbl_folder_name = tk.Label(nav_frame, text="No Folder Selected", bg=self.panel_bg, fg=self.accent_color, font=('Helvetica', 14, 'bold'))
        self.lbl_folder_name.pack(side='left', expand=True)
        
        tk.Button(nav_frame, text="Next ▷", command=self.next_folder, **btn_opts).pack(side='right')

        # Bottom Bar: Right (Volume)
        vol_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        vol_frame.pack(side='right', padx=20, pady=18)
        
        tk.Button(vol_frame, text='🔉', command=self.vol_down, **btn_opts).pack(side='left', padx=5)
        self.vol_bar = ttk.Progressbar(vol_frame, length=100, mode='determinate', style="Cyber.Horizontal.TProgressbar")
        self.vol_bar.pack(side='left', padx=5)
        self.vol_bar['value'] = self.current_volume
        tk.Button(vol_frame, text='🔊', command=self.vol_up, **btn_opts).pack(side='left', padx=5)

    def hook_video_frame(self):
        if sys.platform.startswith('linux'):
            self.player.set_xwindow(self.video_frame.winfo_id())
        elif sys.platform == "win32":
            self.player.set_hwnd(self.video_frame.winfo_id())

    def initial_load(self):
        initial_dir = os.getcwd()
        self.load_root_directory(initial_dir)
        
    def load_root_directory(self, directory_path):
        self.scanner = VideoScanner(directory_path)
        
        json_path = os.path.join(directory_path, "movies.bd.json")
        if not self.scanner.load_from_json(json_path):
            self.scanner.scan(recursive=True)
            self.scanner.save_to_json(json_path)
            
        self.video_folders = self.scanner.get_folders_with_music()
            
        if not self.video_folders:
            self.lbl_folder_name.config(text="No video files found!")
            return
            
        self.current_folder = Selecter.get_current_folder(self.video_folders)
        self.load_folder_videos(auto_play=True)

    def load_folder_videos(self, auto_play=True):
        if not self.current_folder:
            return
            
        self.folder_videos = self.scanner.get_songs_by_folder(self.current_folder)
        folder_name = os.path.basename(self.current_folder)
        if len(folder_name) > 40:
            folder_name = folder_name[:37] + "..."
        self.lbl_folder_name.config(text=folder_name)
        
        if not self.folder_videos:
            self.current_video = None
            return
            
        self.current_video = Selecter.get_current_video(self.folder_videos, self.current_folder)
        
        if auto_play:
            self.play_video()

    def prev_folder(self):
        if not self.video_folders: return
        try:
            idx = self.video_folders.index(self.current_folder)
            idx = (idx - 1) % len(self.video_folders)
            self.current_folder = self.video_folders[idx]
        except ValueError:
            self.current_folder = self.video_folders[0]
            
        self.load_folder_videos(auto_play=True)

    def next_folder(self):
        if not self.video_folders: return
        try:
            idx = self.video_folders.index(self.current_folder)
            idx = (idx + 1) % len(self.video_folders)
            self.current_folder = self.video_folders[idx]
        except ValueError:
            self.current_folder = self.video_folders[0]
            
        self.load_folder_videos(auto_play=True)

    def scan_new_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.load_root_directory(folder_path)

    def play_video(self):
        if not self.current_video: return
        try:
            self.hook_video_frame()
            media = self.vlc_instance.media_new(self.current_video.src)
            self.player.set_media(media)
            self.player.play()
            
            time.sleep(0.1)
            
            if self.current_video.erapse_time:
                self.player.set_time(self.current_video.erapse_time)
                
            self.playing = True
        except Exception as e:
            print(f"Error playing video: {e}")

    def stop_video(self):
        self.player.stop()
        self.playing = False

    def next_video(self):
        if not self.folder_videos: return
        self.current_video = Selecter.get_video_randomly(self.folder_videos, self.current_folder, use_random_offset=False)
        self.stop_video()
        self.play_video()

    def vol_up(self):
        self.current_volume = min(100, self.current_volume + 10)
        self.player.audio_set_volume(self.current_volume)
        self.vol_bar['value'] = self.current_volume

    def vol_down(self):
        self.current_volume = max(0, self.current_volume - 10)
        self.player.audio_set_volume(self.current_volume)
        self.vol_bar['value'] = self.current_volume

    def update_timer(self):
        if self.playing:
            try:
                length = self.player.get_length()
                current_time = self.player.get_time()
                if length > 0 and current_time >= 0:
                    if current_time >= length - 500:
                        self.next_video()
            except Exception as e: 
                pass
        self.root.after(500, self.update_timer)

def main():
    root = tk.Tk()
    app = MinimalVideoPlayer(root)
    root.mainloop()

if __name__ == "__main__":
    main()
