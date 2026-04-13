import os
import json
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    return Groq(api_key=api_key)

def check_policy_database_tool(word: str) -> str:
    """Công cụ (Action) giúp QA Agent tra cứu từ khóa cấm."""
    print(f"      [QA ACT] Đang đối chiếu chính sách TCCĐ TikTok cho từ khoá: '{word}'...")
    ban_list = {
        "chết": "Vi phạm CẤP 1. Gợi ý thay thế: qua đời, không qua khỏi, tử vong.",
        "giết": "Vi phạm CẤP 1. Gợi ý: triệt hạ, tước đoạt mạng sống.",
        "bắn": "Vi phạm CẤP 2. Gợi ý: khai hỏa, giao tranh.",
        "máu": "Vi phạm CẤP 2. Gợi ý: rùng rợn, khốc liệt."
    }
    for k, v in ban_list.items():
        if k in word.lower():
            return v
    return "an toàn, không vi phạm."

def run_qa_agent(script: str) -> str:
    """Agent Kiểm Duyệt (True Agent): Tự suy luận, sử dụng Tool tra cứu DB cấm, và sửa kịch bản."""
    print("      [QA Agent] Bắt đầu rà soát TCCĐ (True Agent ReAct loop)...")
    if not script:
        return script
        
    try:
        client = get_groq_client()
        sys_prompt = f"""
        Bạn là Đội trưởng QA Auditor của ByteDance ĐỘC LẬP.
        Bạn nhận được kịch bản gốc:
        "{script}"
        
        Nhiệm vụ: Tìm kiếm các từ nhạy cảm có yếu tố bạo lực (chết, giết, bắn, súng, máu...). 
        HÃY GỌI CÔNG CỤ `check_policy_database` để xin ý kiến đối chiếu trước khi đổi chữ.
        Sau khi tra cứu, tạo ra BẢN SẠCH MỀM MÓNG CUỐI CÙNG.
        LUẬT: CHỈ xuất kết quả cuối cùng là dòng text kịch bản, không gạch đầu dòng, không giải thích.
        """
        
        messages = [{"role": "system", "content": sys_prompt}]
        
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "check_policy_database",
                    "description": "Tra cứu xem một từ hoặc cụm từ có nằm bị cấm/đánh gậy bản quyền không.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "word": {"type": "string", "description": "Từ ngữ bạo lực (vd: chết, súng, tử thương...)"}
                        },
                        "required": ["word"]
                    }
                }
            }
        ]
        
        for iteration in range(3):
            print(f"      [QA THINKING] Lần rà soát thứ {iteration + 1}...")
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0.1
            )
            
            msg = response.choices[0].message
            tool_calls = msg.tool_calls
            
            if tool_calls:
                messages.append(msg)
                for tool_call in tool_calls:
                    if tool_call.function.name == "check_policy_database":
                        w = json.loads(tool_call.function.arguments).get("word", "")
                        res = check_policy_database_tool(w)
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": "check_policy_database",
                            "content": res
                        })
            else:
                print("      [QA DONE] Đã thẩm định xong. Biên dịch bản an toàn...")
                return msg.content.strip()
                
        # Timeout Fallback
        fallback_res = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": f"Dùng dữ liệu này để sinh lại kịch bản:\n{script}"}]
        )
        return fallback_res.choices[0].message.content.strip()
    except Exception as e:
        print(f"      [QA Error] Đứt kết nối: {e}")
        return script
