import os
import json
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise ValueError("Groq API key not found in .env")
    return Groq(api_key=api_key)

def search_web_tool(query: str) -> str:
    """Công cụ (Action) giúp Agent đi tìm kiếm môi trường bên ngoài."""
    print(f"      [Editor Agent ACT] Đang lướt web tìm thêm thông tin: '{query}'...")
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=3)
        if not results:
            return "Không tìm thấy thông tin trên mạng."
        
        # Format the results into a string block
        context = ""
        for i, r in enumerate(results):
            context += f"Kết quả {i+1}:\nTiêu đề: {r.get('title', '')}\nNội dung: {r.get('body', '')}\nNguồn: {r.get('href', '')}\n\n"
        return context
    except Exception as e:
        return f"Lỗi trong quá trình tìm kiếm: {str(e)}"

def run_editor_agent(articles: list, category: str) -> str:
    """Agent 1 (True Agent): Viết kịch bản tổng hợp liền mạch từ Raw Data, có khả năng tự Search."""
    print("      [Editor Agent PERCEPTION] Bắt đầu nhận thức dữ liệu từ RSS...")
    client = get_groq_client()
    
    news_text = "\n\n".join([f"Nguồn {i+1}:\nTiêu đề: {a['title']}\nNội dung: {a['content']}" for i, a in enumerate(articles)])
    
    sys_prompt = """
    Bạn là một Biên tập viên Thời sự Quốc tế kỳ cựu trên TikTok. Bạn là một Agent ĐỘC LẬP.
    Bạn được cung cấp một mảng Tin Tức thô từ báo chí. 
    Nếu bạn thấy tin tức quá ngắn, thiếu bối cảnh lịch sử, hoặc thiếu số liệu thu hút (Thương vong, Giá tiền, Lịch sử), BẠN NÊN gọi công cụ `search_web` để tìm thêm thông tin dặm mắm dặm muối.
    
    Nhiệm vụ CUỐI CÙNG: Tổng hợp bài báo thành MỘT bản tin truyền hình lôi cuốn, độ dài 60 giây đọc.
    Yêu cầu Văn Phong:
    1. Lời Dẫn Sốc (5s đầu): Thông báo sự kiện khẩn cấp.
    2. Đi Thẳng Vào Vấn Đề: Dùng số liệu (từ bài báo hoặc từ Search) để tăng độ đáng tin.
    3. Kết Luận: Đưa ra nhận định chốt hạ.
    
    LUẬT TỬ HÌNH KHÔNG ĐƯỢC VI PHẠM: 
    - CHỈ trả về ĐOẠN VĂN XUÔI LIÊN TỤC dứt khoát làm kịch bản (Lời thoại MC).
    - TUYỆT ĐỐI KHÔNG xuất hiện các tiêu đề như "Lời dẫn sốc:", "Đi thẳng vào vấn đề:", "Kết luận:". Bắt đầu viết thẳng vào câu chữ MC đọc.
    - Không chứa dấu * hay định dạng Markdown, viết thuần text vạch trần.
    """
    
    # HISTORY (Memory)
    messages = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": f"Chuyên mục: {category}\nNội dung gốc đọc từ RSS:\n{news_text}"}
    ]
    
    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_web",
                "description": "Tìm kiếm trên Web các thông tin bổ sung, bối cảnh lịch sử, nguyên nhân, số liệu thực tế để làm giàu cho bản tin.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Từ khóa tìm kiếm trên Google/DuckDuckGo."
                        }
                    },
                    "required": ["query"],
                },
            },
        }
    ]
    
    # Vòng lặp Suy nghĩ và Hành động (ReAct Loop)
    max_iterations = 3
    for iteration in range(max_iterations):
        try:
            print(f"      [Editor Agent THINKING] Đang suy nghĩ lần {iteration + 1}...")
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0.7,
            )
            
            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls
            
            if tool_calls:
                # LLM decides to take ACTION
                # Lưu vào Ký ức (History)
                messages.append(response_message)
                
                for tool_call in tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    if function_name == "search_web":
                        query = function_args.get("query")
                        # Kích hoạt Hành động (ACTION)
                        search_result = search_web_tool(query)
                        
                        # Cập nhật Quan sát (OBSERVATION) vào Ký ức (HISTORY)
                        messages.append(
                            {
                                "tool_call_id": tool_call.id,
                                "role": "tool",
                                "name": function_name,
                                "content": search_result,
                            }
                        )
            else:
                # LLM decides it has enough info -> FINAL GENERATION
                print("      [Editor Agent DONE] Đã chốt kịch bản. Quá trình tư duy hoàn tất.")
                return response_message.content.strip()
                
        except Exception as e:
            print(f"      [Editor Error] Lỗi trong vòng lặp ReAct: {e}")
            print("      [Editor Agent FALLBACK] Bỏ qua Tool, ép tạo kịch bản ngay...")
            try:
                # Remove tools and force direct generation
                fallback_res = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": f"Chuyên mục: {category}\nNội dung gốc đọc từ RSS:\n{news_text}"}
                    ],
                    temperature=0.7,
                )
                return fallback_res.choices[0].message.content.strip()
            except Exception as inner_e:
                print(f"      [Editor Agent FATAL ERROR] {inner_e}")
                break
                
    # Nếu vượt quá 3 vòng lặp mà không chốt
    try:
        print("      [Editor Agent TIMEOUT] Vượt giới hạn suy nghĩ, ép tạo kịch bản...")
        fallback_res = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"Chuyên mục: {category}\nNội dung gốc: {news_text}"}
            ]
        )
        return fallback_res.choices[0].message.content.strip()
    except:
        return "Bản tin Chiến lược lúc này đang chờ cập nhật thông tin mới nhất..."
