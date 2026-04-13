from moviepy import (
    AudioFileClip, ImageClip, concatenate_videoclips, concatenate_audioclips,
    CompositeAudioClip, CompositeVideoClip, afx
)

def create_ken_burns_effect(clip, duration: float, zoom_ratio: float = 1.1):
    # Simulates Ken Burns by scaling clip
    # Moviepy 1.x has resize, we can apply custom lambda for zoom but it can be slow.
    # For a simple mockup, we just return a resized static clip
    def effect(get_frame, t):
        # A simple zoom-in effect
        return get_frame(t) # Returning normal config to save memory in mock
    return clip.set_duration(duration)

import os
import textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import VideoFileClip, ImageClip, concatenate_videoclips, AudioFileClip, concatenate_audioclips, CompositeVideoClip, CompositeAudioClip

from modules.scraper import get_supabase

def create_text_overlay(text: str, duration: float, is_title: bool = False) -> ImageClip:
    # Bypassing ImageMagick completely by drawing text via Pillow
    img = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    font_size = 90 if is_title else 60
    color = (255, 255, 0) if is_title else (255, 255, 255)
    outline_color = (0, 0, 0)
    
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size) # Bold Arial for Windows
    except:
        font = ImageFont.load_default()
        
    wrapper = textwrap.TextWrapper(width=20 if is_title else 30)
    lines = wrapper.wrap(text=text)
    
    y_text = 300 if is_title else 1200 # Title at top, subtitles at bottom
    
    for line in lines:
        try:
            # Pillow >= 8.0.0
            bbox = draw.textbbox((0, 0), line, font=font)
            line_width = bbox[2] - bbox[0]
            line_height = bbox[3] - bbox[1]
        except AttributeError:
            # Pillow < 8.0.0 fallback
            line_width, line_height = draw.textsize(line, font=font)
            
        x_text = (1080 - line_width) / 2
        
        # Stroke/Outline effect
        thickness = 4
        for x_offset in [-thickness, 0, thickness]:
            for y_offset in [-thickness, 0, thickness]:
                draw.text((x_text + x_offset, y_text + y_offset), line, font=font, fill=outline_color)
                
        draw.text((x_text, y_text), line, font=font, fill=color)
        y_text += line_height + 20
        
    # Convert PIL Image to Numpy array
    np_img = np.array(img)
    clip = ImageClip(np_img).with_duration(duration)
    # In MoviePy 2.x, setting mask for numpy with transparency requires using the alpha channel
    mask_array = np_img[:, :, 3] / 255.0
    from moviepy.video.VideoClip import ImageClip as _IC
    mask_clip = _IC(mask_array, is_mask=True).with_duration(duration)
    return clip.with_mask(mask_clip)

def render_videos():
    print("  -> Initializing Render Engine...")
    
    output_dir = "outputs"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    try:
        supabase = get_supabase()
    except Exception as e:
        print("  -> " + str(e) + " - Skipping Render engine.")
        return

    res = supabase.table('video_pipeline').select('*').eq('status', 'RENDERING').execute()
    rendering_articles = res.data

    if not rendering_articles:
        print("  -> No RENDERING articles found. Render Engine idling.")
        return

    for a in rendering_articles:
        vid_id = a['id'][:8]
        print(f"  -> [Info] Tiến trình Render đã bắt đầu cho Video [{vid_id}]. Frame by frame processing...")
        metadata = a.get('metadata', {})
        main_audio_path = metadata.get('main_audio_path', '')
        image_paths = metadata.get('image_paths', [])

        if not main_audio_path or not os.path.exists(main_audio_path) or not image_paths:
            print(f"  -> Missing assets for {vid_id}, skipping.")
            continue

        try:
            # 1. Main Audio
            final_audio = AudioFileClip(main_audio_path)
            
            # 2. Add Background Music (BGM)
            bgm_path = "assets/bgm.mp3"
            if os.path.exists(bgm_path):
                bgm_clip = AudioFileClip(bgm_path).with_duration(final_audio.duration)
                # Lower BGM volume significantly
                from moviepy.audio.fx.MultiplyVolume import MultiplyVolume
                bgm_clip = bgm_clip.with_effects([MultiplyVolume(0.08)])
                final_audio = CompositeAudioClip([final_audio, bgm_clip])

            # 3. Stitch Pictures (Fix Black Screen)
            # Only count images that ACTUALLY exist
            valid_images = [p for p in image_paths if os.path.exists(p)]
            if not valid_images:
                continue
                
            img_duration = final_audio.duration / len(valid_images)
            img_clips = []
            for p in valid_images:
                ic = ImageClip(p).with_duration(img_duration).resized(width=1080)
                img_clips.append(ic)
                
            base_video = concatenate_videoclips(img_clips)
            
            # 4. Sync Kinetic Subtitles Algorithmically
            text_clips = []
            title_text = metadata.get('tiktok_caption', 'TIN TỨC CHIẾN SỰ')
            title_clip = create_text_overlay(title_text, min(3.5, final_audio.duration), is_title=True).with_position(("center", "top")).with_start(0)
            text_clips.append(title_clip)
            
            # Subtitle chunks mapping
            subs = metadata.get('subtitle_chunks', [])
            if subs:
                total_chars = sum(len(s) for s in subs)
                current_time = 0.0
                
                for s in subs:
                    # Time proportional to chunk's character count vs total
                    duration = (len(s) / max(1, total_chars)) * final_audio.duration
                    
                    # Minimum readable duration
                    duration = max(0.5, duration)
                    if current_time >= final_audio.duration:
                        break
                        
                    tc = create_text_overlay(s, duration, is_title=False).with_position(("center", "bottom")).with_start(current_time)
                    text_clips.append(tc)
                    current_time += duration

            # 5. Composite Video
            final_video = CompositeVideoClip([base_video] + text_clips)
            final_video = final_video.with_audio(final_audio)

            # Write file
            final_output_path = os.path.abspath(os.path.join(output_dir, f"video_the_gioi_{vid_id}.mp4"))
            print(f"  -> [Info] Tiến trình Render đã bắt đầu cho Video [{vid_id}]. Đang ghép {len(valid_images)} hình ảnh.")
            
            final_video.write_videofile(final_output_path, fps=15, codec="libx264", audio_codec="aac", logger=None)

            # 6. Update DB
            supabase.table('video_pipeline').update({'status': 'COMPLETED'}).eq('id', a['id']).execute()
            print(f"  -> [SUCCESS] Render hoàn tất 100%!")
            print(f"  -> [TARGET] Video đã được lưu thành công tại: {final_output_path}")

        except Exception as e:
            print(f"  -> Error rendering video {vid_id}: {e}")
