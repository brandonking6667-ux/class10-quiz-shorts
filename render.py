
import os
import subprocess
import requests
import textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
DURATION_QUESTION = 9
DURATION_ANSWER = 8
TOTAL_DURATION = DURATION_QUESTION + DURATION_ANSWER

# Read quiz details
question = os.environ["QUESTION"]
options = [
    ("A", os.environ["OPTION_A"]),
    ("B", os.environ["OPTION_B"]),
    ("C", os.environ["OPTION_C"]),
    ("D", os.environ["OPTION_D"]),
]
answer = os.environ["ANSWER"].strip().upper()
explanation = os.environ["EXPLANATION"]
background_url = os.environ["BACKGROUND_URL"]

if answer not in ["A", "B", "C", "D"]:
    raise ValueError("Answer must be A, B, C or D")

# Download background video
print("Downloading Flow background...")
response = requests.get(background_url, timeout=120)
response.raise_for_status()

with open("background.mp4", "wb") as f:
    f.write(response.content)

if os.path.getsize("background.mp4") == 0:
    raise ValueError("Background video is empty")

# Fonts
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size, bold=False):
    path = BOLD_PATH if bold else FONT_PATH
    return ImageFont.truetype(path, size)

def wrap_text(draw, text, selected_font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = (current + " " + word).strip()
        if draw.textbbox((0, 0), test, font=selected_font)[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines

def draw_wrapped(draw, text, x, y, selected_font,
                 max_width, fill, spacing=14):
    lines = wrap_text(draw, text, selected_font, max_width)

    for line in lines:
        draw.text((x, y), line, font=selected_font, fill=fill)
        box = draw.textbbox((x, y), line, font=selected_font)
        y += box[3] - box[1] + spacing

    return y

def make_overlay(filename, show_answer=False):
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Main translucent quiz panel
    draw.rounded_rectangle(
        (65, 240, 1015, 1640),
        radius=45,
        fill=(10, 20, 48, 225),
        outline=(100, 160, 255, 255),
        width=4
    )

    # Header
    draw.text(
        (110, 290),
        "CLASS 10  |  WB BOARD",
        font=font(35, True),
        fill=(120, 210, 255, 255)
    )

    draw.text(
        (110, 370),
        "DAILY KNOWLEDGE QUIZ",
        font=font(45, True),
        fill=(255, 220, 100, 255)
    )

    y = 490

    # Question
    y = draw_wrapped(
        draw, question, 110, y,
        font(48, True), 850,
        (255, 255, 255, 255), 20
    )

    y += 55

    if not show_answer:
        for letter, option in options:
            draw.rounded_rectangle(
                (105, y, 975, y + 125),
                radius=22,
                fill=(40, 65, 105, 245)
            )

            draw.text(
                (135, y + 30),
                letter + ".",
                font=font(42, True),
                fill=(255, 220, 100, 255)
            )

            draw_wrapped(
                draw, option, 205, y + 30,
                font(35), 720,
                (255, 255, 255, 255), 8
            )

            y += 150

        draw.text(
            (205, 1390),
            "PAUSE & ANSWER!",
            font=font(43, True),
            fill=(255, 220, 80, 255)
        )

    else:
        draw.rounded_rectangle(
            (110, y, 970, y + 150),
            radius=25,
            fill=(25, 115, 75, 245)
        )

        correct_option = next(
            option for letter, option in options if letter == answer
        )

        draw.text(
            (145, y + 20),
            "CORRECT ANSWER: " + answer,
            font=font(43, True),
            fill=(255, 255, 255, 255)
        )

        draw_wrapped(
            draw, correct_option, 145, y + 85,
            font(32, True), 780,
            (255, 255, 255, 255), 8
        )

        y += 210

        draw.text(
            (120, y),
            "EXPLANATION",
            font=font(42, True),
            fill=(255, 220, 100, 255)
        )

        y += 90

        draw_wrapped(
            draw, explanation, 120, y,
            font(36), 820,
            (255, 255, 255, 255), 18
        )

        draw.text(
            (190, 1430),
            "FOLLOW FOR DAILY QUIZZES!",
            font=font(36, True),
            fill=(120, 220, 255, 255)
        )

    image.save(filename)

# Generate question and answer screens
make_overlay("question.png", False)
make_overlay("answer.png", True)

# Render with FFmpeg
print("Rendering animated quiz video...")

command = [
    "ffmpeg", "-y",
    "-stream_loop", "-1",
    "-i", "background.mp4",
    "-loop", "1", "-i", "question.png",
    "-loop", "1", "-i", "answer.png",
    "-filter_complex",
    (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1[bg];"
        "[bg][1:v]overlay=0:0:enable='between(t,0,9)'[v1];"
        "[v1][2:v]overlay=0:0:enable='between(t,9,17)'[v]"
    ),
    "-map", "[v]",
    "-t", str(TOTAL_DURATION),
    "-r", "30",
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    "quiz-short.mp4"
]

subprocess.run(command, check=True)

if not os.path.exists("quiz-short.mp4"):
    raise RuntimeError("Video rendering failed")

print("SUCCESS: quiz-short.mp4 created")
print("Video duration: 17 seconds")
print("Resolution: 1080x1920")
