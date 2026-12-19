
import asyncio
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageOps
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

# Project folders
ROOT = Path(__file__).parent
SCRIPT = ROOT / "scripts" / "my_script.txt"
MONKEY = ROOT / "characters" / "monkey_reference.png"
STORYBOARD = ROOT / "references" / "storyboard.png"
OUTPUT = ROOT / "output"
TEMP = OUTPUT / "temp"

WIDTH, HEIGHT = 1280, 720
VOICE = "en-US-GuyNeural"

SCENES = [
    {
        "title": "THE WORLD",
        "narration": "In this world, apes are considered the lowest class. "
        "Our monkey walks through the city as people stare, laugh, and point at him."
    },
    {
        "title": "THE HUMILIATION",
        "narration": "The monkey tries to enter a fancy restaurant. "
        "The guard blocks his way. Sorry, monkeys aren't allowed in here. "
        "But I'm literally just trying to eat, the monkey replies."
    },
    {
        "title": "THE DISCOVERY",
        "narration": "The monkey finds a mysterious golden card on the ground. "
        "What he didn't know was that this card would change everything."
    },
    {
        "title": "THE SECRET",
        "narration": "The monkey discovers a secret underground facility. "
        "Inside, he finds evidence that apes were once the rulers of the entire world."
    },
    {
        "title": "THE TWIST",
        "narration": "The monkey confronts the city's leader. "
        "You were never supposed to find that. "
        "Then I guess you should have hidden it better."
    }
]


def load_font(size):
    for font in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf"
    ]:
        if Path(font).exists():
            return ImageFont.truetype(font, size)
    return ImageFont.load_default()


def create_scene_image(scene, number):
    canvas = Image.new("RGB", (WIDTH, HEIGHT), (25, 22, 20))

    # Use storyboard as the visual background
    storyboard = Image.open(STORYBOARD).convert("RGB")
    background = ImageOps.fit(storyboard, (WIDTH, HEIGHT))
    canvas.paste(background, (0, 0))

    # Dark cinematic overlay
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 125))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay)

    # Add the original monkey reference
    monkey = Image.open(MONKEY).convert("RGBA")
    monkey.thumbnail((440, 560))

    x = WIDTH - monkey.width - 65
    y = (HEIGHT - monkey.height) // 2
    canvas.alpha_composite(monkey, (x, y))

    draw = ImageDraw.Draw(canvas)

    draw.text(
        (65, 75),
        f"SCENE {number}",
        font=load_font(28),
        fill=(220, 185, 105)
    )

    draw.text(
        (65, 135),
        scene["title"],
        font=load_font(54),
        fill="white"
    )

    # Cinematic scene number
    draw.text(
        (65, HEIGHT - 90),
        "IN THIS WORLD, APES ARE FORBIDDEN",
        font=load_font(22),
        fill=(220, 220, 220)
    )

    path = TEMP / f"scene_{number}.png"
    canvas.convert("RGB").save(path)
    return path


async def create_narration(text, path):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(str(path))


def main():
    if not SCRIPT.exists():
        raise FileNotFoundError(f"Missing script: {SCRIPT}")

    if not MONKEY.exists():
        raise FileNotFoundError(f"Missing monkey reference: {MONKEY}")

    if not STORYBOARD.exists():
        raise FileNotFoundError(f"Missing storyboard: {STORYBOARD}")

    OUTPUT.mkdir(exist_ok=True)
    TEMP.mkdir(exist_ok=True)

    # Confirm the original story is available
    story = SCRIPT.read_text(encoding="utf-8")
    if not story.strip():
        raise ValueError("Your story script is empty.")

    clips = []
    audio_files = []

    for number, scene in enumerate(SCENES, start=1):
        print(f"Creating scene {number}: {scene['title']}")

        image_path = create_scene_image(scene, number)

        audio_path = TEMP / f"narration_{number}.mp3"
        asyncio.run(create_narration(scene["narration"], audio_path))
        audio_files.append(audio_path)

        audio = AudioFileClip(str(audio_path))

        clip = (
            ImageClip(str(image_path))
            .with_duration(audio.duration + 1)
            .with_audio(audio)
        )

        clips.append(clip)

    print("Combining scenes...")

    final = concatenate_videoclips(clips, method="compose")

    output_file = OUTPUT / "in_this_world.mp4"

    final.write_videofile(
        str(output_file),
        fps=24,
        codec="libx264",
        audio_codec="aac"
    )

    final.close()

    for clip in clips:
        clip.close()

    print(f"VIDEO COMPLETE: {output_file}")


if __name__ == "__main__":
    main()
