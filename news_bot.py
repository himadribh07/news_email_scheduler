import os
import re
import tempfile
from datetime import datetime
from google.genai import client
from dotenv import load_dotenv
from gtts import gTTS
import smtplib
from email.message import EmailMessage

# -----------------------------
# LOAD ENV VARIABLES
# -----------------------------
load_dotenv()

API_KEY = os.getenv("API_KEY")
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")

if not all([API_KEY, EMAIL_ADDRESS, EMAIL_PASSWORD, RECEIVER_EMAIL]):
    raise ValueError("Missing required environment variables.")

# -----------------------------
# INIT GEMINI CLIENT
# -----------------------------
cl = client.Client(api_key=API_KEY)

# -----------------------------
# TEXT CLEANER
# -----------------------------
def clean_text_for_output(text: str) -> str:
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = re.sub(r"\*", "", text)
    text = re.sub(r"^\s*-\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[#@&]", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# -----------------------------
# GENERATE NEWS
# -----------------------------
def generate_news_text():
    today = datetime.now().strftime("%Y-%m-%d")

    prompt = f"""
    You are a professional news editor.

    Give factual, concise India-focused news items from the last 24 hours only.

    STRICT RULES:
    - Bullet points only
    - Format: **Headline** — one-line factual detail
    - Max 20–25 words per detail
    - No opinions
    - No speculation
    - Clean neutral tone
    - Cover: Breaking, Politics, Finance, Sports, Technology

    Date reference: {today}
    """

    interaction = cl.interactions.create(
        model="gemini-2.5-flash",
        input=prompt,
        tools=[{"type": "google_search"}]
    )

    text_output = next((o for o in interaction.outputs if o.type == "text"), None)

    if not text_output:
        raise RuntimeError("No text output from Gemini.")

    return clean_text_for_output(text_output.text)

# -----------------------------
# GENERATE AUDIO
# -----------------------------
def generate_news_audio(news_text):
    temp_dir = tempfile.gettempdir()
    audio_path = os.path.join(temp_dir, "daily_news.mp3")

    tts = gTTS(news_text)
    tts.save(audio_path)

    return audio_path

# -----------------------------
# SEND EMAIL
# -----------------------------
def send_email(audio_path):
    msg = EmailMessage()
    msg["Subject"] = "Daily 6AM News Briefing"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = RECEIVER_EMAIL
    msg.set_content("Attached is your daily AI-generated news briefing.")

    with open(audio_path, "rb") as f:
        file_data = f.read()

    msg.add_attachment(
        file_data,
        maintype="audio",
        subtype="mpeg",
        filename="daily_news.mp3"
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        smtp.send_message(msg)

# -----------------------------
# MAIN EXECUTION
# -----------------------------
def main():
    print("Generating news...")
    news_text = generate_news_text()

    print("Creating audio...")
    audio_path = generate_news_audio(news_text)

    print("Sending email...")
    send_email(audio_path)

    print("Done.")

if __name__ == "__main__":
    main()
