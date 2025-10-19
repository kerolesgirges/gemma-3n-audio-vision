import os, subprocess, uuid
from faster_whisper import WhisperModel

# === CONFIG ===
VIDEO_PATH = r"D:\quality automation\T-5029.mp4"   # <— put your video path here
LANG_HINT = "ar"

def ffmpeg_to_wav(src, dst):
    subprocess.run(["ffmpeg","-y","-i",src,"-ac","1","-ar","16000",dst],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

def main():
    os.makedirs("tmp", exist_ok=True)
    raw = VIDEO_PATH
    if not os.path.exists(raw):
        raise FileNotFoundError(f"Video not found: {raw}")

    print("🎬 Extracting audio…")
    wav = f"tmp/{uuid.uuid4()}.wav"
    ffmpeg_to_wav(raw, wav)

    print("🗣️ Transcribing with Faster-Whisper…")
    device = "cpu"
    compute = "int8"
    
    print("🔄 Downloading Whisper model (this might take a while)...")
    model = WhisperModel("base", device=device, compute_type=compute, download_root="./models")
    
    print("🔄 Processing audio...")
    segments, info = model.transcribe(
        wav, 
        vad_filter=True, 
        vad_parameters=dict(min_silence_duration_ms=300),
        language=LANG_HINT, 
        word_timestamps=True
    )

    # Save transcript
    lines = [f"[{s.start:.2f}–{s.end:.2f}] {s.text.strip()}" for s in segments]
    transcript = "\n".join(lines)
    with open("transcript.txt", "w", encoding="utf-8") as f:
        f.write(transcript)
    print("✅ Transcription saved to transcript.txt")

if __name__ == "__main__":
    main()