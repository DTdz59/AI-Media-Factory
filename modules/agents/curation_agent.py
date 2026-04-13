import os
import json
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise ValueError("Groq API key not found in .env")
    return Groq(api_key=api_key)

def run_curation_agent(title: str, content: str) -> dict:
    """Agent Lọc Tin (Curation): Đọc lướt và dùng AI ngữ nghĩa để quyết định nội dung có đáng sản xuất video không."""
    print(f"      [Curation Agent] Đọc lướt đánh giá độ viral: '{title[:30]}...'")
    try:
        client = get_groq_client()
        prompt = f"""
        Nhiệm vụ: Bạn là Tổng biên tập (Curation Editor).
        Đánh giá bài báo sau xem có tiềm năng làm mồi câu tương tác (virality) trên TikTok Short không.
        
        [Tiêu đề]: {title}
        [Nội dung]: {content}
        
        Quy luật: Bài báo về chiến tranh, khủng hoảng, quân sự quốc tế thì ACCEPT. Bài cá nhân, kinh tế hàn lâm nhàm chán thì IGNORE.
        
        Trả về JSON chính xác:
        {{
            "reasoning": "giải thích 1 câu",
            "category": "WAR_NEWS" hoặc "IGNORE",
            "decision": "ACCEPT" hoặc "IGNORE"
        }}
        """
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.2
        )
        data = json.loads(response.choices[0].message.content)
        return {"category": data.get("category", "IGNORE"), "decision": data.get("decision", "IGNORE")}
    except Exception as e:
        print(f"      [Curation Error] {e} - Trở về Heuristic")
        combined = (title + " " + content).lower()
        if any(kw in combined for kw in ['chiến tranh', 'xung đột', 'tên lửa', 'quân sự']):
            return {"category": "WAR_NEWS", "decision": "ACCEPT"}
        return {"category": "IGNORE", "decision": "IGNORE"}
