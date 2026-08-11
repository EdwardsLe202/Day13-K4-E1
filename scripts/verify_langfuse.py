import os
import sys
from dotenv import load_dotenv
from langfuse import Langfuse

# Fix for Windows terminal UTF-8 encoding
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

def main():
    load_dotenv()
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    if not public_key or not secret_key:
        print("Error: Vui lòng cấu hình LANGFUSE_PUBLIC_KEY và LANGFUSE_SECRET_KEY trong .env")
        sys.exit(1)

    print("Đang kết nối tới Langfuse API để kiểm tra...\n")
    client = Langfuse(public_key=public_key, secret_key=secret_key, host=host)

    # Lấy thông tin prompt day13-chat
    try:
        prompt_name = os.getenv("LANGFUSE_PROMPT_NAME", "day13-chat")
        
        # Thử lấy bản candidate
        p_candidate = client.get_prompt(prompt_name, label="candidate")
        print(f"✅ Prompt '{prompt_name}' - Bản Candidate: Version {p_candidate.version}")
        
        # Thử lấy bản production
        p_production = client.get_prompt(prompt_name, label="production")
        print(f"✅ Prompt '{prompt_name}' - Bản Production: Version {p_production.version}")
        
    except Exception as e:
        print(f"❌ Lỗi khi lấy thông tin prompt: {e}")

    # Lấy thử 10 traces gần nhất (Langfuse SDK không có hàm fetch list traces trực tiếp,
    # thường cần dùng REST API hoặc httpx. Dưới đây là dùng đoạn mã đơn giản gọi API)
    import httpx
    try:
        res = httpx.get(f"{host}/api/public/traces?limit=10", auth=(public_key, secret_key))
        data = res.json()
        total_traces = data.get("meta", {}).get("totalItems", 0)
        traces = data.get("data", [])
        
        if total_traces >= 10:
            print(f"\n✅ Đã tìm thấy tổng cộng {total_traces} traces (Đạt yêu cầu tối thiểu 10 traces).")
        else:
            print(f"\n⚠️ Mới có {total_traces} traces (Chưa đạt yêu cầu tối thiểu 10).")
            
        print("\n--- CHI TIẾT 10 TRACES GẦN NHẤT ---")
        for idx, t in enumerate(traces, 1):
            t_id = t.get("id")
            metadata = t.get("metadata", {})
            p_name = metadata.get("prompt_name", "N/A")
            p_version = metadata.get("prompt_version", "N/A")
            print(f"{idx}. Trace ID: {t_id} | Prompt: {p_name} (v{p_version})")
            
    except Exception as e:
        print(f"❌ Lỗi khi lấy thông tin traces: {e}")

if __name__ == "__main__":
    main()
