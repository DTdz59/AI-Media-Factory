from pathlib import Path
from modules.agents.publisher_agent import run_publisher_agent

def schedule_uploads():
    print("  -> Checking render queue for Publisher Agent processing...")
    output_dir = Path("outputs")
    if not output_dir.exists():
        return
        
    for vid_file in output_dir.glob("*.mp4"):
        json_file = output_dir / f"{vid_file.stem}_upload_ready.json"
        if not json_file.exists():
            run_publisher_agent({"full_script": "Video thời sự."}, str(vid_file))

