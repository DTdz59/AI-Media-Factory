import os
import asyncio
import edge_tts
import requests
import hashlib
from urllib.parse import quote

def get_audio_path(text: str) -> str:
    h = hashlib.md5(text.encode()).hexdigest()
    return f"assets/audio_{h}.mp3"

def get_image_path(prompt: str) -> str:
    h = hashlib.md5(prompt.encode()).hexdigest()
    return f"assets/image_{h}.jpg"

async def generate_speech(text: str, rhythm: str):
    import html
    import re
    import asyncio
    from gtts import gTTS
    
    path = get_audio_path(text)
    if os.path.exists(path):
        return path
        
    # Strictly sanitize text
    text = html.unescape(text) # Decode &Ocirc; to Ô
    text = re.sub(r'<[^>]*>', '', text) # Remove HTML tags
    text = text.replace('&', 'và').replace('<', '').replace('>', '').replace('*', '').replace('#', '').replace('_', ' ')
    text = text.replace('\n', ' ').replace('\r', ' ').replace('"', '').replace("'", '').strip()
    
    if not text:
        return path # Empty after sanitization
        
    try:
        # Use gTTS for 100% stable Vietnamese reading without Microsoft limits
        is_slow = rhythm == "slow"
        def save_tts():
            tts = gTTS(text=text, lang='vi', slow=is_slow)
            tts.save(path)
            
        await asyncio.to_thread(save_tts)
    except Exception as e:
        print(f"  -> gTTS Error: {e}")
        
    return path

def generate_image(prompt: str) -> str:
    path = get_image_path(prompt)
    if os.path.exists(path):
        return path
        
    # Using Pollinations.ai (Free, Keyless)
    safe_prompt = quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{safe_prompt}?width=1080&height=1920&nologo=true"
    
    response = requests.get(url)
    if response.status_code == 200:
        with open(path, 'wb') as f:
            f.write(response.content)
    return path

def setup_assets_dir():
    if not os.path.exists("assets"):
        os.makedirs("assets")

from modules.scraper import get_supabase

def generate_assets():
    print("  -> Generating Assets via Multimodal Pipeline...")
    setup_assets_dir()

    try:
        supabase = get_supabase()
    except Exception as e:
        print("  -> " + str(e) + " - Skipping Media processing.")
        return

    # Fetch PROCESSING articles
    res = supabase.table('video_pipeline').select('*').eq('status', 'PROCESSING').execute()
    processing_articles = res.data
    
    if not processing_articles:
        print("  -> No PROCESSING articles found. Multimodal pipeline idling.")
        return

    # Run the async loop
    asyncio.run(process_assets_async(supabase, processing_articles))

async def process_assets_async(supabase, articles):
    # Ensure background music exists
    bgm_path = "assets/bgm.mp3"
    
    # Check if existing file is corrupted (AccessDenied XML is small)
    if os.path.exists(bgm_path) and os.path.getsize(bgm_path) < 100000:
        os.remove(bgm_path)
        
    if not os.path.exists(bgm_path):
        try:
            print("  -> Tải nhạc nền (BGM) siêu sử thi...")
            # Uncopyrighted Epic War Audio link from public domain
            bg_url = "https://cdn.pixabay.com/download/audio/2022/10/25/audio_27d7dbabe6.mp3?filename=epic-hollywood-trailer-9489.mp3"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
            }
            r = requests.get(bg_url, headers=headers, timeout=15)
            if r.status_code == 200 and len(r.content) > 100000:
                with open(bgm_path, 'wb') as f:
                    f.write(r.content)
            else:
                print(f"  -> Lỗi không tải được BGM (Code {r.status_code}). Chạy video không có nhạc nền.")
        except Exception as e:
            print(f"  -> Lỗi tải BGM: {e}")

    for a in articles:
        try:
            metadata = a.get('metadata', {})
            if not metadata:
                continue

            print(f"  -> Building Assets for Video [{a['id'][:8]}]...")
            
            # 1. Generate Voice (Monolithic)
            full_script = metadata.get('full_script', '')
            if full_script:
                main_audio_path = await generate_speech(full_script, "normal")
            else:
                main_audio_path = ""

            # 2. Generate Images
            image_paths = []
            prompts = metadata.get('visual_prompts', [])
            for p in prompts:
                path = generate_image(p)
                image_paths.append(path)

            # Update Metadata with the single main_audio_path
            metadata['main_audio_path'] = main_audio_path
            metadata['image_paths'] = image_paths
            
            supabase.table('video_pipeline').update({
                'status': 'RENDERING',
                'metadata': metadata
            }).eq('id', a['id']).execute()
            print(f"  -> Assets ready for Render Pipeline!")

        except Exception as e:
            print(f"  -> Error generating assets for {a['id'][:8]}: {e}")
