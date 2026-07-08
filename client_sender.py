import socket
import json
import base64
import os
import time
from crypto_utils import sign_data, encrypt_session_key, encrypt_file_des, calculate_integrity_hash, generate_rsa_key_pair

HOST = '127.0.0.1'
PORT = 5000

CLIENT_DIR = "Client_Data"
os.makedirs(CLIENT_DIR, exist_ok=True)

client_private = os.path.join(CLIENT_DIR, "client_private.pem")
client_public = os.path.join(CLIENT_DIR, "client_public.pem")
if not os.path.exists(client_private):
    generate_rsa_key_pair(CLIENT_DIR, "client_")

def send_file(image_path):
    server_public = "Server_Data/server_public.pem"
    
    if not os.path.exists(image_path):
        print("[-] Không tìm thấy ảnh. Vui lòng kiểm tra lại đường dẫn!")
        return

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((HOST, PORT))
        
        # 1. Handshake: Yêu cầu người dùng tự gõ Hello!
        handshake_msg = input("\n[>] Nhập tin nhắn Handshake để gửi cho Server (Nhập 'Hello!'): ")
        client_socket.sendall(handshake_msg.encode('utf-8'))
        
        print("[*] Đang chờ Server phản hồi...")
        resp = client_socket.recv(1024).decode('utf-8')
        print(f"[*] Server phản hồi: {resp}")
        
        if resp != "Ready!":
            print("[-] Server không sẵn sàng (Handshake thất bại). Hủy gửi file.")
            return

        # 2. Xử lý Mật mã
        print("\n[*] Đang tiến hành Ký số và Mã hóa...")
        
        # Tạo metadata và Ký số
        timestamp = str(int(time.time()))
        metadata = f"photo.jpg|{timestamp}|Watermarked:Tus"
        signature = sign_data(metadata, client_private)
        
        # Mã hóa file bằng DES
        iv, ciphertext, session_key = encrypt_file_des(image_path)
        
        # Bọc khóa SessionKey bằng RSA
        enc_session_key = encrypt_session_key(session_key, server_public)
        
        # Tính mã băm toàn vẹn
        file_hash = calculate_integrity_hash(iv, ciphertext)

        # 3. Đóng gói JSON
        payload = {
            "metadata": metadata,
            "iv": base64.b64encode(iv).decode('utf-8'),
            "cipher": base64.b64encode(ciphertext).decode('utf-8'),
            "hash": file_hash,
            "sig": signature,
            "enc_key": enc_session_key
        }
        
        json_data = json.dumps(payload)
        
        # 4. Gửi qua mạng
        print("[*] Đang truyền tải gói tin JSON...")
        client_socket.sendall(json_data.encode('utf-8'))
        
        # 5. Đợi phản hồi ACK/NACK
        final_resp = client_socket.recv(1024).decode('utf-8')
        print(f"\n[+] Kết quả cuối cùng từ Server: {final_resp}")

    except Exception as e:
        print(f"[-] Lỗi Client: {e}")
    finally:
        client_socket.close()

if __name__ == "__main__":
    image_to_send = input("Nhập đường dẫn ảnh đã Watermark cần gửi: ")
    send_file(image_to_send)