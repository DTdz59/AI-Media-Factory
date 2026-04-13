import os
import json
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    return Groq(api_key=api_key)

def search_trending_tool(query: str) -> str:
    """Công cụ (Action) giúp Publisher Agent tìm trên Web."""
    print(f"      [Publisher ACT] Đang lướt web tìm trend cho: '{query}'...")
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=2)
        if not results: return "Không tìm thấy."
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results])
    except Exception as e:
        return str(e)

def run_publisher_agent(metadata: dict, video_path: str):
    """Agent Đăng Bài (True Agent): Tìm trend trên Web và gói file cấu hình Upload."""
    print(f"  -> [Publisher Agent] Kích hoạt mô thức True Agent Đăng bài cho: {video_path}")
    script = metadata.get("full_script", "Video tổng hợp tin tức.")
    try:
        client = get_groq_client()
        sys_prompt = f"""
        Bạn là Admin kênh TikTok Vạn View (Publisher Agent ĐỘC LẬP).
        Kịch bản video: "{script[:200]}..."
        
        Nhiệm vụ: HÃY GỌI CÔNG CỤ `search_trending` để tra cứu các "trending tiktok hashtags today" đang thịnh hành.
        Sau khi tìm hiểu, ĐƯA RA KẾT QUẢ CUỐI định dạng JSON CHÍNH XÁC:
        {{
            "title": "Tiêu đề sốc",
            "caption": "Mô tả kêu gọi",
            "hashtags": ["#chinhxac", "kết quả search được"],
            "optimal_post_time": "Ví dụ 19:30"
        }}
        """
        
        messages = [{"role": "system", "content": sys_prompt}]
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "search_trending",
                    "description": "Tra cứu Web xem hashtag nào đang hot.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}}
                    },
                    "required": ["query"]
                }
            }
        ]
        
        final_json_str = ""
        for iteration in range(3):
            print(f"      [Publisher THINKING] Suy luận chiến thuật thứ {iteration + 1}...")
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0.4
            )
            
            msg = response.choices[0].message
            tool_calls = msg.tool_calls
            
            if tool_calls:
                messages.append(msg)
                for tool_call in tool_calls:
                    if tool_call.function.name == "search_trending":
                        q = json.loads(tool_call.function.arguments).get("query", "")
                        res = search_trending_tool(q)
                        messages.append({"tool_call_id": tool_call.id, "role": "tool", "name": "search_trending", "content": res})
            else:
                print("      [Publisher DONE] Đã chốt từ khóa. Xuất File JSON...")
                final_json_str = msg.content.strip()
                break
                
        if not final_json_str:
            print("      [Publisher TIMEOUT] Quá số lần suy luận, ép xuất File JSON dự phòng...")
            fallback_res = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": f"Dựa vào kịch bản sau, hãy NHANH CHÓNG trả về cấu trúc JSON gồm title, caption, hashtags, optimal_post_time:\n{script}"}],
                response_format={"type": "json_object"}
            )
            final_json_str = fallback_res.choices[0].message.content.strip()
            
        final_json_str = final_json_str.replace('```json', '').replace('```', '').strip()
        data = json.loads(final_json_str)
        data['video_file'] = video_path
        data['status'] = 'READY_TO_UPLOAD'
        
        out_file = video_path.replace('.mp4', '_upload_ready.json')
        with open(out_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        
        print(f"  -> [Publisher SUCCESS] Đã đóng gói tại: {out_file} (Title: {data.get('title')})")
    except Exception as e:
        print(f"  -> [Publisher Error] Thất bại khi đóng gói: {e}")
