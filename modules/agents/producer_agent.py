import os
import json
import google.generativeai as genai

def get_gemini_model():
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("Lỗi: Không tìm thấy GEMINI_API_KEY trong file .env")
    
    genai.configure(api_key=api_key)
    # Forced JSON format mode in Gemini 1.5
    model = genai.GenerativeModel(
        "gemini-2.0-flash", 
        generation_config={"response_mime_type": "application/json"}
    )
    return model

def run_producer_agent(full_script: str, visual_prompts: list) -> dict:
    """Agent 3: Lấy thành phẩm của Editor & Director, dùng Gemini ép vào chuẩn JSON và băm phụ đề."""
    print("      [Producer Agent] Đang nén dữ liệu vào JSON bằng Gemini 1.5 Flash...")
    if not full_script:
        return {}
        
    try:
        model = get_gemini_model()
    except Exception as e:
        print(f"      [Producer Error] {e}")
        return {}
        
    prompt = f"""
    Bạn là Producer quản lý chất lượng và định dạng dữ liệu (JSON). 
    Hãy nhận Kịch bản và Mảng hình ảnh dưới đây, và đóng gói ĐÚNG cấu trúc JSON yêu cầu.
    
    [INPUT_SCRIPT]
    {full_script}
    
    [INPUT_PROMPTS]
    {json.dumps(visual_prompts)}
    
    YÊU CẦU:
    1. Giữ NGUYÊN VẸN nội dung `full_script` đưa vào trường "full_script".
    2. Giữ NGUYÊN VẸN nội dung mảng Prompts đưa vào trường "visual_prompts".
    3. QUAN TRỌNG NHẤT: Băm nội dung của `full_script` ra và lưu vào mảng `subtitle_chunks`. Mảng này chứa các chuỗi String rất ngắn (Ví dụ: ["Vào sáng nay", "tại chiến trường"]). Các cụm ghép lại phải KHỚP 100% ngữ nghĩa đoạn văn.
    4. Sáng tác một cái caption Tiktok kèm hashtag thu hút (trường "tiktok_caption" và "hashtags").
    5. Nêu 1 ý tưởng tạo hình thumbnail hấp dẫn (trường "thumbnail_idea").
    
    Định dạng JSON cần trả về chính xác như sau:
    {{
        "full_script": "...",
        "subtitle_chunks": ["...", "...", "..."],
        "visual_prompts": ["...", "..."],
        "tiktok_caption": "...",
        "hashtags": "...",
        "thumbnail_idea": "..."
    }}
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text.replace('```json', '').replace('```', '').strip()
        data = json.loads(text)
        return data
    except Exception as e:
        print(f"      [Producer Error] Gemini API thất bại ({e}). Tự động kích hoạt MULTI-LLM FALLBACK sang Groq...")
        
        # --- Multi-LLM Fallback Architecture ---
        try:
            from groq import Groq
            groq_key = os.getenv("GROQ_API_KEY", "")
            groq_client = Groq(api_key=groq_key)
            
            fallback_prompt = f"""
            System: Bạn là Data Formatter. Chuyển đổi dữ liệu sau thành chuẩn JSON. KHÔNG giải thích.
            
            [INPUT_SCRIPT]
            {full_script}
            
            [INPUT_PROMPTS]
            {json.dumps(visual_prompts)}
            
            YÊU CẦU JSON: 
            - "full_script": giữ nguyên.
            - "subtitle_chunks": băm full_script thành MẢNG ARRAY chứa các mảnh nhỏ 4-8 chữ (Ví dụ: ["Tin nóng", "vào thời điểm"]). MẢNG PHẢI LÀ danh sách chuỗi!
            - "visual_prompts": giữ nguyên.
            - "tiktok_caption": Sinh caption rùng rợn.
            - "hashtags": hashtag.
            - "thumbnail_idea": ý tưởng ảnh thumbnail.
            """
            
            groq_res = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": fallback_prompt}],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            return json.loads(groq_res.choices[0].message.content)
            
        except Exception as groq_e:
            print(f"      [Producer FATAL] Cả 2 mô hình LLM đều sập: {groq_e}")
            # Tối hậu thư cuối cùng
            return {
                "full_script": full_script,
                "subtitle_chunks": [full_script],
                "visual_prompts": visual_prompts,
                "tiktok_caption": "Sự kiện Nóng",
                "hashtags": "#news",
                "thumbnail_idea": "Ảnh bối cảnh"
            }
