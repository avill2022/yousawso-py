import os
import json
import random
import time
from typing import List

# Assume Sound is imported from scanner if needed for type hinting, 
# but we can use 'any' or forward reference if not directly imported here.
from scanner import Video

class Selecter:
    """Class containing rules for selecting a video by folder."""

    @staticmethod
    def get_video_randomly(videos: List[Video], folder_path: str, use_random_offset: bool = True) -> Video:
        """
        Selects a video from a list of videos based on history stored in a JSON file
        in the specified folder.

        Args:
            videos: List of Video objects available in the folder.
            folder_path: The path to the folder.

        Returns:
            The selected Video object.
        """
        if not videos:
            return None

        # Extract the base folder name
        folder_name = os.path.basename(os.path.normpath(folder_path))
        if not folder_name or folder_name == ".":
            # Fallback if folder_path is somehow the root directory
            folder_name = "root"

        # Define path for the history json file
        json_file_path = os.path.join(folder_path, f"{folder_name}.json")

        data = {
            "current": {
                "video": "",
                "time": ""
            },
            "selected": []
        }

        # Check if history file exists
        if os.path.exists(json_file_path):
            try:
                with open(json_file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                    if "selected" in file_data:
                        data["selected"] = file_data["selected"]
                    if "current" in file_data:
                        data["current"] = file_data["current"]
            except (json.JSONDecodeError, IOError):
                # If there's an error reading it, we'll just start fresh
                pass

        # Filter out videos that have already been played
        available_videos = [v for v in videos if v.file_name not in data["selected"]]

        # 1. If all videos were selected (or no videos are available), restart the JSON history
        if not available_videos:
            data["selected"] = []
            available_videos = videos.copy()

        # 2. Select one random video from the available (not selected) videos
        chosen_video = random.choice(available_videos)

        # Generate a random offset between 0 and half of the duration
        random_offset_ms = 0
        if use_random_offset and chosen_video.duration:
            random_offset_ms = random.randint(0, int(chosen_video.duration * 1000 / 2))

        # Update the JSON data
        data["selected"].append(chosen_video.file_name)
        data["current"] = {
            "video": chosen_video.file_name,
            # Subtract the offset so when the diff is calculated it acts as elapsed time
            "time": str(int(time.time() * 1000) - random_offset_ms)
        }

        # Save the updated data back to the JSON file
        try:
            with open(json_file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save selection history to {json_file_path}: {e}")

        # Set the erapse_time to the random offset instead of the current epoch time
        chosen_video.erapse_time = random_offset_ms
        return chosen_video

    @staticmethod
    def get_current_video(videos: List[Video], folder_path: str) -> Video:
        """
        Gets the current video from the folder's JSON history. 
        If not found, falls back to get_video_randomly.
        """
        if not videos:
            return None

        folder_name = os.path.basename(os.path.normpath(folder_path))
        if not folder_name or folder_name == ".":
            folder_name = "root"

        json_file_path = os.path.join(folder_path, f"{folder_name}.json")

        if os.path.exists(json_file_path):
            try:
                with open(json_file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                    if "current" in file_data:
                        current_video_name = file_data["current"].get("video")
                        video_played_at = file_data["current"].get("time")
                        
                        if current_video_name:
                            for video in videos:
                                if video.file_name == current_video_name:
                                    if video_played_at:
                                        try:
                                            #the time when the video was played is allways less than the current time so..
                                            diff = int(time.time() * 1000) - int(video_played_at)
                                            video.erapse_time = diff
                                            dur = int(video.duration * 1000)
                                            if(diff > dur):
                                                if((diff - dur)>15000):
                                                    return Selecter.get_video_randomly(videos, folder_path, use_random_offset=True)
                                                else:
                                                    return Selecter.get_video_randomly(videos, folder_path ,use_random_offset=False)
                                        except ValueError:
                                            video.erapse_time = int(time.time() * 1000)
                                    else:
                                        video.erapse_time = int(time.time() * 1000)
                                    return video
            except (json.JSONDecodeError, IOError):
                pass
                
        return Selecter.get_video_randomly(videos, folder_path)

    @staticmethod
    def get_folder_ramdomly(folders: List[str]) -> str:
        """
        Selects a folder randomly from a list, tracking history in folder.json.
        """
        if not folders:
            return ""

        json_file_path = "folder.json"

        data = {
            "current folder": "",
            "folders selected": []
        }

        if os.path.exists(json_file_path):
            try:
                with open(json_file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                    if "folders selected" in file_data:
                        data["folders selected"] = file_data["folders selected"]
                    if "current folder" in file_data:
                        data["current folder"] = file_data["current folder"]
            except (json.JSONDecodeError, IOError):
                pass

        available_folders = [f for f in folders if f not in data["folders selected"]]

        if not available_folders:
            data["folders selected"] = []
            available_folders = folders.copy()

        chosen_folder = random.choice(available_folders)

        data["folders selected"].append(chosen_folder)
        data["current folder"] = chosen_folder

        try:
            with open(json_file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save folder selection history to {json_file_path}: {e}")

        return chosen_folder

    @staticmethod
    def get_current_folder(folders: List[str]) -> str:
        """
        Returns the current folder from folder.json if it exists,
        otherwise selects one randomly.
        """
        json_file_path = "folder.json"
        
        if os.path.exists(json_file_path):
            try:
                with open(json_file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                    current_folder = file_data.get("current folder", "")
                    if current_folder and current_folder in folders:
                        return current_folder
            except (json.JSONDecodeError, IOError):
                pass
                
        return Selecter.get_folder_ramdomly(folders)
