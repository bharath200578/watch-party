import subprocess
import os
import requests
from django.conf import settings

def convert_to_hls(input_path, output_dir, video_id):
    """Converts MP4 to HLS chunk files using FFmpeg."""
    hls_output_folder = os.path.join(output_dir, str(video_id))
    os.makedirs(hls_output_folder, exist_ok=True)
    
    playlist_path = os.path.join(hls_output_folder, 'index.m3u8')
    
    cmd = [
        'ffmpeg',
        '-i', input_path,
        '-codec:', 'copy',
        '-start_number', '0',
        '-hls_time', '4',
        '-hls_list_size', '0',
        '-f', 'hls',
        playlist_path
    ]
    
    subprocess.run(cmd, check=True)
    return f"{settings.MEDIA_URL}hls/{video_id}/index.m3u8"

def download_video_from_url(url, save_dir):
    """Downloads a video file from a given URL."""
    os.makedirs(save_dir, exist_ok=True)
    filename = url.split('/')[-1].split('?')[0] or "downloaded_video.mp4"
    save_path = os.path.join(save_dir, filename)
    
    response = requests.get(url, stream=True)
    response.raise_for_status()
    
    with open(save_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
            
    return save_path