import os
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    return Groq(api_key=api_key)

def run_director_agent(script_text: str) -> list:
    """Agent 2: Nghĩ ý tưởng Prompt vẽ hình từ Kịch bản Text."""
    if not script_text:
        return []
        
    print("      [Director Agent] Đang phân rã kịch bản để tìm Prompts hình ảnh (LLaMA-3)...")
    client = get_groq_client()
    
    sys_prompt = """
    You are an Art Director working on a short War/News video. 
    Read the following Vietnamese news script and generate exactly 5 distinct visual prompts to feed into an AI Image Generator (like Midjourney).
    Focus on dramatic, cinematic, hyper-realistic, and news aesthetics. 
    MUST Output in English.
    
    Rule: Return ONLY 5 raw lines. Each line is one prompt. NO numbering, NO bullet points, NO introduction.
    Example output format:
    cinematic scene of soldiers running, hyper-detailed, dramatic lighting
    military radar glowing green in the dark, high-tech, cinematic
    """
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile", # Changed from deprecated mixtral
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"Script: {script_text}"}
            ],
            temperature=0.8
        )
        
        raw_text = response.choices[0].message.content.strip()
        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
        
        # Clean up any accidental numbering e.g., "1. " or "- "
        cleaned = []
        for line in lines:
            if len(line) > 2 and line[0].isdigit() and line[1] in [".", ")"]:
                cleaned.append(line[2:].strip())
            elif line.startswith("- ") or line.startswith("* "):
                cleaned.append(line[2:].strip())
            else:
                cleaned.append(line)
                
        return cleaned[:5] if cleaned else []
    except Exception as e:
        print(f"      [Director Error] {e}")
        return []
