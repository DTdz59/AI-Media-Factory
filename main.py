import os
import sys
import time
import schedule
from dotenv import load_dotenv

# Fix cmd encoding for Vietnamese characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from modules.scraper import run_scraper
from modules.brain import process_clusters
from modules.media import generate_assets
from modules.renderer import render_videos
from modules.uploader import schedule_uploads

def main_loop():
    print("====================================")
    print(" AI MEDIA FACTORY V5 - CYCLE START  ")
    print("====================================")
    
    # 1. Scrape & Cluster
    print("[1] Running Multi-Source Scraper...")
    run_scraper()
    
    # 2. AI Brain Summarization
    print("[2] Engaging AI Brain for Script Generation...")
    process_clusters()
    
    # 3. Media Prompting & TTS
    print("[3] Producing Multimodal Assets...")
    generate_assets()
    
    # 4. Rendering
    print("[4] Entering Rendering Engine...")
    render_videos()
    
    # 5. Uploader
    print("[5] Scheduling Uploads...")
    schedule_uploads()
    
    print("====================================")
    print(" CYCLE COMPLETE. WAITING FOR TIMER. ")
    print("====================================")

if __name__ == "__main__":
    load_dotenv()
    print("Starting AI Media Factory Orchestrator...")
    
    # Run once immediately on startup
    main_loop()
    
    # Schedule to run every hour
    schedule.every(1).hours.do(main_loop)
    
    while True:
        schedule.run_pending()
        time.sleep(60)
