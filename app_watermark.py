import os
import shutil
import gradio as gr  # type: ignore   
from PIL import Image, ImageDraw, ImageFont  # type: ignore
from datetime import datetime

# ==========================================
# 1. HÀM XỬ LÝ LÕI (WATERMARK & BACKUP)
# ==========================================
def process_watermark_center(image_path, text, output_path, backup_path=None):
    base_image = Image.open(image_path).convert("RGBA")
    width, height = base_image.size
    # Tạo lớp watermark
    txt_layer = Image.new("RGBA", base_image.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(txt_layer)
    # Cấu hình font (Tăng size để in vào giữa cho rõ)
    font_size = int(height / 10)
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()
    # Tính toán vị trí chính giữa
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1] 
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    # Vẽ chữ "Tus" vào giữa
    draw.text((x, y), text, fill=(255, 255, 255, 180), font=font)
    # Nếu là ảnh gốc lần đầu, tạo bản sao lưu trước khi gộp layer
    if backup_path:
        shutil.copy(image_path, backup_path)
    watermarked_image = Image.alpha_composite(base_image, txt_layer).convert("RGB")
    watermarked_image.save(output_path, "JPEG")
    return watermarked_image

# ==========================================
# 2. LOGIC GIAO DIỆN
# ==========================================
def handle_system(danh_sach_file, action_type):
    if not danh_sach_file:
        return [], [], "Vui lòng chọn ít nhất một ảnh!"

    current_dir = os.path.dirname(os.path.abspath(__file__))
    backup_dir = os.path.join(current_dir, "System_Backups")
    os.makedirs(backup_dir, exist_ok=True)
    
    thoi_gian = datetime.now().strftime("%Y%m%d_%H%M%S")
    thu_muc_xuat = os.path.join(current_dir, f"Xuat_File_{thoi_gian}")
    os.makedirs(thu_muc_xuat, exist_ok=True)

    ket_qua_goc = []
    ket_qua_moi = []
    log = ""

    for path in danh_sach_file[:10]:
        filename = os.path.basename(path)
        name, ext = os.path.splitext(filename)
        backup_file = os.path.join(backup_dir, f"{name}_original{ext}")
        output_file = os.path.join(thu_muc_xuat, f"{name}_processed.jpg")

        if action_type == "Đóng dấu (Tus)":
            # Kiểm tra xem đã có watermark chưa
            is_already_watermarked = "_watermarked" in name or os.path.exists(backup_file)
            # Chỉ tạo backup nếu chưa từng được lưu
            bp = backup_file if not is_already_watermarked else None
            img = process_watermark_center(path, "Tus", output_file, bp)
            ket_qua_goc.append(Image.open(path))
            ket_qua_moi.append(img)
            log += f"✅ Đã đóng dấu: {filename} {'(Không thể khôi phục sau này)' if is_already_watermarked else '(Có thể khôi phục)'}\n"

        elif action_type == "Khôi phục ảnh gốc":
            if os.path.exists(backup_file):
                shutil.copy(backup_file, output_file)
                ket_qua_goc.append(Image.open(path))
                ket_qua_moi.append(Image.open(output_file))
                log += f"♻️ Đã khôi phục: {filename}\n"
            else:
                log += f"❌ Thất bại: {filename} không có bản lưu gốc (Irreversible).\n"
                ket_qua_goc.append(Image.open(path))
                ket_qua_moi.append(Image.open(path))

    return ket_qua_goc, ket_qua_moi, log

# ==========================================
# 3. GIAO DIỆN GRADIO
# ==========================================
with gr.Blocks() as demo:
    gr.Markdown("# 🛡️ Hệ thống Mật mã & Bản quyền Ảnh")
    with gr.Row():
        input_files = gr.File(label="Kéo thả tối đa 10 ảnh", file_count="multiple", type="filepath")
    with gr.Row():
        btn_mark = gr.Button("🖋️ Đóng dấu 'Tus'", variant="primary")
        btn_recover = gr.Button("♻️ Khôi phục ảnh gốc", variant="secondary")
    status = gr.Textbox(label="Nhật ký hệ thống")
    with gr.Row():
        col_before = gr.Gallery(label="Trước khi xử lý")
        col_after = gr.Gallery(label="Sau khi xử lý")

    btn_mark.click(fn=handle_system, inputs=[input_files, gr.State("Đóng dấu (Tus)")], outputs=[col_before, col_after, status])
    btn_recover.click(fn=handle_system, inputs=[input_files, gr.State("Khôi phục ảnh gốc")], outputs=[col_before, col_after, status])

if __name__ == "__main__":
    demo.launch()