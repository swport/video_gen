#!/usr/bin/env python3
"""
dialogue_tts.py

Generate dialogue-based audio with two alternating voices.

Input format (text file or string):
  Each line represents one speaker's turn. Lines alternate between Speaker 1 and Speaker 2.
  
Usage examples:
  python dialogue_tts.py --text-file dialogue.txt --voice1 af_bella --voice2 am_adam --name1 Alice --name2 Bob
  python dialogue_tts.py --text-file dialogue.txt --voice1 voices/mixed_hindi_female.pt --voice2 voices/mixed_hindi_male.pt
  python dialogue_tts.py --text "Hello there!
How are you?
I'm doing great!" --voice1 af_sarah --voice2 am_michael --name1 Sarah --name2 Michael
"""

import argparse
import sys
from pathlib import Path

import soundfile as sf
import numpy as np
import torch
import re

import sys
import io

try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    else:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    print("Failed: Make stdout/stderr UTF-8")
    pass

try:
    from kokoro import KPipeline
except Exception as e:
    print("Could not import 'kokoro'. Make sure it's installed and on PYTHONPATH.")
    print("Import error:", e)
    sys.exit(1)


def load_voice(voice_arg: str):
    """Load voice from path or return voice name string."""
    if voice_arg.endswith('.pt') or '/' in voice_arg or '\\' in voice_arg:
        voice_path = Path(voice_arg)
        if not voice_path.exists():
            print(f"Error: Voice file not found: {voice_path}")
            sys.exit(1)
        print(f"Loading voice embedding from: {voice_path}")
        return torch.load(voice_path, weights_only=True)
    else:
        print(f"Using voice name: {voice_arg}")
        return voice_arg


def chunk_text_words(text: str, max_words: int = 4):
    """Split text into chunks of up to max_words."""
    words = [w for w in text.split() if w]
    chunks = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i+max_words])
        if chunk:
            chunks.append(chunk)
    return chunks if chunks else [text]


def fmt_time(t: float) -> str:
    """Format time in SRT format (HH:MM:SS,mmm)."""
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int((t - int(t)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    parser = argparse.ArgumentParser(
        description="Generate dialogue audio with two alternating voices.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", type=str, help="Dialogue text (each line = one speaker turn, alternating).")
    group.add_argument("--text-file", type=Path, help="Path to dialogue text file (each line = one speaker turn).")
    
    parser.add_argument("--voice1", type=str, required=True, help="Voice for Speaker 1 (name or .pt path).")
    parser.add_argument("--voice2", type=str, required=True, help="Voice for Speaker 2 (name or .pt path).")
    parser.add_argument("--name1", type=str, default="Speaker 1", help="Name for Speaker 1 (default: Speaker 1).")
    parser.add_argument("--name2", type=str, default="Speaker 2", help="Name for Speaker 2 (default: Speaker 2).")
    parser.add_argument("--lang-code", type=str, default="a", help="Language code for the pipeline (default: 'a').")
    parser.add_argument("--outdir", type=Path, default=Path("outputs"), help="Output directory (default: outputs).")
    parser.add_argument("--sample-rate", type=int, default=24000, help="Sample rate (default: 24000).")
    parser.add_argument("--pause", type=float, default=0.3, help="Pause duration between turns in seconds (default: 0.3).")
    
    args = parser.parse_args()

    if args.text_file:
        if not args.text_file.exists():
            print(f"Text file not found: {args.text_file}")
            sys.exit(1)
        text = args.text_file.read_text(encoding="utf-8")
    else:
        text = args.text

    print("Torch version:", torch.__version__)
    
    args.outdir.mkdir(parents=True, exist_ok=True)
    print(f"Outputs will be written to: {args.outdir.resolve()}")

    # Load both voices
    print("\n--- Loading Voices ---")
    voice1 = load_voice(args.voice1)
    voice2 = load_voice(args.voice2)

    # Parse dialogue into lines (each line is one speaker's turn)
    lines = [line.strip() for line in text.strip().split('\n') if line.strip()]
    if not lines:
        print("Error: No dialogue lines found in input.")
        sys.exit(1)

    print(f"\n--- Processing {len(lines)} dialogue turns ---")

    # Initialize pipeline
    print(f"Initializing KPipeline(lang_code={args.lang_code!r}) ...")
    pipeline = KPipeline(lang_code=args.lang_code)

    # Generate audio for each line with appropriate voice
    all_audio_segments = []
    dialogue_metadata = []  # (speaker_name, text, start_time, end_time, word_chunks)
    
    pause_samples = int(args.pause * args.sample_rate)
    pause_audio = np.zeros((pause_samples,), dtype=np.float32)
    
    current_time = 0.0
    
    for idx, line in enumerate(lines):
        speaker_num = (idx % 2) + 1
        voice = voice1 if speaker_num == 1 else voice2
        speaker_name = args.name1 if speaker_num == 1 else args.name2
        
        print(f"\n[Turn {idx+1}] {speaker_name}: {line[:60]}{'...' if len(line) > 60 else ''}")
        
        # Generate audio for this line
        generator = pipeline(line, voice=voice)
        chunks = []
        for i, (gs, ps, audio) in enumerate(generator):
            if audio is not None:
                chunks.append(np.asarray(audio, dtype=np.float32))
        
        if not chunks:
            print(f"  Warning: No audio generated for turn {idx+1}")
            continue
        
        line_audio = np.concatenate(chunks, axis=0)
        line_duration = line_audio.shape[0] / float(args.sample_rate)
        
        # Split line into word chunks for subtitles
        word_chunks = chunk_text_words(line, max_words=4)
        
        dialogue_metadata.append({
            'speaker': speaker_name,
            'text': line,
            'start': current_time,
            'end': current_time + line_duration,
            'chunks': word_chunks
        })
        
        all_audio_segments.append(line_audio)
        current_time += line_duration
        
        # Add pause between turns (except after last line)
        if idx < len(lines) - 1:
            all_audio_segments.append(pause_audio)
            current_time += args.pause
        
        print(f"  Generated {line_duration:.2f}s of audio")

    if not all_audio_segments:
        print("\nError: No audio was generated.")
        sys.exit(1)

    # Concatenate all audio
    print("\n--- Combining audio segments ---")
    final_audio = np.concatenate(all_audio_segments, axis=0)
    total_seconds = final_audio.shape[0] / float(args.sample_rate)
    
    # Save audio
    out_path = args.outdir / "dialogue_output.wav"
    sf.write(str(out_path), final_audio, args.sample_rate)
    print(f"Saved audio: {out_path} ({total_seconds:.2f}s)")

    # Generate SRT with speaker labels and word chunks
    print("\n--- Generating subtitles ---")
    srt_path = args.outdir / "dialogue_output.srt"
    srt_lines = []
    subtitle_index = 1

    for turn in dialogue_metadata:
        speaker = turn['speaker']
        chunks = turn['chunks']
        turn_start = turn['start']
        turn_duration = turn['end'] - turn['start']
        
        # Distribute time proportionally to word count in each chunk
        total_words = sum(len(c.split()) for c in chunks) or 1
        
        cursor = turn_start
        for chunk in chunks:
            words_in_chunk = max(1, len(chunk.split()))
            chunk_duration = turn_duration * (words_in_chunk / total_words)
            chunk_end = cursor + chunk_duration
            
            srt_lines.append(f"{subtitle_index}")
            srt_lines.append(f"{fmt_time(cursor)} --> {fmt_time(chunk_end)}")
            srt_lines.append(f"{speaker}: {chunk}")
            srt_lines.append("")
            
            cursor = chunk_end
            subtitle_index += 1

    # Adjust last subtitle to end exactly at total duration
    if srt_lines:
        for i in range(len(srt_lines) - 3, -1, -1):
            if "-->" in srt_lines[i]:
                start_str = srt_lines[i].split(" --> ")[0]
                srt_lines[i] = f"{start_str} --> {fmt_time(total_seconds)}"
                break

    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Saved subtitles: {srt_path}")
    
    print(f"\n✓ Done — dialogue audio + subtitles saved to {args.outdir.resolve()}")
    print(f"  Total duration: {total_seconds:.2f}s")
    print(f"  Turns: {len(lines)}")
    print(f"  Subtitle entries: {subtitle_index - 1}")


if __name__ == "__main__":
    main()
