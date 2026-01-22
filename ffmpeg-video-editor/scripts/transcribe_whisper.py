#!/usr/bin/env python3
"""
Whisper Transcription - Local speech-to-text using OpenAI Whisper.
Generates transcripts for AI-assisted chapter detection.
"""

import subprocess
import sys
import json
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False


@dataclass
class TranscriptSegment:
    """A segment of transcribed text with timing."""
    start: float
    end: float
    text: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text
        }


def check_whisper_installed() -> bool:
    """Check if Whisper is available."""
    return WHISPER_AVAILABLE


def install_whisper():
    """Provide installation instructions."""
    print("Whisper is not installed. Install with:")
    print("  pip install openai-whisper")
    print("\nFor GPU acceleration (recommended):")
    print("  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
    print("  pip install openai-whisper")


def extract_audio(input_path: str, output_path: str) -> None:
    """Extract audio from video for transcription."""
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vn',
        '-acodec', 'pcm_s16le',
        '-ar', '16000',
        '-ac', '1',
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to extract audio: {result.stderr}")


def transcribe_audio(
    input_path: str,
    model_size: str = "small",
    language: Optional[str] = None,
    show_progress: bool = True
) -> Dict[str, Any]:
    """
    Transcribe audio/video using Whisper.
    
    Args:
        input_path: Path to audio or video file
        model_size: Whisper model size (tiny, base, small, medium, large)
        language: Language code (e.g., 'en') or None for auto-detect
        show_progress: Show progress during transcription
    
    Returns:
        Dict with transcript text and segments
    """
    if not WHISPER_AVAILABLE:
        install_whisper()
        sys.exit(1)
    
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    # Load model
    if show_progress:
        print(f"Loading Whisper model: {model_size}")
    
    model = whisper.load_model(model_size)
    
    # Check if we need to extract audio from video
    video_extensions = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv'}
    audio_path = str(input_path)
    temp_audio = None
    
    if input_path.suffix.lower() in video_extensions:
        if show_progress:
            print("Extracting audio from video...")
        
        temp_audio = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        temp_audio.close()
        extract_audio(str(input_path), temp_audio.name)
        audio_path = temp_audio.name
    
    try:
        # Transcribe
        if show_progress:
            print("Transcribing audio...")
        
        options = {"verbose": show_progress}
        if language:
            options["language"] = language
        
        result = model.transcribe(audio_path, **options)
        
        # Parse results
        segments = []
        for seg in result.get("segments", []):
            segments.append(TranscriptSegment(
                start=seg["start"],
                end=seg["end"],
                text=seg["text"].strip()
            ))
        
        transcript = {
            "text": result["text"],
            "language": result.get("language", "unknown"),
            "segments": [s.to_dict() for s in segments],
            "duration": segments[-1].end if segments else 0
        }
        
        return transcript
        
    finally:
        # Cleanup temp file
        if temp_audio:
            try:
                Path(temp_audio.name).unlink()
            except:
                pass


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def export_srt(transcript: Dict[str, Any], output_path: str) -> None:
    """Export transcript as SRT subtitle file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, seg in enumerate(transcript["segments"], 1):
            start = format_srt_time(seg["start"])
            end = format_srt_time(seg["end"])
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{seg['text']}\n\n")


def format_srt_time(seconds: float) -> str:
    """Format seconds as SRT timestamp (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def export_txt(transcript: Dict[str, Any], output_path: str, include_timestamps: bool = True) -> None:
    """Export transcript as plain text."""
    with open(output_path, 'w', encoding='utf-8') as f:
        if include_timestamps:
            for seg in transcript["segments"]:
                ts = format_timestamp(seg["start"])
                f.write(f"[{ts}] {seg['text']}\n")
        else:
            f.write(transcript["text"])


def prepare_for_chapter_detection(transcript: Dict[str, Any]) -> str:
    """
    Prepare transcript for AI-assisted chapter detection.
    Returns formatted text suitable for sending to Claude.
    """
    lines = []
    lines.append("TRANSCRIPT FOR CHAPTER DETECTION")
    lines.append(f"Duration: {format_timestamp(transcript['duration'])}")
    lines.append(f"Language: {transcript['language']}")
    lines.append("-" * 50)
    lines.append("")
    
    for seg in transcript["segments"]:
        ts = format_timestamp(seg["start"])
        lines.append(f"[{ts}] {seg['text']}")
    
    return "\n".join(lines)


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Transcribe video/audio with Whisper")
    parser.add_argument("input", help="Input video/audio file")
    parser.add_argument("-m", "--model", default="small",
                        choices=["tiny", "base", "small", "medium", "large"],
                        help="Whisper model size (default: small)")
    parser.add_argument("-l", "--language", help="Language code (auto-detect if not specified)")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("-f", "--format", default="json",
                        choices=["json", "srt", "txt"],
                        help="Output format (default: json)")
    parser.add_argument("--no-timestamps", action="store_true",
                        help="Exclude timestamps from txt output")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    if not WHISPER_AVAILABLE:
        install_whisper()
        sys.exit(1)
    
    try:
        transcript = transcribe_audio(
            args.input,
            model_size=args.model,
            language=args.language,
            show_progress=not args.quiet
        )
        
        # Determine output path
        if args.output:
            output_path = args.output
        else:
            input_p = Path(args.input)
            ext = {"json": ".json", "srt": ".srt", "txt": ".txt"}[args.format]
            output_path = str(input_p.parent / f"{input_p.stem}_transcript{ext}")
        
        # Export in requested format
        if args.format == "json":
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(transcript, f, indent=2, ensure_ascii=False)
        elif args.format == "srt":
            export_srt(transcript, output_path)
        elif args.format == "txt":
            export_txt(transcript, output_path, include_timestamps=not args.no_timestamps)
        
        if not args.quiet:
            print(f"\nTranscription complete!")
            print(f"Output: {output_path}")
            print(f"Duration: {format_timestamp(transcript['duration'])}")
            print(f"Language: {transcript['language']}")
            print(f"Segments: {len(transcript['segments'])}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
