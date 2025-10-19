import os, subprocess, uuid, requests, json
from faster_whisper import WhisperModel

# === CONFIG ===
VIDEO_PATH = r"D:\quality automation\T-5029.mp4"   # <— put your video path here
LANG_HINT = "ar"
QUESTION = "استخرج أهم 5 قرارات قابلة للتنفيذ مع ذكر الزمن المرتبط بكل قرار."
DOCS = [
    {"title": "Quality Comments V1062025", "text": "Quality Comments"}
]
USE_GPU = False                  # True if you have CUDA working
USE_OLLAMA = True               # False to skip LLM analysis
OLLAMA_MODEL = "gemma3n:e2b"    # Using Gemma 3 nano enhanced
OLLAMA_URL = "http://localhost:11434/api/generate"

def ffmpeg_to_wav(src, dst):
    subprocess.run(["ffmpeg","-y","-i",src,"-ac","1","-ar","16000",dst],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

def is_ollama_up():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        return r.ok
    except Exception:
        return False

def ollama_generate(prompt, system=""):
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "system": system, "stream": False}
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=600)
        if not r.ok:
            print(f"⚠️ Ollama generate failed: {r.status_code} {r.reason} for {OLLAMA_URL}")
            return ""
        return r.json().get("response","" ).strip()
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Ollama request error: {e}")
        return ""

def main():
    os.makedirs("tmp", exist_ok=True)
    raw = VIDEO_PATH
    if not os.path.exists(raw):
        raise FileNotFoundError(f"Video not found: {raw}")

    print("🎬 Extracting audio…")
    wav = f"tmp/{uuid.uuid4()}.wav"
    ffmpeg_to_wav(raw, wav)

    print("🗣️  Transcribing with Faster-Whisper…")
    device = "cuda" if USE_GPU else "cpu"
    compute = "float16" if USE_GPU else "int8"
    print("🔄 Downloading Whisper model (this might take a while)...")
    asr = WhisperModel("base", device=device, compute_type=compute, download_root="./models")
    segments, info = asr.transcribe(
        wav, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300),
        language=LANG_HINT, word_timestamps=True
    )

    # Build a compact transcript with timestamps
    lines = [f"[{s.start:.2f}–{s.end:.2f}] {s.text.strip()}" for s in segments]
    transcript = "\n".join(lines)
    open("transcript_preview.txt","w",encoding="utf-8").write(transcript[:20000])

    print("✅ Transcription done. Saved preview to transcript_preview.txt")

    # Save full transcript
    with open("transcript.txt", "w", encoding="utf-8") as f:
        f.write(transcript)
        
    if USE_OLLAMA:
        if not is_ollama_up():
            print("\n⚠️ Ollama not running. To use AI analysis:")
            print("1. Install Ollama from https://ollama.ai")
            print("2. Run: ollama run gemma2:2b")
            print("3. Try this script again")
            return
            
        print("\n🧠 Running Gemma (via Ollama) for chapters/highlights…")
        try:
            docs_txt = "\n\n".join([f"### {d['title']}\n{d['text'][:4000]}" for d in DOCS])
            system = (
                "أنت مساعد ذكي يتعامل مع العربية العامية المصرية بدون تحويل للفصحى. "
                "عند إعطاء ملخصات، أعطِ عناوين فصول بعلامات زمنية."
            )
            ask = f"""المُدخل: تفريغ نصّي لفيديو طويل باللهجة المصرية.
المطلوب:
1) عناوين فصول زمنية: [بداية–نهاية] عنوان موجز.
2) Highlights لكل فصل.
3) مهام/نقاط عمل إن وجدت.
4) اعتمد عند الحاجة على المستندات التالية دون اختلاق:
{docs_txt or '[لا توجد مستندات]'}
التفريغ:
{transcript[:28000]}
"""
            chapters = ollama_generate(ask, system=system)
            if chapters.strip():
                with open("chapters_highlights.md", "w", encoding="utf-8") as f:
                    f.write(chapters)
                print("📄 Saved chapters to chapters_highlights.md")

            if QUESTION:
                qa_prompt = f"السؤال: {QUESTION}\n\nاعتمد على التفريغ والمستندات أعلاه وقدّم إجابة مُحكمة مع ذكر العلامات الزمنية عند اللزوم."
                qa = ollama_generate(qa_prompt, system=system)
                if qa.strip():
                    with open("qa.md", "w", encoding="utf-8") as f:
                        f.write(qa)
                    print("📄 Saved Q&A response to qa.md")
        except Exception as e:
            print(f"\n⚠️ Error during Ollama analysis: {str(e)}")
            print("Skipping AI analysis, but transcription is still available.")
    else:
        if USE_OLLAMA:
            print("⚠️ Ollama not reachable on http://localhost:11434. Skipping LLM analysis.")
        print("Done. You can still use the transcript_preview.txt.")

if __name__ == "__main__":
    main()
