import os, zipfile
from flask import Flask, request, render_template
from werkzeug.utils import secure_filename
from PIL import Image, ImageDraw, ImageFont, ImageColor
import openpyxl

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "uploads")
OUTPUT_FOLDER = os.environ.get("OUTPUT_FOLDER", "static/outputs")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

IMAGE_SIZE = (1080, 1350)
MARGIN = 80

def wrap_text(draw, text, font, max_width):
    words, lines, line = text.split(), [], ""
    for w in words:
        test_line = w if not line else f"{line} {w}"
        if draw.textlength(test_line, font=font) <= max_width:
            line = test_line
        else:
            if line: lines.append(line)
            line = w
    if line: lines.append(line)
    return "\n".join(lines)

def draw_text_with_effects(draw, pos, text, font, fill,
                           stroke=False, stroke_color=(0,0,0), stroke_width=2,
                           shadow=False, shadow_offset=(3,3)):
    x, y = pos
    if shadow:
        sx, sy = shadow_offset
        draw.text((x+sx, y+sy), text, font=font, fill=(0,0,0))
    if stroke:
        for ox in range(-stroke_width, stroke_width+1):
            for oy in range(-stroke_width, stroke_width+1):
                if ox == 0 and oy == 0: continue
                draw.text((x+ox, y+oy), text, font=font, fill=stroke_color)
    draw.text((x, y), text, font=font, fill=fill)

def create_gradient(size, top_color=(80,80,80), bottom_color=(0,0,0)):
    width, height = size
    base = Image.new("RGB", size, top_color)
    draw = ImageDraw.Draw(base)
    tr,tg,tb = top_color
    br,bg,bb = bottom_color
    for y in range(height):
        ratio = y / height
        r = int(tr*(1-ratio) + br*ratio)
        g = int(tg*(1-ratio) + bg*ratio)
        b = int(tb*(1-ratio) + bb*ratio)
        draw.line([(0,y),(width,y)], fill=(r,g,b))
    return base

def create_image(quote, author, filename, font_path="Teko-Bold.ttf",
                 font_color="#FFFFFF", top_color="#505050", bottom_color="#000000",
                 stroke=False, stroke_color="#000000", stroke_size=2,
                 shadow=False, shadow_offset=(3,3),
                 quote_size=72, author_size=48,
                 quote_offset_y=0, author_offset_y=0):
    width, height = IMAGE_SIZE
    img = create_gradient((width,height),
                          top_color=ImageColor.getrgb(top_color),
                          bottom_color=ImageColor.getrgb(bottom_color))
    draw = ImageDraw.Draw(img)

    try:
        quote_font = ImageFont.truetype(font_path, quote_size)
        author_font = ImageFont.truetype(font_path, author_size)
    except Exception:
        quote_font = ImageFont.load_default()
        author_font = ImageFont.load_default()

    max_width = width - 2*MARGIN
    wrapped_quote = wrap_text(draw, quote.strip(), quote_font, max_width)
    q_bbox = draw.multiline_textbbox((0,0), wrapped_quote, font=quote_font, align="center", spacing=10)
    q_w, q_h = q_bbox[2]-q_bbox[0], q_bbox[3]-q_bbox[1]
    q_x, q_y = (width - q_w) / 2, (height - q_h) / 2 + quote_offset_y
    draw_text_with_effects(draw, (q_x, q_y), wrapped_quote, quote_font, font_color,
                           stroke, stroke_color, stroke_size, shadow, shadow_offset)

    author_text = f"- {author.strip()}"
    a_bbox = draw.textbbox((0,0), author_text, font=author_font)
    a_w, a_h = a_bbox[2]-a_bbox[0], a_bbox[3]-a_bbox[1]
    a_x, a_y = (width - a_w) / 2, height - a_h - MARGIN + author_offset_y
    draw_text_with_effects(draw, (a_x, a_y), author_text, author_font, font_color,
                           stroke, stroke_color, stroke_size, shadow, shadow_offset)

    out_path = os.path.join(OUTPUT_FOLDER, filename)
    img.save(out_path)
    return out_path

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("file")
        if not file:
            return "No file uploaded", 400
        fname = secure_filename(file.filename)
        filepath = os.path.join(UPLOAD_FOLDER, fname)
        file.save(filepath)

        font_color = request.form.get("font_color", "#FFFFFF")
        top_color = request.form.get("top_color", "#505050")
        bottom_color = request.form.get("bottom_color", "#000000")
        stroke = request.form.get("stroke") == "yes"
        stroke_color = request.form.get("stroke_color", "#000000")
        stroke_size = int(request.form.get("stroke_size", 2))
        shadow = request.form.get("shadow") == "yes"
        shadow_x = int(request.form.get("shadow_x", 3))
        shadow_y = int(request.form.get("shadow_y", 3))
        quote_size = int(request.form.get("quote_size", 72))
        author_size = int(request.form.get("author_size", 48))
        quote_offset_y = int(request.form.get("quote_offset_y", 0))
        author_offset_y = int(request.form.get("author_offset_y", 0))

        wb = openpyxl.load_workbook(filepath)
        sh = wb.active

        if "preview" in request.form:
            quote = sh.cell(row=1, column=1).value
            author = sh.cell(row=1, column=2).value
            preview_file = "preview.png"
            create_image(str(quote), str(author), preview_file,
                         font_color=font_color, top_color=top_color, bottom_color=bottom_color,
                         stroke=stroke, stroke_color=stroke_color, stroke_size=stroke_size,
                         shadow=shadow, shadow_offset=(shadow_x, shadow_y),
                         quote_size=quote_size, author_size=author_size,
                         quote_offset_y=quote_offset_y, author_offset_y=author_offset_y)
            return render_template("gallery.html", files=[preview_file], zipfile=None)

        generated_files = []
        for row in range(1, sh.max_row+1):
            quote = sh.cell(row=row, column=1).value
            author = sh.cell(row=row, column=2).value
            if not quote or not author: continue
            filename = f"quote_row_{row}.png"
            create_image(str(quote), str(author), filename,
                         font_color=font_color, top_color=top_color, bottom_color=bottom_color,
                         stroke=stroke, stroke_color=stroke_color, stroke_size=stroke_size,
                         shadow=shadow, shadow_offset=(shadow_x, shadow_y),
                         quote_size=quote_size, author_size=author_size,
                         quote_offset_y=quote_offset_y, author_offset_y=author_offset_y)
            generated_files.append(filename)

        zip_path = os.path.join(OUTPUT_FOLDER, "quotes.zip")
        with zipfile.ZipFile(zip_path, "w") as zipf:
            for f in generated_files:
                zipf.write(os.path.join(OUTPUT_FOLDER, f), f)

        return render_template("gallery.html", files=generated_files, zipfile="quotes.zip")

    return render_template("index.html")
