#!/usr/bin/env python3
"""
Postiz API Connector
Post to all connected social platforms
"""

import subprocess
import json
import os

API_KEY = "ce682cdf895b8ab4abad21169022f28d8e96d7d2b55a7d8dd9100fd899953e89"
BASE_URL = "https://api.postiz.com/public/v1"

# Platform IDs from user
PLATFORMS = {
    "X": "cmmoo6h1z0916qn0yjgqz2syq",
    "Facebook": "cmnpgrer800gooz0y0mprmj8x", 
    "Instagram": "cmmoo6yps091mqn0ybjlib2fi",
    "TikTok": "cmmoo98la093gqn0y1x7uwpfo",
    "YouTube": "cmnnk009a08zzso0yrun48ag4"
}

def upload_video(video_path):
    """Upload video to Postiz"""
    result = subprocess.run(
        ['curl', '-s', '-X', 'POST', f'{BASE_URL}/upload',
         '-H', f'Authorization: {API_KEY}',
         '-F', f'file=@{video_path};type=video/mp4'],
        capture_output=True, text=True
    )
    return json.loads(result.stdout)

def post_to_platform(platform_name, integration_id, caption, video_id, video_url):
    """Post to specific platform"""
    
    # Platform-specific settings
    settings = {
        "X": {"__type": "x", "who_can_reply_post": "everyone"},
        "Facebook": {"__type": "facebook"},
        "Instagram": {"__type": "instagram-standalone", "post_type": "post"},
        "TikTok": {
            "__type": "tiktok",
            "privacy_level": "PUBLIC_TO_EVERYONE",
            "comment": True,
            "autoAddMusic": "yes",
            "brand_content_toggle": False,
            "brand_organic_toggle": False,
            "content_posting_method": "DIRECT_POST",
            "duet": True,
            "stitch": True
        },
        "YouTube": {"__type": "youtube", "type": "public", "title": caption[:80]}
    }
    
    payload = {
        "type": "now",
        "date": "2026-04-24T08:00:00.000Z",
        "shortLink": False,
        "tags": [],
        "posts": [{
            "integration": {"id": integration_id},
            "value": [{
                "content": caption,
                "image": [{"id": video_id, "path": video_url}]
            }],
            "settings": settings.get(platform_name, {})
        }]
    }
    
    # Write payload to temp file
    with open('/tmp/postiz_payload.json', 'w') as f:
        json.dump(payload, f)
    
    result = subprocess.run(
        ['curl', '-s', '-X', 'POST', f'{BASE_URL}/posts',
         '-H', f'Authorization: {API_KEY}',
         '-H', 'Content-Type: application/json',
         '-d', '@/tmp/postiz_payload.json'],
        capture_output=True, text=True
    )
    
    return json.loads(result.stdout)

def post_to_all(caption, video_path, username):
    """Post to all platforms"""
    
    print(f"🎬 Uploading video: {video_path}")
    upload_result = upload_video(video_path)
    
    if 'id' not in upload_result:
        print(f"❌ Upload failed: {upload_result}")
        return
    
    video_id = upload_result['id']
    video_url = upload_result['path']
    
    print(f"✅ Uploaded: {video_id}")
    
    # Build full caption
    full_caption = f"{caption}\n\n📹: @{username}"
    
    # Post to each platform
    for platform_name, integration_id in PLATFORMS.items():
        print(f"\n📱 Posting to {platform_name}...")
        try:
            result = post_to_platform(platform_name, integration_id, full_caption, video_id, video_url)
            print(f"✅ {platform_name}: Success")
            print(f"   Response: {json.dumps(result, indent=2)[:200]}")
        except Exception as e:
            print(f"❌ {platform_name}: Failed - {e}")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 4:
        print("Usage: python postiz_api.py <video_path> <caption> <username>")
        print("Example: python postiz_api.py video.mp4 'Amazing content!' creator_name")
        sys.exit(1)
    
    video_path = sys.argv[1]
    caption = sys.argv[2]
    username = sys.argv[3]
    
    post_to_all(caption, video_path, username)
