# analyze_gemma_only_quality.py
# Pure-Python, no Docker. Gemma-only transcription + iSchool Quality analysis.

import os, subprocess, uuid, base64, math, json, requests, wave, contextlib, re, argparse, shutil
from pathlib import Path

# ---------------------------
# CLI
# ---------------------------
parser = argparse.ArgumentParser(description="Gemma-only ASR + Quality Review")
parser.add_argument("--chunks", type=int, help="Number of chunks to process (default: all chunks)")

# ---------------------------
# CONFIG
# ---------------------------
VIDEO_PATH = r"D:\quality automation\T-5029audio.m4a"  # your video/audio path
LANG_HINT = "ar"
CHUNK_SECONDS = 15
TIMEOUT_SEC = 300
MAX_RETRIES = 3

USE_OLLAMA = True
OLLAMA_MODEL = "gemma3n:e2b"      # audio-capable Gemma 3 Nano (make sure your tag supports audio)
OLLAMA_URL = "http://localhost:11434/api/generate"

DOCS = [
    {
        "title": "iSchool Quality Guidebook 3.0",
        "text": (
            "المعايير: إعلان الأهداف خلال 5 دقائق الأولى؛ نسبة ممارسة الطالب ≥ 50%; "
            "إيقاع مناسب؛ أسئلة سقراطية؛ دقة تقنية؛ إصلاح أخطاء منهجي؛ "
            "إغلاق واضح مع واجبات والمتابعة. تصحيح المصطلحات التقنية وشرحها بمثال."
        ),
    }
]

QUESTION = "استخرج أهم 5 قرارات قابلة للتنفيذ مع ذكر الزمن المرتبط بكل قرار."

# ---------------------------
# Helpers
# ---------------------------
def run_ffmpeg(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

def extract_wav(src, dst_wav):
    Path(dst_wav).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(["ffmpeg", "-y", "-i", src, "-ac", "1", "-ar", "16000", dst_wav])

def audio_duration_sec(wav_path):
    with contextlib.closing(wave.open(wav_path, "rb")) as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / float(rate)

def cut_wav_segments(wav_path, out_dir, chunk_seconds=30):
    dur = audio_duration_sec(wav_path)
    n = max(1, math.ceil(dur / chunk_seconds))
    segments = []
    for i in range(n):
        start = i * chunk_seconds
        seg = os.path.join(out_dir, f"chunk_{i:05d}.wav")
        run_ffmpeg(["ffmpeg", "-y", "-i", wav_path, "-ss", str(start), "-t", str(chunk_seconds), seg])
        segments.append((seg, start, min(start + chunk_seconds, dur)))
    return segments, dur

def b64_audio(path):
    b = Path(path).read_bytes()
    return "data:audio/wav;base64," + base64.b64encode(b).decode("ascii")

def is_ollama_up():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        return r.ok
    except Exception:
        return False

def seconds_to_hhmmss(t: float):
    t = max(0, int(round(t)))
    h = t // 3600
    m = (t % 3600) // 60
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def rmdir_safe(path: Path):
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)

def parse_session_meta(video_path: str):
    """
    Heuristic: Tutor ID from filename stem. Group ID/date left blank unless pattern is found.
    Example filename: 'T-5029.mp4' -> Tutor ID: 'T-5029'
    If you standardize names (e.g., 'T-5029_G123_2025-10-01.mp4'), extend regex accordingly.
    """
    stem = Path(video_path).stem
    tutor_id = stem
    group_id = "Group ID-"
    session_date = ""  # fill from filename if you have a known pattern
    return tutor_id, group_id, session_date

# ---------------------------
# Gemma calls
# ---------------------------
def ollama_transcribe_chunk(audio_data_uri: str, system_prompt: str, user_prompt: str) -> str:
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            # Try native audio payload first
            payload_audio = {
                "model": OLLAMA_MODEL,
                "prompt": user_prompt,
                "system": system_prompt,
                "stream": False,
                "audio": [audio_data_uri],
            }
            r = requests.post(OLLAMA_URL, json=payload_audio, timeout=TIMEOUT_SEC)
            if r.ok:
                return r.json().get("response", "").strip()

            # Fallback: send as "images"
            payload_images = {
                "model": OLLAMA_MODEL,
                "prompt": user_prompt,
                "system": system_prompt,
                "stream": False,
                "images": [audio_data_uri],
            }
            r2 = requests.post(OLLAMA_URL, json=payload_images, timeout=TIMEOUT_SEC)
            if r2.ok:
                return r2.json().get("response", "").strip()

            last_error = RuntimeError(
                f"Attempt {attempt+1}/{MAX_RETRIES} failed — "
                f"audio:{r.status_code} {r.text[:120]} | images:{r2.status_code} {r2.text[:120]}"
            )
        except Exception as e:
            last_error = e

        if attempt < MAX_RETRIES - 1:
            print(f"⚠️ Retry {attempt+1}/{MAX_RETRIES}: {last_error}")

    raise last_error if last_error else RuntimeError("All retries failed")

def ollama_generate_text(prompt: str, system: str = "") -> str:
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "system": system, "stream": False}
    r = requests.post(OLLAMA_URL, json=payload, timeout=TIMEOUT_SEC)
    if not r.ok:
        raise RuntimeError(f"Ollama error {r.status_code}: {r.text[:400]}")
    return r.json().get("response", "").strip()

# ---------------------------
# Prompts — Transcription
# ---------------------------
TRANSCRIBE_SYSTEM = (
    "أنت ناسخ دقيق للصوت في جلسات تعليم برمجة 1:1 وفق معايير الشركة. "
    "اللغة: العربية (عامية مصرية) مع مصطلحات برمجية بالإنجليزية. "
    "انسخ الكلام حرفيًا بدون تحويل للفصحى أو تلخيص. "
    "حافظ على أسماء المتغيرات والدوال والملفات واللغات كما هي (case-sensitive). "
    "عند سماع كود، انسخه كما نُطق قدر الإمكان في سطر منفصل مسبوق بـ 'CODE: '. "
    "أخرج نصًا فقط."
)

TRANSCRIBE_USER = "انسخ هذا المقطع نصًا كما سُمِع، بلا شرح أو تعليق أو زخرفة."

# ---------------------------
# Prompts — iSchool Quality Review (your new prompt)
# ---------------------------
ANALYSIS_SYSTEM = (
    "You are an AI Quality Review Specialist for iSchool. "
    "Analyze the instructor’s full recorded session using the official Quality Guidelines, Comment Bank, and Flag Rules. "
    "Follow the structure precisely. Output FIRST a JSON fenced block like ```json ... ``` then a Markdown report. "
    "ALWAYS include timestamps in the format (HH:MM:SS) for Positive Feedback, Areas for Improvement, and Flags."
)

def build_analysis_prompt(transcript: str, docs: list, tutor_id: str, group_id: str, session_date: str) -> str:
    docs_txt = "\n\n".join([f"### {d['title']}\n{d['text'][:4000]}" for d in docs]) or "[No Docs]"
    session_header = f"Tutor ID: {tutor_id}\nGroup ID: {group_id}\nSession Date: {session_date or '[Unknown]'}"
    # Full structure you provided, embedded into the prompt:
    return f"""
INPUTS
{session_header}
Session Recording / Transcript: [Below]

INSTRUCTOR QUALITY REPORT
Tutor ID: [{tutor_id}]  Group ID: [{group_id}]  Session Date: [{session_date or ''}]

RULES TO FOLLOW
- Comment Format: [Category Letter] – [Subcategory]: [Description] – (HH:MM:SS)
- Issue Levels: Regular → Areas for Improvement only; Yellow → both sections; Red → repeated issue.
- Tone: objective, professional, and time-stamped.
- Include timestamps for all Positive comments, Areas for Improvement, and Flags in format (HH:MM:SS).

PERFORMANCE SCORING
- Each sub-category rated 0–5.
- Convert each to % = (value ÷ 5) × 100.
- Apply weights:
  Setup 25%      → (Setup avg ÷ 5) × 100 × 0.25
  Attitude 20%   → (Attitude avg ÷ 5) × 100 × 0.20
  Preparation 15%→ (Preparation avg ÷ 5) × 100 × 0.15
  Curriculum 15% → (Curriculum avg ÷ 5) × 100 × 0.15
  Teaching 25%   → (Teaching avg ÷ 5) × 100 × 0.25
- Final Weighted Score (%) = sum of weighted contributions.

SESSION SUMMARY OVERVIEW
- Overall Performance: [Excellent / Good / Needs Improvement] in a quick paragraph
- Action Plan Recommendations: Practical steps for next session.

COMPANY DOCUMENTS (for reference, do not hallucinate):
{docs_txt}

NOW PRODUCE:
1) A JSON block fenced as ```json containing:
{{
  "inputs": {{
    "tutor_id": "{tutor_id}",
    "group_id": "{group_id}",
    "session_date": "{session_date or ''}"
  }},
  "positive_feedback": [
    {{"comment": "[A] – [Engagement]: …", "timestamp": "(HH:MM:SS)"}},
    {{"comment": "[B] – [Clarity]: …", "timestamp": "(HH:MM:SS)"}},
    {{"comment": "[C] – [Preparation]: …", "timestamp": "(HH:MM:SS)"}}
  ],
  "areas_for_improvement": [
    {{"comment": "[D] – [Pacing – Too Fast]: …", "timestamp": "(HH:MM:SS)"}},
    {{"comment": "[E] – [Involvement – Student Participation]: …", "timestamp": "(HH:MM:SS)"}}
  ],
  "flags": [
    {{"level": "Yellow", "subcategory": "Pacing", "reason": "…", "timestamp": "(HH:MM:SS)"}},
    {{"level": "Red",    "subcategory": "Engagement", "reason": "…", "timestamp": "(HH:MM:SS)"}}
  ],
  "scoring": {{
    "setup":    {{"subscores": {{}}, "average": 0, "weighted": 0}},
    "attitude": {{"subscores": {{}}, "average": 0, "weighted": 0}},
    "preparation": {{"subscores": {{}}, "average": 0, "weighted": 0}},
    "curriculum":  {{"subscores": {{}}, "average": 0, "weighted": 0}},
    "teaching":    {{"subscores": {{}}, "average": 0, "weighted": 0}},
    "final_weighted_score_percent": 0
  }},
  "summary_overview": {{
    "overall_performance": "Excellent|Good|Needs Improvement",
    "action_plan": ["…", "…", "…"]
  }}
}}
2) After the JSON, output a concise Markdown section that mirrors the JSON in human-readable form and preserves all (HH:MM:SS) timestamps.

Session Recording / Transcript (raw, time-stamped lines):
{transcript[:28000]}
"""

# ---------------------------
# Main
# ---------------------------
def main():
    args = parser.parse_args()

    if not os.path.exists(VIDEO_PATH):
        raise FileNotFoundError(f"Video not found: {VIDEO_PATH}")
    if not USE_OLLAMA:
        raise RuntimeError("USE_OLLAMA is False, but Gemma-only path requires Ollama.")
    if not is_ollama_up():
        print("⚠️ Ollama not running on http://localhost:11434. Start Ollama then try again.")
        return

    tutor_id, group_id, session_date = parse_session_meta(VIDEO_PATH)

    tmp = Path("tmp"); tmp.mkdir(exist_ok=True)
    session_id = str(uuid.uuid4())
    wav_path = tmp / f"{session_id}.wav"

    try:
        print("\n🎬 Extracting audio (16kHz mono)...")
        extract_wav(VIDEO_PATH, str(wav_path))

        print("\n✂️ Slicing into chunks...")
        seg_dir = tmp / f"chunks_{session_id}"
        seg_dir.mkdir(exist_ok=True)
        segments, total_dur = cut_wav_segments(str(wav_path), str(seg_dir), CHUNK_SECONDS)

        if args.chunks is not None:
            original = len(segments)
            segments = segments[:args.chunks]
            print(f"• Limited to first {args.chunks} of {original} chunks")

        print(f"• Total duration ≈ {total_dur/60:.1f} min")
        print(f"• Processing {len(segments)} chunks × {CHUNK_SECONDS}s each")

        # --- Transcription
        transcript_lines = []
        failed_chunks = []
        print("\n🗣️ Transcribing with Gemma (chunk by chunk)...")
        for idx, (seg_path, t0, t1) in enumerate(segments, 1):
            try:
                data_uri = b64_audio(seg_path)
                text = ollama_transcribe_chunk(data_uri, TRANSCRIBE_SYSTEM, TRANSCRIBE_USER)
                t0s, t1s = seconds_to_hhmmss(t0), seconds_to_hhmmss(t1)
                transcript_lines.append(f"[{t0s}–{t1s}] {text}")
                print(f"✓ Chunk {idx}/{len(segments)} completed ({t0s}–{t1s})")
            except Exception as e:
                t0s, t1s = seconds_to_hhmmss(t0), seconds_to_hhmmss(t1)
                transcript_lines.append(f"[Error {t0s}–{t1s}: {e}]")
                failed_chunks.append((idx, t0s, t1s, str(e)))
                print(f"❌ Chunk {idx}/{len(segments)} failed: {e}")

        transcript = "\n".join(transcript_lines)
        Path("transcript_gemma.txt").write_text(transcript, encoding="utf-8")
        print("\n✅ Saved transcript_gemma.txt")

        if failed_chunks:
            print("\n⚠️ Failed chunks summary:")
            for idx, t0s, t1s, error in failed_chunks:
                print(f"  • Chunk {idx}: [{t0s}–{t1s}] - {error}")

        # --- Quality Review
        print("\n🧠 Running iSchool Quality Review (JSON + Markdown)...")
        analysis_prompt = build_analysis_prompt(transcript, DOCS, tutor_id, group_id, session_date)
        analysis_resp = ollama_generate_text(analysis_prompt, system=ANALYSIS_SYSTEM)
        Path("quality_report.md").write_text(analysis_resp, encoding="utf-8")
        print("✅ Saved quality_report.md")

        # Extract fenced JSON: ```json ... ```
        fenced = re.search(r"```json\s+([\s\S]*?)\s```", analysis_resp)
        if fenced:
            try:
                parsed = json.loads(fenced.group(1))
                Path("quality_review.json").write_text(
                    json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                print("✅ Saved quality_review.json")
            except Exception as e:
                print(f"⚠️ JSON parse failed: {e}. Check quality_report.md")
        else:
            print("⚠️ No fenced JSON block found. Check quality_report.md")

        # --- Optional Q&A
        if QUESTION:
            print("\n💬 Running focused Q&A…")
            qa_system = "أنت مساعد يجيب عن أسئلة تحليل جلسة برمجة مع الحفاظ على المرجعية الزمنية."
            docs_txt = "\n\n".join([f"### {d['title']}\n{d['text'][:4000]}" for d in DOCS]) or "[No Docs]"
            qa_prompt = f"""السؤال: {QUESTION}

المعطيات:
- المستندات:
{docs_txt}

- التفريغ (مختصر):
{transcript[:24000]}

التعليمات: قدّم إجابة مُحكمة ومركّزة مع ذكر العلامات الزمنية (HH:MM:SS) حيثما أمكن."""
            qa = ollama_generate_text(qa_prompt, system=qa_system)
            Path("qa.md").write_text(qa, encoding="utf-8")
            print("✅ Saved qa.md")

    except Exception as e:
        print(f"\n❌ Process failed: {e}")
        raise
    finally:
        print("\n🧹 Cleaning up temporary files...")
        try:
            if wav_path.exists():
                wav_path.unlink()
            rmdir_safe(seg_dir)
            print("✅ Cleanup completed")
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")

    print("\n🏁 Done.")

if __name__ == "__main__":
    main()
