import socket
import json
import base64
import os
from crypto_utils import verify_signature, decrypt_session_key, decrypt_file_des, calculate_integrity_hash, generate_rsa_key_pair

HOST = '127.0.0.1'
PORT = 5000

SERVER_DIR = "Server_Data"
os.makedirs(SERVER_DIR, exist_ok=True)

server_private = os.path.join(SERVER_DIR, "server_private.pem")
server_public = os.path.join(SERVER_DIR, "server_public.pem")
if not os.path.exists(server_private):
    generate_rsa_key_pair(SERVER_DIR, "server_")

def start_server():
    client_public = "Client_Data/client_public.pem" 
    
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)
    print(f"[*] Server đang chờ kết nối tại {HOST}:{PORT}...")

    conn, addr = server_socket.accept()
    print(f"[+] Đã kết nối với {addr}")

    try:
        # 1. Nhận Handshake từ Client
        msg = conn.recv(1024).decode('utf-8')
        print(f"\n[*] Client vừa gửi thông điệp: {msg}")
        
        if msg == "Hello!":
            # Bắt người dùng tự gõ phản hồi thay vì tự động
            reply = input("[>] Nhập tin nhắn phản hồi cho Client (VD: Ready!): ")
            conn.sendall(reply.encode('utf-8'))
            
            if reply != "Ready!":
                print("[-] Cảnh báo: Bạn đã phản hồi sai chuẩn. Quá trình gửi file có thể bị hủy.")
        else:
            print("[-] Handshake từ Client không hợp lệ (Không phải Hello!).")
            conn.sendall("Error".encode('utf-8'))
            return

        # 2. Nhận gói tin JSON (Nhận buffer lớn để chứa đủ ảnh)
        data = b""
        print("\n[*] Đang chờ Client gửi file...")
        while True:
            packet = conn.recv(4096)
            if not packet: break
            data += packet
            if b"}" in packet: break # Kết thúc JSON

        payload = json.loads(data.decode('utf-8'))
        print("[*] Đã nhận gói tin JSON, tiến hành kiểm tra...")

        # Giải nén JSON
        metadata = payload['metadata']
        iv_bytes = base64.b64decode(payload['iv'])
        cipher_bytes = base64.b64decode(payload['cipher'])
        hash_hex = payload['hash']
        sig_b64 = payload['sig']
        enc_key_b64 = payload['enc_key']

        # 3. Kiểm tra chữ ký và tính toàn vẹn
        is_sig_valid = verify_signature(metadata, sig_b64, client_public)
        calculated_hash = calculate_integrity_hash(iv_bytes, cipher_bytes)
        is_hash_valid = (calculated_hash == hash_hex)

        if is_sig_valid and is_hash_valid:
            print("[+] Chữ ký và Mã băm HỢP LỆ!")
            
            # 4. Giải mã lấy SessionKey
            session_key = decrypt_session_key(enc_key_b64, server_private)
            
            # 5. Giải mã file DES
            output_path = os.path.join(SERVER_DIR, "photo.jpg")
            success = decrypt_file_des(iv_bytes, cipher_bytes, session_key, output_path)
            
            if success:
                print(f"[+] Đã giải mã thành công và lưu tại {output_path}")
                conn.sendall("ACK".encode('utf-8'))
            else:
                print("[-] Lỗi giải mã DES.")
                conn.sendall("NACK (Lỗi giải mã)".encode('utf-8'))
        else:
            print("[-] Phát hiện giả mạo: Chữ ký hoặc Mã băm KHÔNG HỢP LỆ!")
            conn.sendall("NACK (lỗi integrity)".encode('utf-8'))

    except Exception as e:
        print(f"[-] Lỗi Server: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    start_server()