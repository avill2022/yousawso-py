import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import vlc
import os
import sys
import time
import io
from PIL import Image, ImageTk

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scanner import VideoScanner, Video
from selecter import Selecter

class ModernVideoPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("Yousawso Video Player")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        self.bg_color = '#121212'
        self.panel_bg = '#1e1e24'
        self.fg_color = '#ffffff'
        self.accent_color = '#00e5ff'
        self.muted_color = '#a0a0a5'
        self.hover_color = '#b829ea'
        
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
        self.paused = False
        self.repeat_mode = 'none'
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

    def create_small_art(self):
        from PIL import ImageDraw
        img = Image.new('RGB', (50, 50), color=self.bg_color)
        draw = ImageDraw.Draw(img)
        draw.rectangle([5, 5, 45, 45], outline=self.hover_color, width=2)
        draw.polygon([(25, 10), (40, 25), (25, 40), (10, 25)], outline=self.accent_color, width=2)
        return ImageTk.PhotoImage(img)

    def setup_ui(self):
        # --- Top Menu / Title ---
        top_bar = tk.Frame(self.root, bg=self.bg_color, height=40)
        top_bar.pack(fill='x', side='top')
        tk.Label(top_bar, text="▶ VIDEO BROWSER", bg=self.bg_color, fg=self.fg_color, font=('Helvetica', 12, 'bold')).pack(side='left', padx=15, pady=10)
        
        btn_opts = {'bg': self.panel_bg, 'fg': self.fg_color, 'activebackground': self.bg_color, 'activeforeground': self.accent_color, 'bd': 0, 'cursor': 'hand2'}
        tk.Button(top_bar, text="📂 SCAN NEW FOLDER", font=('Helvetica', 9, 'bold'), command=self.scan_new_folder, **btn_opts).pack(side='right', padx=15, pady=5)
        tk.Button(top_bar, text="💾 EXPORT JSON", font=('Helvetica', 9, 'bold'), command=self.export_json, **btn_opts).pack(side='right', padx=5, pady=5)

        # --- Video Display Area ---
        self.video_frame = tk.Frame(self.root, bg='black')
        self.video_frame.pack(fill='both', expand=True, padx=15, pady=(0, 10))

        # --- Bottom Player Bar ---
        self.bottom_bar = tk.Frame(self.root, bg=self.panel_bg, height=80)
        self.bottom_bar.pack(side='bottom', fill='x')
        self.bottom_bar.pack_propagate(False)
        
        # Bottom Bar: Left (Art & Info)
        info_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        info_frame.pack(side='left', padx=15, fill='y')
        
        self.default_art = self.create_small_art()
        self.art_label = tk.Label(info_frame, image=self.default_art, bg=self.panel_bg)
        self.art_label.pack(side='left', pady=10)
        
        text_frame = tk.Frame(info_frame, bg=self.panel_bg)
        text_frame.pack(side='left', padx=10, pady=10, fill='y')
        self.lbl_bottom_title = tk.Label(text_frame, text="No Video Selected", bg=self.panel_bg, fg=self.fg_color, font=('Helvetica', 10, 'bold'), anchor='w')
        self.lbl_bottom_title.pack(fill='x')
        self.lbl_bottom_artist = tk.Label(text_frame, text="-", bg=self.panel_bg, fg=self.muted_color, font=('Helvetica', 8), anchor='w')
        self.lbl_bottom_artist.pack(fill='x')
        
        # We might not have lyrics for videos, but we can keep the button
        self.btn_lyrics = tk.Button(text_frame, text="📝 Info", font=('Helvetica', 8, 'bold'), command=self.show_lyrics, **btn_opts)
        
        # Bottom Bar: Center (Controls & Progress)
        center_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        center_frame.pack(side='left', expand=True, fill='both', padx=20)
        
        ctrl_frame = tk.Frame(center_frame, bg=self.panel_bg)
        ctrl_frame.pack(pady=(12, 0))
        
        self.btn_repeat = tk.Button(ctrl_frame, text='🔁', font=('Helvetica', 14), command=self.toggle_repeat, **btn_opts)
        self.btn_repeat.pack(side='left', padx=10)
        
        self.btn_stop = tk.Button(ctrl_frame, text='⏹', font=('Helvetica', 14), command=self.stop_video, **btn_opts)
        self.btn_stop.pack(side='left', padx=10)
        
        self.btn_play = tk.Button(ctrl_frame, text='⏵', font=('Helvetica', 20), command=self.play_pause, **btn_opts)
        self.btn_play.pack(side='left', padx=10)
        
        self.btn_next = tk.Button(ctrl_frame, text='⏭', font=('Helvetica', 14), command=self.next_video, **btn_opts)
        self.btn_next.pack(side='left', padx=10)
        
        prog_frame = tk.Frame(center_frame, bg=self.panel_bg)
        prog_frame.pack(fill='x', pady=5)
        self.lbl_time_curr = tk.Label(prog_frame, text="0:00", bg=self.panel_bg, fg=self.muted_color, font=('Helvetica', 8))
        self.lbl_time_curr.pack(side='left')
        self.lbl_time_tot = tk.Label(prog_frame, text="0:00", bg=self.panel_bg, fg=self.muted_color, font=('Helvetica', 8))
        self.lbl_time_tot.pack(side='right')
        
        self.progress_bar = ttk.Progressbar(prog_frame, mode='determinate', style="Cyber.Horizontal.TProgressbar")
        self.progress_bar.pack(fill='x', padx=10, expand=True)
        self.progress_bar.bind('<Button-1>', self.seek_video)
        
        # Bottom Bar: Right (Volume)
        vol_frame = tk.Frame(self.bottom_bar, bg=self.panel_bg)
        vol_frame.pack(side='right', padx=15, pady=28)
        
        self.btn_vol_down = tk.Button(vol_frame, text='🔉', font=('Helvetica', 12), command=self.vol_down, **btn_opts)
        self.btn_vol_down.pack(side='left', padx=2)
        
        self.vol_bar = ttk.Progressbar(vol_frame, length=60, mode='determinate', style="Cyber.Horizontal.TProgressbar")
        self.vol_bar.pack(side='left', padx=5)
        self.vol_bar['value'] = self.current_volume
        
        self.btn_vol_up = tk.Button(vol_frame, text='🔊', font=('Helvetica', 12), command=self.vol_up, **btn_opts)
        self.btn_vol_up.pack(side='left', padx=2)

        # --- Main Split Area ---
        self.split_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=self.bg_color, bd=0, sashwidth=4)
        self.split_pane.pack(fill='both', expand=True, padx=15, pady=(0, 15))
        
        # Left Panel (Folders)
        left_panel = tk.Frame(self.split_pane, bg=self.panel_bg, highlightbackground=self.bg_color, highlightthickness=1)
        self.split_pane.add(left_panel, minsize=200, width=250)
        
        folder_ctrl = tk.Frame(left_panel, bg=self.panel_bg)
        folder_ctrl.pack(fill='x', pady=10, padx=10)
        tk.Button(folder_ctrl, text='◁', font=('Helvetica', 9, 'bold'), command=self.prev_folder, **btn_opts).pack(side='left')
        tk.Button(folder_ctrl, text='▷', font=('Helvetica', 9, 'bold'), command=self.next_folder, **btn_opts).pack(side='right')
        
        tk.Label(left_panel, text="Video Folders", bg=self.panel_bg, fg=self.accent_color, font=('Helvetica', 14, 'bold'), anchor='w').pack(fill='x', padx=15, pady=(10, 5))
        
        self.list_folders = tk.Listbox(left_panel, bg=self.bg_color, fg=self.fg_color, selectbackground=self.hover_color, selectforeground='white', bd=0, highlightthickness=0, font=('Helvetica', 11))
        self.list_folders.pack(fill='both', expand=True, padx=15, pady=(0, 15))
        self.list_folders.bind('<<ListboxSelect>>', self.on_folder_select)
        
        # Right Panel (Videos)
        right_panel = tk.Frame(self.split_pane, bg=self.panel_bg, highlightbackground=self.bg_color, highlightthickness=1)
        self.split_pane.add(right_panel, minsize=200)
        
        search_frame = tk.Frame(right_panel, bg=self.panel_bg)
        search_frame.pack(fill='x', padx=20, pady=(15, 0))
        
        self.entry_search = tk.Entry(search_frame, bg=self.bg_color, fg=self.fg_color, insertbackground=self.fg_color, bd=0, font=('Helvetica', 10))
        self.entry_search.pack(side='left', fill='x', expand=True, ipady=4)
        self.entry_search.bind('<Return>', self.search_videos)
        
        tk.Button(search_frame, text='🔍', bg=self.bg_color, fg=self.fg_color, bd=0, command=self.search_videos).pack(side='right', padx=(5, 0))
        
        self.lbl_folder_title = tk.Label(right_panel, text="Folder Tracks", bg=self.panel_bg, fg=self.fg_color, font=('Helvetica', 14, 'bold'), anchor='w')
        self.lbl_folder_title.pack(fill='x', padx=20, pady=15)
        
        self.list_videos = tk.Listbox(right_panel, bg=self.bg_color, fg=self.fg_color, selectbackground=self.accent_color, selectforeground='black', bd=0, highlightthickness=0, font=('Helvetica', 10))
        self.list_videos.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        self.list_videos.bind('<Double-Button-1>', self.on_video_double_click)
        self.list_videos.bind('<<ListboxSelect>>', self.on_video_single_click)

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
        
        self.list_folders.delete(0, tk.END)
        for f in self.video_folders:
            self.list_folders.insert(tk.END, os.path.basename(f) or f)
            
        if not self.video_folders:
            self.lbl_folder_title.config(text="No video files found!")
            return
            
        self.current_folder = Selecter.get_current_folder(self.video_folders)
        self.update_folder_selection()
        self.load_folder_videos(auto_play=True)

    def update_folder_selection(self):
        try:
            idx = self.video_folders.index(self.current_folder)
            self.list_folders.selection_clear(0, tk.END)
            self.list_folders.selection_set(idx)
            self.list_folders.see(idx)
        except ValueError:
            pass

    def load_folder_videos(self, auto_play=True):
        if not self.current_folder:
            return
            
        self.folder_videos = self.scanner.get_songs_by_folder(self.current_folder)
        
        self.lbl_folder_title.config(text=f"{os.path.basename(self.current_folder)} - {len(self.folder_videos)} Tracks")
        self.list_videos.delete(0, tk.END)
        
        for i, v in enumerate(self.folder_videos):
            self.list_videos.insert(tk.END, f"{i+1}   {v.title or v.file_name}")
            
        if not self.folder_videos:
            self.current_video = None
            return
            
        self.current_video = Selecter.get_current_video(self.folder_videos, self.current_folder)
        self.update_video_selection()
        self.update_file_display()
        
        if auto_play:
            self.play_video()

    def update_video_selection(self):
        if not self.current_video or not self.folder_videos:
            return
        try:
            idx = self.folder_videos.index(self.current_video)
            self.list_videos.selection_clear(0, tk.END)
            self.list_videos.selection_set(idx)
            self.list_videos.see(idx)
        except ValueError:
            pass

    def on_folder_select(self, event):
        selection = self.list_folders.curselection()
        if selection:
            idx = selection[0]
            if self.current_folder != self.video_folders[idx]:
                self.current_folder = self.video_folders[idx]
                self.load_folder_videos(auto_play=True)

    def on_video_single_click(self, event):
        pass

    def on_video_double_click(self, event):
        selection = self.list_videos.curselection()
        if selection:
            idx = selection[0]
            self.current_video = self.folder_videos[idx]
            self.update_file_display()
            self.play_video()

    def prev_folder(self):
        if not self.video_folders: return
        try:
            idx = self.video_folders.index(self.current_folder)
            idx = (idx - 1) % len(self.video_folders)
            self.current_folder = self.video_folders[idx]
        except ValueError:
            self.current_folder = self.video_folders[0]
            
        self.update_folder_selection()
        self.load_folder_videos(auto_play=True)

    def next_folder(self):
        if not self.video_folders: return
        try:
            idx = self.video_folders.index(self.current_folder)
            idx = (idx + 1) % len(self.video_folders)
            self.current_folder = self.video_folders[idx]
        except ValueError:
            self.current_folder = self.video_folders[0]
            
        self.update_folder_selection()
        self.load_folder_videos(auto_play=True)

    def scan_new_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.load_root_directory(folder_path)

    def search_videos(self, event=None):
        query = self.entry_search.get().lower()
        if not query:
            if getattr(self, 'current_folder', '') == "Search_Results":
                self.current_folder = getattr(self, '_previous_folder', self.video_folders[0] if self.video_folders else "")
            self.load_folder_videos(auto_play=False)
            return
            
        if not self.scanner or not self.scanner.video_files:
            return
            
        if getattr(self, 'current_folder', '') != "Search_Results":
            self._previous_folder = self.current_folder
            
        results = []
        for video in self.scanner.video_files:
            title = (video.title or video.file_name).lower()
            artist = (video.artist or "").lower()
            if query in title or query in artist:
                results.append(video)
                
        self.folder_videos = results
        self.current_folder = "Search_Results"
        
        self.lbl_folder_title.config(text=f"Search: '{query}' - {len(self.folder_videos)} Tracks")
        self.list_videos.delete(0, tk.END)
        
        for i, v in enumerate(self.folder_videos):
            self.list_videos.insert(tk.END, f"{i+1}   {v.title or v.file_name}")

    def export_json(self):
        if not self.scanner:
            messagebox.showinfo("Export", "No files scanned to export.")
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Save Data as JSON"
        )
        
        if file_path:
            try:
                self.scanner.save_to_json(file_path)
                messagebox.showinfo("Success", f"Data exported successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Could not save JSON: {e}")

    def update_file_display(self):
        if self.current_video:
            title = self.current_video.title or Path(self.current_video.file_name).stem
            if len(title) > 35: title = title[:32] + "..."
            self.lbl_bottom_title.config(text=title)
            
            artist = self.current_video.artist or "Unknown Artist"
            self.lbl_bottom_artist.config(text=artist[:35])
            
            if self.current_video.duration:
                self.lbl_time_tot.config(text=self.format_time(int(self.current_video.duration)))
            else:
                self.lbl_time_tot.config(text="0:00")

            if getattr(self.current_video, 'comment', None):
                self.btn_lyrics.pack(anchor='w', pady=(2, 0))
            else:
                self.btn_lyrics.pack_forget()

            # Update album art if possible
            if getattr(self.current_video, 'cover_data', None):
                try:
                    image_data = io.BytesIO(self.current_video.cover_data)
                    img = Image.open(image_data)
                    img = img.resize((50, 50), Image.Resampling.LANCZOS)
                    self.album_cover_img = ImageTk.PhotoImage(img)
                    self.art_label.config(image=self.album_cover_img)
                except Exception as e:
                    self.art_label.config(image=self.default_art)
            else:
                self.art_label.config(image=self.default_art)

    def play_video(self):
        if not self.current_video: return
        try:
            self.hook_video_frame()
            media = self.vlc_instance.media_new(self.current_video.src)
            self.player.set_media(media)
            self.player.play()
            
            # VLC requires a small delay to start parsing duration
            time.sleep(0.1)
            
            if self.current_video.erapse_time:
                self.player.set_time(self.current_video.erapse_time)
                
            self.playing = True
            self.paused = False
            self.btn_play.config(text='⏸')
            self.update_video_selection()
            self.update_file_display()
        except Exception as e:
            messagebox.showerror("Error", f"Could not play file: {e}")

    def play_pause(self):
        if not self.current_video: return
        if not self.playing:
            if self.paused:
                self.player.play()
                self.paused = False
                self.playing = True
                self.btn_play.config(text='⏸')
            else:
                self.play_video()
        else:
            self.pause_video()

    def pause_video(self):
        if self.playing:
            self.player.pause()
            self.paused = True
            self.playing = False
            self.btn_play.config(text='⏵')

    def stop_video(self):
        self.player.stop()
        self.playing = False
        self.paused = False
        self.btn_play.config(text='⏵')
        self.progress_bar['value'] = 0
        self.lbl_time_curr.config(text="0:00")

    def next_video(self):
        if not self.folder_videos: return
        self.current_video = Selecter.get_video_randomly(self.folder_videos, self.current_folder)
        self.stop_video()
        self.play_video()

    def seek_video(self, event):
        if self.playing or self.paused:
            x = event.x
            width = self.progress_bar.winfo_width()
            if width > 0:
                ratio = x / width
                length = self.player.get_length()
                if length > 0:
                    self.player.set_time(int(ratio * length))

    def toggle_repeat(self):
        modes = ['none', 'one', 'all']
        self.repeat_mode = modes[(modes.index(self.repeat_mode) + 1) % len(modes)]
        if self.repeat_mode == 'none':
            self.btn_repeat.config(fg=self.fg_color)
        else:
            self.btn_repeat.config(fg=self.accent_color)

    def vol_up(self):
        self.current_volume = min(100, self.current_volume + 10)
        self.player.audio_set_volume(self.current_volume)
        self.vol_bar['value'] = self.current_volume

    def vol_down(self):
        self.current_volume = max(0, self.current_volume - 10)
        self.player.audio_set_volume(self.current_volume)
        self.vol_bar['value'] = self.current_volume

    def update_timer(self):
        if self.playing and not self.paused:
            try:
                length = self.player.get_length()
                current_time = self.player.get_time()
                if length > 0 and current_time >= 0:
                    self.progress_bar['value'] = (current_time / length) * 100
                    self.lbl_time_curr.config(text=self.format_time(current_time // 1000))
                    
                    if current_time >= length - 500:
                        if self.repeat_mode == 'one':
                            self.play_video()
                        else:
                            self.current_video = Selecter.get_video_randomly(self.folder_videos, self.current_folder, use_random_offset=False)
                            self.play_video()
            except: pass
        self.root.after(500, self.update_timer)

    def show_lyrics(self):
        if not self.current_video or not getattr(self.current_video, 'comment', None):
            return
            
        lyrics_window = tk.Toplevel(self.root)
        lyrics_window.title(f"Info - {self.current_video.title or self.current_video.file_name}")
        lyrics_window.geometry("400x500")
        lyrics_window.configure(bg=self.bg_color)
        
        scrollbar = tk.Scrollbar(lyrics_window)
        scrollbar.pack(side='right', fill='y')
        
        text_widget = tk.Text(lyrics_window, bg=self.bg_color, fg=self.fg_color, 
                             font=('Helvetica', 11), wrap='word', padx=20, pady=20,
                             yscrollcommand=scrollbar.set)
        text_widget.pack(fill='both', expand=True)
        scrollbar.config(command=text_widget.yview)
        
        text_widget.insert('1.0', self.current_video.comment)
        text_widget.config(state='disabled')

    def format_time(self, seconds):
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m}:{s:02d}"

def main():
    root = tk.Tk()
    app = ModernVideoPlayer(root)
    root.mainloop()

if __name__ == "__main__":
    main()