import os
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from .models import Video
from .utils import convert_to_hls, download_video_from_url

def index(views_request):
    """Handles upload and URL download forms."""
    if views_request.method == 'POST':
        title = views_request.POST.get('title')
        video_url = views_request.POST.get('video_url')
        video_file = views_request.FILES.get('video_file')
        
        # streamer/views.py (inside index view)
        video = Video.objects.create(title=title, host=views_request.user if views_request.user.is_authenticated else None)
        raw_dir = os.path.join(settings.MEDIA_ROOT, 'raw_videos')
        
        if video_file:
            video.file = video_file
            video.save()
            input_path = video.file.path
        elif video_url:
            input_path = download_video_from_url(video_url, raw_dir)
            video.file.name = f"raw_videos/{os.path.basename(input_path)}"
            video.save()
        else:
            return redirect('index')

        # Convert uploaded/downloaded file to HLS
        hls_dir = os.path.join(settings.MEDIA_ROOT, 'hls')
        hls_relative_path = convert_to_hls(input_path, hls_dir, video.id)
        video.hls_file_path = hls_relative_path
        video.save()
        
        return redirect('room', room_id=video.id)

    videos = Video.objects.all().order_by('-created_at')
    return render(views_request, 'streamer/index.html', {'videos': videos})


# streamer/views.py
def room(request, room_id):
    video = get_object_or_404(Video, id=room_id)
    return render(request, 'streamer/room.html', {
        'video': video,
        'room_id': room_id,
    })