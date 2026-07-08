from Crypto.PublicKey import RSA
from Crypto.Cipher import DES, PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA512
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad
import base64
import os

# ==========================================
# 1. HÀM SINH KHÓA RSA (Chạy 1 lần duy nhất)
# ==========================================
def generate_rsa_key_pair(folder_path, prefix=""):
    """Tạo cặp khóa RSA 2048-bit và lưu thành file .pem"""
    key = RSA.generate(2048)
    private_key = key.export_key()
    public_key = key.publickey().export_key()
    
    os.makedirs(folder_path, exist_ok=True)
    with open(os.path.join(folder_path, f"{prefix}private.pem"), "wb") as f:
        f.write(private_key)
    with open(os.path.join(folder_path, f"{prefix}public.pem"), "wb") as f:
        f.write(public_key)
    print(f"[+] Đã tạo thành công cặp khóa RSA cho {prefix.strip('_')}")

# ==========================================
# 2. RSA: KÝ SỐ & XÁC THỰC (Dành cho Metadata)
# ==========================================
def sign_data(data_string, private_key_path):
    # 1. Băm dữ liệu
    hash_obj = SHA512.new(data_string.encode('utf-8'))
    # 2. Đọc khóa Private
    key = RSA.import_key(open(private_key_path).read())
    # 3. Ký số
    signature = pkcs1_15.new(key).sign(hash_obj)
    # 4. Trả về dạng chuỗi
    return base64.b64encode(signature).decode('utf-8')

def verify_signature(data_string, signature_b64, public_key_path):
    """Xác thực chữ ký số bằng RSA Public Key"""
    hash_obj = SHA512.new(data_string.encode('utf-8'))
    key = RSA.import_key(open(public_key_path).read())
    signature = base64.b64decode(signature_b64)
    try:
        pkcs1_15.new(key).verify(hash_obj, signature)
        return True
    except (ValueError, TypeError):
        return False

# ==========================================
# 3. RSA: BỌC KHÓA (Mã hóa SessionKey)
# ==========================================
def encrypt_session_key(session_key_bytes, public_key_path):
    """Mã hóa SessionKey của DES bằng Public Key của người nhận"""
    key = RSA.import_key(open(public_key_path).read())
    cipher_rsa = Cipher_PKCS1_v1_5.new(key)
    enc_key = cipher_rsa.encrypt(session_key_bytes)
    return base64.b64encode(enc_key).decode('utf-8')

def decrypt_session_key(enc_key_b64, private_key_path):
    """Giải mã lấy lại SessionKey bằng Private Key của mình"""
    key = RSA.import_key(open(private_key_path).read())
    cipher_rsa = Cipher_PKCS1_v1_5.new(key)
    enc_key_bytes = base64.b64decode(enc_key_b64)
    # Trả về khóa gốc (nếu lỗi sẽ trả về chuỗi ngẫu nhiên Sentinel)
    sentinel = get_random_bytes(8)
    return cipher_rsa.decrypt(enc_key_bytes, sentinel)

# ==========================================
# 4. DES: MÃ HÓA & GIẢI MÃ (Dành cho File Ảnh)
# ==========================================
def encrypt_file_des(file_path):
    # 1. Sinh ngẫu nhiên SessionKey (8 bytes) và IV (8 bytes)
    session_key = get_random_bytes(8)
    iv = get_random_bytes(8)
    # 2. Khởi tạo thuật toán DES
    cipher_des = DES.new(session_key, DES.MODE_CBC, iv)
    # 3. Đọc file ảnh và thêm Padding PKCS#7 (để chia hết cho 8)
    with open(file_path, "rb") as f:
        file_data = f.read()
    padded_data = pad(file_data, DES.block_size)
    # 4. Mã hóa
    ciphertext = cipher_des.encrypt(padded_data)
    return iv, ciphertext, session_key

def decrypt_file_des(iv_bytes, ciphertext_bytes, session_key_bytes, output_path):
    """Giải mã DES và lưu lại thành file ảnh"""
    cipher_des = DES.new(session_key_bytes, DES.MODE_CBC, iv_bytes)
    padded_data = cipher_des.decrypt(ciphertext_bytes)
    
    # Gỡ bỏ Padding
    try:
        original_data = unpad(padded_data, DES.block_size)
        with open(output_path, "wb") as f:
            f.write(original_data)
        return True
    except ValueError:
        return False # Lỗi giải mã hoặc sai khóa

# ==========================================
# 5. HÀM BĂM TOÀN VẸN (SHA-512 cho Gói tin)
# ==========================================
def calculate_integrity_hash(iv_bytes, ciphertext_bytes):
    combined_data = iv_bytes + ciphertext_bytes
    hash_obj = SHA512.new(combined_data)
    return hash_obj.hexdigest() # Trả về chuỗi Hex để nhét vào JSON 