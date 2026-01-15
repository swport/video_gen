#!/usr/bin/env python3
"""
generate_all_voices.py

Generate audio for all voices listed in file.json using sample.txt.
Outputs are saved to all_model_audio_files/
"""

import json
import sys
from pathlib import Path

import soundfile as sf
import io

# Make stdout/stderr UTF-8 so printing unicode like 'ə' doesn't raise on Windows consoles.
try:
    # Python 3.7+: reconfigure if available
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    else:
        # Fallback: wrap the buffer with a UTF-8 text wrapper
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    # If even this fails, continue — prints may still error but script can proceed.
    print("Failed: Make stdout/stderr UTF-8")
    pass

try:
    from kokoro import KPipeline
except Exception as e:
    print("Could not import 'kokoro'. Make sure it's installed and on PYTHONPATH.")
    print("Import error:", e)
    sys.exit(1)


def main():
    # Load voices list
    voices_file = Path("file.json")
    if not voices_file.exists():
        print(f"Error: {voices_file} not found")
        sys.exit(1)
    
    with open(voices_file, "r", encoding="utf-8") as f:
        voices = json.load(f)
    
    print(f"Loaded {len(voices)} voices from {voices_file}")
    
    # Load text
    text_file = Path("sample.txt")
    if not text_file.exists():
        print(f"Error: {text_file} not found")
        sys.exit(1)
    
    text = text_file.read_text(encoding="utf-8").strip()
    print(f"Text length: {len(text)} chars\n")
    
    # Create output directory
    outdir = Path("all_model_audio_files")
    outdir.mkdir(parents=True, exist_ok=True)
    
    # Initialize pipeline
    print("Initializing KPipeline...")
    pipeline = KPipeline(lang_code="a")
    
    # Generate for each voice
    sample_rate = 24000
    failed = []
    
    for i, voice in enumerate(voices, 1):
        print(f"[{i}/{len(voices)}] Generating: {voice}...", end=" ", flush=True)
        
        try:
            generator = pipeline(text, voice=voice)
            
            # Get first audio chunk
            audio = None
            for _, _, audio_chunk in generator:
                audio = audio_chunk
                break  # Only take first output
            
            if audio is not None:
                out_path = outdir / f"{voice}.wav"
                sf.write(str(out_path), audio, sample_rate)
                print(f"✓ Saved to {out_path}")
            else:
                print("✗ No audio generated")
                failed.append(voice)
                
        except Exception as e:
            print(f"✗ Error: {e}")
            failed.append(voice)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"Completed: {len(voices) - len(failed)}/{len(voices)} voices")
    if failed:
        print(f"Failed voices: {', '.join(failed)}")
    print(f"Output directory: {outdir.resolve()}")


if __name__ == "__main__":
    main()
