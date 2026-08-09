import asyncio
import os
import re
import shutil
import tempfile
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from mutagen import File as MutagenFile


BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "0"))

OUTPUT_COMMENT = "Telegram: @Delyarofficial"

dp = Dispatcher()


def clean_metadata(value: str) -> str:
    if not value:
        return ""

    patterns = [
        r"telegram\s*:\s*@?\w+",
        r"https?://t\.me/\S+",
        r"t\.me/\S+",
        r"telegram\.me/\S+",
        r"join\s+channel",
        r"join\s+us",
        r"عضو\s+شوید",
        r"عضویت",
        r"کانال",
    ]

    result = value

    for pattern in patterns:
        result = re.sub(
            pattern,
            "",
            result,
            flags=re.IGNORECASE
        )

    result = re.sub(
        r"\s{2,}",
        " ",
        result
    )

    return result.strip(" -_|")


def get_metadata(input_file: Path):

    title = ""
    artist = ""
    album = ""

    try:
        audio = MutagenFile(
            str(input_file),
            easy=True
        )

        if audio:

            title = str(
                audio.get("title", [""])[0]
            )

            artist = str(
                audio.get("artist", [""])[0]
            )

            album = str(
                audio.get("album", [""])[0]
            )

    except Exception:
        pass

    return (
        clean_metadata(title),
        clean_metadata(artist),
        clean_metadata(album)
    )


async def process_mp3(
    input_file: Path,
    output_file: Path
):

    title, artist, album = get_metadata(
        input_file
    )

    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",

        "-i",
        str(input_file),

        "-map",
        "0:a:0",

        "-map",
        "0:v:0?",

        "-c:a",
        "libmp3lame",

        "-q:a",
        "2",

        "-c:v",
        "copy",

        "-map_metadata",
        "-1",

        "-metadata",
        f"title={title}",

        "-metadata",
        f"artist={artist}",

        "-metadata",
        f"album={album}",

        "-metadata",
        f"comment={OUTPUT_COMMENT}",

        str(output_file)
    ]

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    stdout, stderr = await process.communicate()

    if process.returncode != 0:

        error = stderr.decode(
            errors="ignore"
        )

        raise RuntimeError(
            error[-3000:]
        )


def is_allowed_user(
    message: Message
) -> bool:

    if ADMIN_USER_ID == 0:
        return False

    if not message.from_user:
        return False

    return (
        message.from_user.id
        == ADMIN_USER_ID
    )


@dp.message(CommandStart())
async def start_handler(
    message: Message
):

    if not is_allowed_user(message):

        await message.answer(
            "⛔️ این ربات خصوصی است."
        )

        return

    await message.answer(
        "🎵 Delyar Studio آماده‌ست.\n\n"
        "فایل MP3 رو بفرست تا برات تمیزش کنم.\n\n"
        "🏷 تبلیغات و تگ‌های اضافی حذف میشن\n"
        "👤 Artist اصلی حفظ میشه\n"
        "📌 Telegram: @Delyarofficial"
    )


@dp.message(F.audio)
async def audio_handler(
    message: Message,
    bot: Bot
):

    if not is_allowed_user(message):

        await message.answer(
            "⛔️ این ربات خصوصی است."
        )

        return

    status = await message.answer(
        "⏳ دارم آهنگ رو آماده می‌کنم..."
    )

    temp_dir = Path(
        tempfile.mkdtemp(
            prefix="delyar_music_"
        )
    )

    try:

        input_file = (
            temp_dir / "input.mp3"
        )

        output_file = (
            temp_dir
            / "DelyarOfficial.mp3"
        )

        await bot.download(
            message.audio,
            destination=input_file
        )

        await process_mp3(
            input_file,
            output_file
        )

        await message.answer_document(
            document=output_file,
            caption=(
                "🎵 آماده شد\n\n"
                "📥 @Delyarofficial"
            )
        )

        await status.delete()

    except Exception as error:

        await status.edit_text(
            "❌ پردازش فایل انجام نشد.\n\n"
            f"خطا: {str(error)[:1000]}"
        )

    finally:

        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )


@dp.message(F.document)
async def document_handler(
    message: Message,
    bot: Bot
):

    if not is_allowed_user(message):

        await message.answer(
            "⛔️ این ربات خصوصی است."
        )

        return

    filename = (
        message.document.file_name
        or ""
    ).lower()

    if not filename.endswith(".mp3"):

        await message.answer(
            "❌ فعلاً فقط فایل MP3 قبول می‌کنم."
        )

        return

    status = await message.answer(
        "⏳ دارم آهنگ رو آماده می‌کنم..."
    )

    temp_dir = Path(
        tempfile.mkdtemp(
            prefix="delyar_music_"
        )
    )

    try:

        input_file = (
            temp_dir / "input.mp3"
        )

        output_file = (
            temp_dir
            / "DelyarOfficial.mp3"
        )

        await bot.download(
            message.document,
            destination=input_file
        )

        await process_mp3(
            input_file,
            output_file
        )

        await message.answer_document(
            document=output_file,
            caption=(
                "🎵 آماده شد\n\n"
                "📥 @Delyarofficial"
            )
        )

        await status.delete()

    except Exception as error:

        await status.edit_text(
            "❌ پردازش فایل انجام نشد.\n\n"
            f"خطا: {str(error)[:1000]}"
        )

    finally:

        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )


async def health_check(
    request
):

    return web.Response(
        text="Delyar Studio is alive ✅"
    )


async def start_web_server():

    app = web.Application()

    app.router.add_get(
        "/",
        health_check
    )

    runner = web.AppRunner(app)

    await runner.setup()

    port = int(
        os.getenv(
            "PORT",
            "10000"
        )
    )

    site = web.TCPSite(
        runner,
        "0.0.0.0",
        port
    )

    await site.start()

    print(
        f"Health server running on port {port}"
    )


async def main():

    if not BOT_TOKEN:

        raise RuntimeError(
            "BOT_TOKEN is not configured."
        )

    if ADMIN_USER_ID == 0:

        raise RuntimeError(
            "ADMIN_USER_ID is not configured."
        )

    bot = Bot(
        token=BOT_TOKEN
    )

    await start_web_server()

    print(
        "Delyar Studio is running..."
    )

    try:

        await dp.start_polling(bot)

    finally:

        await bot.session.close()


if __name__ == "__main__":

    asyncio.run(main())
