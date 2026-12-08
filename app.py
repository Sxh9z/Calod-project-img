import io
import os

from flask import Flask, request, send_file, jsonify, send_from_directory
from PIL import Image
from rembg import remove, new_session

app = Flask(__name__, static_folder="public", static_url_path="")

# مهم: نحدد الموديل "u2net" صراحة (ترخيص Apache 2.0 - مجاني للاستخدام التجاري).
# لو تركناه بدون تحديد، rembg يستخدم موديلها الافتراضي (bria-rmbg) وهذا
# ترخيصه غير تجاري ويحتاج اتفاقية مدفوعة. لا تغيّر هذا السطر إلا إذا
# تأكدت من ترخيص أي موديل بديل.
SESSION = new_session("u2net")


@app.route("/")
def index():
    return send_from_directory("public", "index.html")


@app.route("/api/process", methods=["POST"])
def process_image():
    if "image" not in request.files:
        return jsonify({"error": "ارفع صورة أول"}), 400

    file = request.files["image"]
    try:
        input_bytes = file.read()
        input_img = Image.open(io.BytesIO(input_bytes)).convert("RGBA")

        # إزالة الخلفية محليًا - بدون أي اتصال خارجي، بدون مفتاح API
        cutout = remove(input_img, session=SESSION)

        # وضع الناتج على خلفية بيضاء 800x800 بالمنتصف بدون أي قص
        canvas = Image.new("RGBA", (800, 800), (255, 255, 255, 255))
        cutout.thumbnail((760, 760), Image.LANCZOS)  # هامش بسيط حول المنتج
        x = (800 - cutout.width) // 2
        y = (800 - cutout.height) // 2
        canvas.paste(cutout, (x, y), cutout)

        final_img = canvas.convert("RGB")
        buf = io.BytesIO()
        final_img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")
    except Exception as e:
        return jsonify({"error": "صار خطأ أثناء المعالجة: " + str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
