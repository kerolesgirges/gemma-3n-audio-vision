import os
import whisper
from whisper.utils import get_writer

video_path = "T-5029.mp4"
output_dir = "whisper_outputs"
os.makedirs(output_dir, exist_ok=True)

# 1) Use a multilingual model (best for Arabic+English)
# model = whisper.load_model("large-v3")   # highest accuracy if you can afford it
model = whisper.load_model("medium")       # good compromise on CPU

# 2) An initial prompt that includes Arabic & English to bias tokenization
initial_prompt = (
    "سجل النقاط الرئيسية بدون ترجمة. "
    "اكتب نفس اللغة اللي بيتكلم بيها المتحدث سواء عربي أو إنجليزي. "
    "Examples: ECG, echo, appointment, follow-up, data center, server. "
    "أمثلة عربية: ميعاد، تحويل، مريض، جرعة، ضغط، سكر، دكاترة، مراجعة."
)

# 3) Transcribe with settings that reduce English-only drift
result = model.transcribe(
    video_path,
    task="transcribe",                 # keep original languages
    language=None,                     # let it detect per segment
    initial_prompt=initial_prompt,     # strong hint for Arabic+English mix
    condition_on_previous_text=False,  # avoid sticking to one language
    temperature=[0.0, 0.2, 0.4, 0.6],  # fallback for hard segments
    beam_size=5,
    best_of=5,
    fp16=False                         # you're on CPU
)

# Save TXT
txt_path = os.path.join(output_dir, "T-5029_transcription.txt")
with open(txt_path, "w", encoding="utf-8") as f:
    f.write(result.get("text", "").strip())
print(f"TXT saved -> {txt_path}")

# Save SRT + VTT
for fmt in ("srt", "vtt"):
    writer = get_writer(fmt, output_dir)
    writer(result, video_path)
print(f"SRT/VTT saved -> {output_dir}")
