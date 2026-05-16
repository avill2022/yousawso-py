import os
from tinytag import TinyTag
from pathlib import Path
from typing import List, Dict, Optional
import json

class Video:
    """Class representing a video file with its metadata tags"""
    
    def __init__(self, file_path: str, load_tags: bool = True):
        self.src = file_path
        self.file_name = os.path.basename(file_path)
        self.file_extension = os.path.splitext(file_path)[1].lower()
        self.file_size = os.path.getsize(file_path)
        
        # Basic tags
        self.title = None
        self.artist = None
        self.album = None
        self.genre = None
        self.year = None
        self.track_number = None
        self.duration = None
        self.bitrate = None
        self.sample_rate = None
        
        # Additional metadata
        self.composer = None
        self.comment = None
        self.album_artist = None
        self.disc_number = None
        self.lyrics = None
        self.erapse_time = None
        self.cover_data = None
        self.cover_mime = None
        self.raw_tags = {}
        
        # Load tags
        if load_tags:
            self._load_tags()
    
    def _load_tags(self):
        """Load tags using tinytag"""
        try:
            tag = TinyTag.get(self.src, image=True)
            self.title = tag.title
            self.artist = tag.artist
            self.album = tag.album
            self.genre = tag.genre
            self.year = tag.year
            self.track_number = tag.track
            self.duration = tag.duration
            self.bitrate = tag.bitrate
            self.sample_rate = tag.samplerate
            self.composer = tag.composer
            self.comment = tag.comment
            self.album_artist = tag.albumartist
            self.disc_number = tag.disc
            
            image_data = tag.get_image()
            if image_data:
                self.cover_data = image_data
                self.cover_mime = 'image/jpeg'
                
        except Exception as e:
            print(f"Error loading tags for {self.src}: {e}")
            
    @classmethod
    def from_dict(cls, data: dict) -> 'Video':
        """Create a Video object from a dictionary"""
        video = cls(data['src'], load_tags=False)
        video.file_name = data.get('file_name', video.file_name)
        video.file_extension = data.get('file_extension', video.file_extension)
        video.file_size = data.get('file_size', video.file_size)
        video.title = data.get('title')
        video.artist = data.get('artist')
        video.album = data.get('album')
        video.genre = data.get('genre')
        video.year = data.get('year')
        video.track_number = data.get('track_number')
        video.duration = data.get('duration')
        video.bitrate = data.get('bitrate')
        video.sample_rate = data.get('sample_rate')
        video.composer = data.get('composer')
        video.comment = data.get('comment')
        video.album_artist = data.get('album_artist')
        video.disc_number = data.get('disc_number')
        video.lyrics = data.get('lyrics')
        return video
    
    def to_dict(self) -> Dict:
        """Convert Video object to dictionary"""
        return {
            'src': self.src,
            'file_name': self.file_name,
            'file_extension': self.file_extension,
            'file_size': self.file_size,
            'title': self.title,
            'artist': self.artist,
            'album': self.album,
            'genre': self.genre,
            'year': self.year,
            'track_number': self.track_number,
            'duration': self.duration,
            'bitrate': self.bitrate,
            'sample_rate': self.sample_rate,
            'composer': self.composer,
            'comment': self.comment,
            'album_artist': self.album_artist,
            'disc_number': self.disc_number,
            'lyrics': self.lyrics
        }
    
    def __str__(self) -> str:
        """String representation of Video object"""
        return f"Video(title='{self.title}', artist='{self.artist}', src='{self.src}')"


class VideoScanner:
    """Scanner for finding video files and extracting their metadata"""
    
    # Supported video formats
    SUPPORTED_EXTENSIONS = {
        '.mp4', '.mkv', '.avi', '.mov', '.webm'
    }
    
    def __init__(self, root_directory: str):
        self.root_directory = Path(root_directory)
        self.video_files: List[Video] = []
        self.scan_stats = {
            'total_files_scanned': 0,
            'supported_files_found': 0,
            'error_files': 0,
            'directories_scanned': 0
        }
    
    def scan(self, recursive: bool = True, extensions: Optional[set] = None) -> List[Video]:
        """
        Scan directory for video files
        
        Args:
            recursive: If True, scan subdirectories recursively
            extensions: Set of file extensions to look for (uses default if None)
        
        Returns:
            List of Video objects
        """
        if extensions is None:
            extensions = self.SUPPORTED_EXTENSIONS
        
        pattern = '**/*' if recursive else '*'
        
        for file_path in self.root_directory.glob(pattern):
            if file_path.is_file():
                # Omit any file that is within a folder named 'series' (case-insensitive)
                if 'series' in [part.lower() for part in file_path.parts]:
                    continue
                    
                self.scan_stats['total_files_scanned'] += 1
                
                if file_path.suffix.lower() in extensions:
                    try:
                        video = Video(str(file_path))
                        self.video_files.append(video)
                        self.scan_stats['supported_files_found'] += 1
                        print(f"Found: {video}")
                    except Exception as e:
                        self.scan_stats['error_files'] += 1
                        print(f"Error processing {file_path}: {e}")
            
            # Count directories (approximate for stats)
            if recursive and file_path.is_dir():
                self.scan_stats['directories_scanned'] += 1
        
        return self.video_files
        
    def load_from_json(self, input_file: str) -> bool:
        """Load scan results from JSON file"""
        if not os.path.exists(input_file):
            return False
            
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            self.scan_stats = data.get('statistics', self.scan_stats)
            self.video_files = [Video.from_dict(v_dict) for v_dict in data.get('video_files', [])]
            return True
        except Exception as e:
            print(f"Error loading {input_file}: {e}")
            return False
    
    def get_statistics(self) -> Dict:
        """Get scanning statistics"""
        return self.scan_stats
    
    def filter_by_artist(self, artist: str) -> List[Video]:
        """Filter video files by artist"""
        return [v for v in self.video_files if v.artist and artist.lower() in v.artist.lower()]
    
    def filter_by_album(self, album: str) -> List[Video]:
        """Filter video files by album"""
        return [v for v in self.video_files if v.album and album.lower() in v.album.lower()]
    
    def filter_by_genre(self, genre: str) -> List[Video]:
        """Filter video files by genre"""
        return [v for v in self.video_files if v.genre and genre.lower() in v.genre.lower()]
    
    def get_unique_artists(self) -> List[str]:
        """Get list of unique artists"""
        artists = set()
        for video in self.video_files:
            if video.artist:
                artists.add(video.artist)
        return sorted(list(artists))
    
    def get_unique_albums(self) -> List[str]:
        """Get list of unique albums"""
        albums = set()
        for video in self.video_files:
            if video.album:
                albums.add(video.album)
        return sorted(list(albums))
    
    def get_unique_genres(self) -> List[str]:
        """Get list of unique genres"""
        genres = set()
        for video in self.video_files:
            if video.genre:
                genres.add(video.genre)
        return sorted(list(genres))
    
    def get_folders_with_music(self) -> List[str]:
        """Get a list of all folders that contain at least 5 video files, including parent folders"""
        folders = set()
        
        # Normalize the root directory
        root_dir = os.path.normpath(str(self.root_directory))
        if root_dir == "" or root_dir == ".":
            root_dir = "."
            
        for video in self.video_files:
            folder = os.path.dirname(video.src)
            if not folder:
                folder = "."
                
            folder = os.path.normpath(folder)
            
            # Keep adding parent directories until we reach the root directory
            current = folder
            while True:
                folders.add(current)
                if current == root_dir or current == os.path.dirname(current):
                    break
                current = os.path.dirname(current)
                if not current:
                    current = "."
                    
        # Filter folders to only include those with at least 5 videos
        valid_folders = []
        for folder in folders:
            if len(self.get_songs_by_folder(folder)) >= 5:
                valid_folders.append(folder)
                
        return sorted(valid_folders)
    
    def get_songs_by_folder(self, folder_path: str) -> List[Video]:
        """Get all videos in the specified folder and its subfolders"""
        target_folder = os.path.abspath(folder_path)
        target_folder_norm = os.path.normpath(target_folder)
        songs_in_folder = []
        
        for video in self.video_files:
            sound_path = os.path.abspath(video.src)
            try:
                if os.path.commonpath([target_folder_norm, sound_path]) == target_folder_norm:
                    songs_in_folder.append(video)
            except ValueError:
                pass
                
        return songs_in_folder
    
    def save_to_json(self, output_file: str):
        """Save scan results to JSON file"""
        data = {
            'statistics': self.scan_stats,
            'video_files': [video.to_dict() for video in self.video_files]
        }
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Saved results to {output_file}")


def main():
    """Example usage of the VideoScanner"""
    
    # Example 1: Scan current directory
    print("=" * 60)
    print("VIDEO FILE SCANNER")
    print("=" * 60)
    
    # You can change this to any directory path
    directory_to_scan = input("Enter directory path to scan (or press Enter for current directory): ").strip()
    
    if not directory_to_scan:
        directory_to_scan = "."
    
    # Create scanner
    scanner = VideoScanner(directory_to_scan)
    
    print(f"\nScanning directory: {directory_to_scan}")
    print("Supported formats:", ', '.join(scanner.SUPPORTED_EXTENSIONS))
    print("\nScanning...")
    
    # Perform scan
    video_files = scanner.scan(recursive=True)
    
    # Display statistics
    stats = scanner.get_statistics()
    print("\n" + "=" * 60)
    print("SCAN RESULTS")
    print("=" * 60)
    print(f"Total files scanned: {stats['total_files_scanned']}")
    print(f"Supported video files found: {stats['supported_files_found']}")
    print(f"Files with errors: {stats['error_files']}")
    
    # Display found video files
    if video_files:
        print("\nFound Video Files:")
        print("-" * 60)
        for i, video in enumerate(video_files, 1):
            print(f"{i}. {video}")
            print(f"   Album: {video.album or 'N/A'}")
            print(f"   Genre: {video.genre or 'N/A'}")
            print(f"   Duration: {video.duration:.2f} seconds" if video.duration else "   Duration: N/A")
            print()
        
        # Show unique artists
        artists = scanner.get_unique_artists()
        if artists:
            print("\nUnique Artists Found:")
            for artist in artists[:10]:  # Show first 10
                print(f"  - {artist}")
            if len(artists) > 10:
                print(f"  ... and {len(artists) - 10} more")
        
        # Save to JSON
        save_choice = input("\nDo you want to save results to JSON file? (y/n): ").lower()
        if save_choice == 'y':
            output_file = "video_files_metadata.json"
            scanner.save_to_json(output_file)
    
    else:
        print("\nNo supported video files found in the specified directory.")


if __name__ == "__main__":
    # Install required library if not already installed
    try:
        import tinytag
    except ImportError:
        print("Installing required library 'tinytag'...")
        os.system("pip install tinytag")
        import tinytag
    
    main()