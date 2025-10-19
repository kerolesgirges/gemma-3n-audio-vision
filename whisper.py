import base64, requests, json, os, subprocess
from pathlib import Path

# ---- CONFIG ----
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma3n:e2b"  # Using Gemma model which we know works with audio
AUDIO_PATH = r"D:\quality automation\T-5029audio.m4a"
TIMEOUT_SEC = 300    # 5 minutes timeout per chunk
CHUNK_DURATION = 30  # 30 seconds per chunk

def convert_to_wav(input_path, output_path):
    """Convert audio to WAV format using ffmpeg."""
    try:
        # First convert to a format that's more compatible
        print("📼 Converting audio format...")
        subprocess.run([
            "ffmpeg", "-y", 
            "-i", input_path,
            "-acodec", "pcm_s16le",
            "-ac", "1",         # mono
            "-ar", "16000",     # 16kHz sampling
            "-af", "volume=1.5,loudnorm",  # normalize and boost audio
            output_path
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Verify the output file exists and has content
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"✅ Audio converted successfully: {os.path.getsize(output_path) / 1024 / 1024:.1f}MB")
            return True
        else:
            print("❌ Output file is empty or not created")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg error: {e.stderr.decode()}")
        return False
    except Exception as e:
        print(f"❌ Conversion error: {str(e)}")
        return False

def b64_audio(path):
    """Convert audio file to base64 data URI."""
    # Convert to WAV first for better compatibility
    path = Path(path)
    wav_path = path.parent / f"temp_{path.stem}.wav"
    
    try:
        if not convert_to_wav(str(path), str(wav_path)):
            raise RuntimeError("Failed to convert audio to WAV format")
        
        print("📦 Preparing audio data...")
        if not wav_path.exists():
            raise RuntimeError("WAV file not created")
            
        with open(wav_path, "rb") as f:
            data = f.read()
            
        if not data:
            raise RuntimeError("WAV file is empty")
            
        return "data:audio/wav;base64," + base64.b64encode(data).decode("utf-8")
        
    except Exception as e:
        print(f"❌ Audio processing error: {str(e)}")
        raise
        
    finally:
        # Cleanup temporary WAV file
        try:
            if wav_path.exists():
                wav_path.unlink()
        except Exception as e:
            print(f"⚠️ Warning: Could not delete temporary file {wav_path}: {str(e)}")

def is_ollama_up():
    """Check if Ollama service is running."""
    try:
        resp = requests.get("http://localhost:11434/api/tags", timeout=5)
        return resp.ok
    except:
        return False

def check_model_available():
    """Check if the required model is available in Ollama."""
    try:
        resp = requests.get("http://localhost:11434/api/tags", timeout=5)
        if resp.ok:
            models = resp.json().get("models", [])
            return any(MODEL in model.get("name", "") for model in models)
        return False
    except:
        return False

def split_audio(input_path, chunk_duration=30):
    """Split audio into chunks."""
    chunks_dir = Path("tmp_chunks")
    chunks_dir.mkdir(exist_ok=True)
    chunks = []
    
    try:
        # Get duration using ffprobe
        probe_cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", input_path
        ]
        duration = float(subprocess.check_output(probe_cmd).decode().strip())
        num_chunks = int(duration / chunk_duration) + 1
        
        print(f"📊 Audio duration: {duration:.1f}s ({num_chunks} chunks)")
        
        # Split into chunks
        for i in range(num_chunks):
            start = i * chunk_duration
            chunk_path = chunks_dir / f"chunk_{i:03d}.wav"
            
            cmd = [
                "ffmpeg", "-y",
                "-i", input_path,
                "-ss", str(start),
                "-t", str(chunk_duration),
                "-acodec", "pcm_s16le",
                "-ac", "1",
                "-ar", "16000",
                "-af", "volume=1.5,loudnorm",
                str(chunk_path)
            ]
            
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            chunks.append(chunk_path)
            print(f"✂️ Created chunk {i+1}/{num_chunks}")
            
        return chunks
        
    except Exception as e:
        print(f"❌ Error splitting audio: {str(e)}")
        raise

def transcribe(audio_path):
    """Transcribe audio using Ollama Whisper."""
    # Check Ollama service
    if not is_ollama_up():
        raise RuntimeError("❌ Ollama service is not running. Please start Ollama first.")
    
    # Verify model availability
    if not check_model_available():
        print(f"⚠️ Model '{MODEL}' not found. Attempting to pull...")
        subprocess.run(["ollama", "pull", MODEL], check=True)
    
    try:
        print("\n🔄 Splitting audio into chunks...")
        chunks = split_audio(audio_path, CHUNK_DURATION)
        
        print("\n🎧 Transcribing chunks...")
        transcript_parts = []
        
        for i, chunk_path in enumerate(chunks, 1):
            try:
                print(f"\n📝 Processing chunk {i}/{len(chunks)}...")
                audio_data = b64_audio(str(chunk_path))
                
                payload = {
                    "model": MODEL,
                    "prompt": (
                        "Transcribe this audio segment (30 seconds) to Arabic text exactly as heard. "
                        "Keep English technical terms unchanged. Mark any code with 'CODE:' prefix."
                    ),
                    "audio": [audio_data],
                    "stream": False,
                    "options": {
                        "temperature": 0.1
                    }
                }
                
                print("🎧 Sending chunk to Ollama...")
                resp = requests.post(OLLAMA_URL, json=payload, timeout=TIMEOUT_SEC)
                
                if not resp.ok:
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
                    
                text = resp.json().get("response", "").strip()
                if text:
                    time_marker = f"[{i*CHUNK_DURATION//60:02d}:{(i*CHUNK_DURATION)%60:02d}] "
                    transcript_parts.append(time_marker + text)
                    print("✅ Chunk processed successfully")
                else:
                    print("⚠️ Warning: Empty response for this chunk")
                    
            except Exception as e:
                print(f"⚠️ Error processing chunk {i}: {str(e)}")
                transcript_parts.append(f"[ERROR in chunk {i}]")

        # Combine all chunks
        print("\n🔄 Combining transcript chunks...")
        full_transcript = "\n\n".join(part for part in transcript_parts if part)
        
        if not full_transcript.strip():
            raise RuntimeError("No valid transcription was generated")

        # Save transcript to file
        output_file = Path("transcript.txt")
        output_file.write_text(full_transcript, encoding="utf-8")
        
        print("\n✅ TRANSCRIPTION RESULT:\n")
        print(full_transcript)
        print(f"\n✅ Transcript saved to {output_file}")
        print("\n--- End of transcript ---")
        
        return full_transcript

    except Exception as e:
        print(f"\n❌ Transcription failed: {str(e)}")
        raise

if __name__ == "__main__":
    try:
        if not os.path.exists(AUDIO_PATH):
            raise FileNotFoundError(f"Audio file not found: {AUDIO_PATH}")
        
        print(f"\n🎬 Processing audio file: {AUDIO_PATH}")
        print(f"📝 Using Whisper model: {MODEL}")
        
        transcribe(AUDIO_PATH)
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        exit(1)
