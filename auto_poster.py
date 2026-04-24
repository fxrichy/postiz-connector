#!/usr/bin/env python3
"""
Postiz Auto Poster
Downloads video, processes it, and posts to all platforms
Usage: python auto_poster.py <instagram_url> "<your_comment>"
"""

import subprocess
import json
import os
import sys
import time
import glob
from datetime import datetime, timezone

API_KEY = "ce682cdf895b8ab4abad21169022f28d8e96d7d2b55a7d8dd9100fd899953e89"
BASE_URL = "https://api.postiz.com/public/v1"

# Platform IDs
PLATFORMS = [
    ("cmmoo6h1z0916qn0yjgqz2syq", {'__type': 'x', 'who_can_reply_post': 'everyone'}),
    ("cmnpgrer800gooz0y0mprmj8x", {'__type': 'facebook'}),
    ("cmmoo6yps091mqn0ybjlib2fi", {'__type': 'instagram-standalone', 'post_type': 'post'}),
    ("cmmoo98la093gqn0y1x7uwpfo", {'__type': 'tiktok', 'privacy_level': 'PUBLIC_TO_EVERYONE', 'comment': True, 'autoAddMusic': 'no', 'content_posting_method': 'DIRECT_POST', 'duet': True, 'stitch': True}),
    ("cmnnk009a08zzso0yrun48ag4", {'__type': 'youtube', 'type': 'public'})
]

def cleanup():
    """Clean up temp files"""
    for f in glob.glob('/tmp/s*') + ['/tmp/blurred.mp4', '/tmp/handle.png', '/tmp/final.mp4']:
        try:
            if os.path.exists(f):
                os.remove(f)
        except:
            pass

def download_video(url):
    """Download video from Instagram"""
    print("⬇️ Downloading...")
    result = subprocess.run(
        ['yt-dlp', '--no-warnings', '--cookies-from-browser', 'firefox',
         '-o', '/tmp/s.%(ext)s', url, '--write-info-json'],
        capture_output=True, timeout=120
    )
    
    # Parse info
    with open('/tmp/s.info.json', 'r') as f:
        info = json.load(f)
    
    cap = info.get('description', '').split('\n')[0] if info.get('description') else "Content"
    
    # Extract handle
    uploader_display = info.get('uploader', '')
    channel = info.get('channel', '')
    
    if channel and not channel.isdigit():
        handle = channel.replace('.', '')
    elif uploader_display and ' ' not in uploader_display and len(uploader_display) > 3:
        handle = uploader_display.replace('.', '')
    elif uploader_display:
        handle = uploader_display.replace(' ', '').replace('.', '')
    else:
        handle = 'Unknown'
    
    print(f"👤 HANDLE: @{handle}")
    print(f"📝 {cap[:70]}...")
    
    return cap, handle

def process_video():
    """Transcode VP9 if needed and create blurred background"""
    print("🎬 Processing video...")
    
    # Check codec
    r = subprocess.run(
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
         '-show_entries', 'stream=codec_name',
         '-of', 'default=nw=1:nk=1', '/tmp/s.mp4'],
        capture_output=True, text=True
    )
    
    if r.stdout.strip() == 'vp9':
        subprocess.run(
            ['ffmpeg', '-y', '-i', '/tmp/s.mp4', '-c:v', 'libx264',
             '-preset', 'fast', '-crf', '23', '-c:a', 'aac', '/tmp/s_h264.mp4'],
            capture_output=True, timeout=120
        )
        os.remove('/tmp/s.mp4')
        os.rename('/tmp/s_h264.mp4', '/tmp/s.mp4')
    
    # Create blurred background
    subprocess.run(
        ['ffmpeg', '-y', '-i', '/tmp/s.mp4', '-vf',
         'split[original][bg];[bg]scale=1080:1920,boxblur=20:5[blurred];[original]scale=-1:1520[scaled];[blurred][scaled]overlay=(W-w)/2:(H-h)/2',
         '-c:v', 'libx264', '-preset', 'fast', '-c:a', 'aac',
         '-movflags', '+faststart', '/tmp/blurred.mp4'],
        capture_output=True, timeout=180
    )
    
    print("✅ Video processed")

def add_handle_overlay(handle):
    """Add @handle watermark"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
    except:
        try:
            from PIL import Image, ImageDraw, ImageFont
            font = ImageFont.load_default()
        except:
            print("⚠️ PIL not available, skipping overlay")
            subprocess.run(['cp', '/tmp/blurred.mp4', '/tmp/final.mp4'])
            return
    
    txt = f"@{handle}"
    temp = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bbox = temp.textbbox((0, 0), txt, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    
    h_img = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(h_img).text((0, 0), txt, font=font, fill=(255, 255, 255, 255))
    v_img = h_img.rotate(90, expand=True)
    vw, vh = v_img.size
    
    overlay = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([25, (1920 - vh) // 2 - 15, 55 + vw, (1920 - vh) // 2 + vh + 15], fill=(0, 0, 0, 180))
    overlay.paste(v_img, (40, (1920 - vh) // 2), v_img)
    overlay.save('/tmp/handle.png')
    
    # Composite
    subprocess.run(
        ['ffmpeg', '-y', '-i', '/tmp/blurred.mp4', '-i', '/tmp/handle.png',
         '-filter_complex', '[0:v][1:v]overlay=0:0', '-c:a', 'copy', '/tmp/final.mp4'],
        capture_output=True, timeout=120
    )

def upload_to_postiz():
    """Upload video to Postiz"""
    print("☁️ Uploading to Postiz...")
    result = subprocess.run(
        ['curl', '-s', '-X', 'POST', f'{BASE_URL}/upload',
         '-H', f'Authorization: {API_KEY}',
         '-F', 'file=@/tmp/final.mp4'],
        capture_output=True, text=True, timeout=180
    )
    upload = json.loads(result.stdout)
    print(f"✅ Uploaded: {upload.get('id', 'unknown')[:8]}...")
    return upload

def post_to_platforms(upload, user_comment, cap, handle):
    """Post to all connected platforms"""
    time.sleep(5)
    date = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    
    full_caption = f"{user_comment}\n\n{cap}\n\n#fyp #viral #Trending\n\n✍️: Mr O\n📹: @{handle}"
    
    print(f"\n📝 Caption:")
    print("=" * 55)
    print(full_caption[:200] + "..." if len(full_caption) > 200 else full_caption)
    print("=" * 55)
    
    print("\n📱 Posting to platforms...")
    for pid, settings in PLATFORMS:
        # Update title for YouTube
        if settings.get('__type') == 'youtube':
            settings['title'] = cap[:80]
        
        payload = {
            "type": "now",
            "date": date,
            "shortLink": False,
            "tags": [],
            "posts": [{
                "integration": {"id": pid},
                "value": [{
                    "content": full_caption,
                    "image": [{"id": upload['id'], "path": upload['path']}]
                }],
                "settings": settings
            }]
        }
        
        subprocess.run(
            ['curl', '-s', '-X', 'POST', f'{BASE_URL}/posts',
             '-H', f'Authorization: {API_KEY}',
             '-H', 'Content-Type: application/json',
             '-d', json.dumps(payload)],
            capture_output=True
        )
        platform_name = {'x': 'X/Twitter', 'facebook': 'Facebook', 'instagram-standalone': 'Instagram', 
                        'tiktok': 'TikTok', 'youtube': 'YouTube'}.get(settings.get('__type', ''), pid[:3])
        print(f"✅ {platform_name}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python auto_poster.py <instagram_url> \"<your_comment>\"")
        print("Example: python auto_poster.py https://instagram.com/reel/xyz \"This is amazing!\"")
        sys.exit(1)
    
    url = sys.argv[1]
    user_comment = sys.argv[2]
    
    print("⚡ POSTIZ AUTO POSTER")
    print(f"💬 Comment: {user_comment}")
    print()
    
    # Cleanup first
    cleanup()
    
    try:
        # Download
        cap, handle = download_video(url)
        
        # Process
        process_video()
        add_handle_overlay(handle)
        
        # Upload
        upload = upload_to_postiz()
        
        # Post
        post_to_platforms(upload, user_comment, cap, handle)
        
        # Cleanup
        cleanup()
        
        print("\n⚡ DONE! Posted to all platforms")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        cleanup()
        sys.exit(1)

if __name__ == '__main__':
    main()
