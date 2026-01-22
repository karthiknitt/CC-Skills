#!/usr/bin/env python3
"""
Chapter Generator - AI-assisted chapter detection for YouTube videos.
Uses transcript analysis to identify logical chapter breaks.
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Chapter:
    """Represents a video chapter."""
    start_time: float
    title: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "start_time": self.start_time,
            "start_formatted": format_timestamp(self.start_time),
            "title": self.title
        }


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS for YouTube."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def parse_timestamp(ts_str: str) -> float:
    """Parse timestamp string to seconds."""
    parts = ts_str.strip().split(':')
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    elif len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    return float(ts_str)


def generate_chapter_prompt(transcript: Dict[str, Any], target_chapters: int = 7) -> str:
    """
    Generate a prompt for Claude to analyze transcript and suggest chapters.
    
    Args:
        transcript: Transcript dict with segments
        target_chapters: Target number of chapters (5-10 for moderate density)
    
    Returns:
        Prompt string for chapter detection
    """
    duration_str = format_timestamp(transcript.get("duration", 0))
    
    # Build transcript text with timestamps
    transcript_text = []
    for seg in transcript.get("segments", []):
        ts = format_timestamp(seg["start"])
        transcript_text.append(f"[{ts}] {seg['text']}")
    
    prompt = f"""Analyze this video transcript and identify {target_chapters-2} to {target_chapters+2} logical chapter breaks.

VIDEO DURATION: {duration_str}

REQUIREMENTS:
1. First chapter MUST start at 0:00 (this is required for YouTube)
2. Create {target_chapters-2} to {target_chapters+2} chapters total (moderate density)
3. Each chapter should be at least 30 seconds long
4. Chapter titles should be concise (2-4 words)
5. Identify natural topic transitions, not arbitrary time splits

OUTPUT FORMAT (one chapter per line):
timestamp|Chapter Title

Example output:
0:00|Introduction
1:30|Getting Started
3:45|Main Tutorial
6:20|Advanced Tips
9:00|Conclusion

TRANSCRIPT:
{chr(10).join(transcript_text)}

Respond ONLY with the chapter list in the format above, no explanations."""

    return prompt


def parse_chapter_response(response: str) -> List[Chapter]:
    """
    Parse Claude's chapter response into Chapter objects.
    
    Args:
        response: Raw response from Claude with chapters
    
    Returns:
        List of Chapter objects
    """
    chapters = []
    
    for line in response.strip().split('\n'):
        line = line.strip()
        if not line or '|' not in line:
            continue
        
        try:
            timestamp, title = line.split('|', 1)
            seconds = parse_timestamp(timestamp.strip())
            chapters.append(Chapter(
                start_time=seconds,
                title=title.strip()
            ))
        except (ValueError, IndexError):
            continue
    
    # Ensure chapters are sorted and first chapter is at 0:00
    chapters.sort(key=lambda c: c.start_time)
    
    if not chapters or chapters[0].start_time != 0:
        # Add introduction chapter at 0:00 if missing
        chapters.insert(0, Chapter(start_time=0, title="Introduction"))
    
    return chapters


def generate_youtube_description(chapters: List[Chapter]) -> str:
    """Generate YouTube description format chapters."""
    lines = ["CHAPTERS:"]
    for chapter in chapters:
        lines.append(f"{format_timestamp(chapter.start_time)} {chapter.title}")
    return '\n'.join(lines)


def generate_ffmpeg_metadata(chapters: List[Chapter], total_duration: float) -> str:
    """
    Generate FFMETADATA format for embedding chapters in video.
    
    Args:
        chapters: List of chapters
        total_duration: Total video duration in seconds
    
    Returns:
        FFMETADATA format string
    """
    lines = [";FFMETADATA1", ""]
    
    for i, chapter in enumerate(chapters):
        # Calculate end time (start of next chapter or end of video)
        if i + 1 < len(chapters):
            end_time = chapters[i + 1].start_time
        else:
            end_time = total_duration
        
        # Convert to milliseconds for FFMETADATA
        start_ms = int(chapter.start_time * 1000)
        end_ms = int(end_time * 1000)
        
        lines.append("[CHAPTER]")
        lines.append("TIMEBASE=1/1000")
        lines.append(f"START={start_ms}")
        lines.append(f"END={end_ms}")
        lines.append(f"title={chapter.title}")
        lines.append("")
    
    return '\n'.join(lines)


def embed_chapters_in_video(
    input_path: str,
    output_path: str,
    chapters: List[Chapter],
    total_duration: float
) -> None:
    """
    Embed chapter metadata into video file.
    
    Args:
        input_path: Source video path
        output_path: Output video path
        chapters: List of chapters to embed
        total_duration: Total video duration
    """
    import subprocess
    import tempfile
    
    # Create metadata file
    metadata = generate_ffmpeg_metadata(chapters, total_duration)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(metadata)
        metadata_path = f.name
    
    try:
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-i', input_path,
            '-i', metadata_path,
            '-map_metadata', '1',
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to embed chapters: {result.stderr}")
    finally:
        Path(metadata_path).unlink()


def load_transcript(transcript_path: str) -> Dict[str, Any]:
    """Load transcript from JSON file."""
    with open(transcript_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_chapters(chapters: List[Chapter], output_path: str, format: str = "json") -> None:
    """Save chapters to file."""
    if format == "json":
        data = {
            "chapters": [c.to_dict() for c in chapters],
            "youtube_format": generate_youtube_description(chapters)
        }
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    elif format == "txt":
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(generate_youtube_description(chapters))
    
    elif format == "ffmetadata":
        # Need duration for this format - estimate from last chapter + 60s
        duration = chapters[-1].start_time + 60 if chapters else 60
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(generate_ffmpeg_metadata(chapters, duration))


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate video chapters from transcript")
    parser.add_argument("transcript", help="Transcript JSON file (from transcribe_whisper.py)")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("-f", "--format", default="json",
                        choices=["json", "txt", "ffmetadata"],
                        help="Output format (default: json)")
    parser.add_argument("-n", "--num-chapters", type=int, default=7,
                        help="Target number of chapters (default: 7)")
    parser.add_argument("--prompt-only", action="store_true",
                        help="Only output the prompt for Claude (don't generate chapters)")
    
    args = parser.parse_args()
    
    try:
        # Load transcript
        transcript = load_transcript(args.transcript)
        
        if args.prompt_only:
            # Output prompt for manual use with Claude
            prompt = generate_chapter_prompt(transcript, args.num_chapters)
            print(prompt)
            return
        
        # Generate prompt and instructions
        prompt = generate_chapter_prompt(transcript, args.num_chapters)
        
        print("=" * 60)
        print("CHAPTER GENERATION")
        print("=" * 60)
        print("\nTo generate chapters, send the following prompt to Claude")
        print("and paste the response when prompted:\n")
        print("-" * 60)
        print(prompt)
        print("-" * 60)
        print("\nPaste Claude's response (chapters in timestamp|title format):")
        print("(End input with an empty line)")
        
        # Read response
        response_lines = []
        while True:
            try:
                line = input()
                if not line:
                    break
                response_lines.append(line)
            except EOFError:
                break
        
        response = '\n'.join(response_lines)
        
        if not response.strip():
            print("No response provided. Exiting.")
            sys.exit(1)
        
        # Parse chapters
        chapters = parse_chapter_response(response)
        
        if not chapters:
            print("Could not parse any chapters from response.")
            sys.exit(1)
        
        # Determine output path
        if args.output:
            output_path = args.output
        else:
            input_p = Path(args.transcript)
            ext = {"json": ".json", "txt": ".txt", "ffmetadata": ".txt"}[args.format]
            output_path = str(input_p.parent / f"{input_p.stem.replace('_transcript', '')}_chapters{ext}")
        
        # Save chapters
        save_chapters(chapters, output_path, args.format)
        
        # Print summary
        print("\n" + "=" * 60)
        print("CHAPTERS GENERATED")
        print("=" * 60)
        print(f"\nFound {len(chapters)} chapters:")
        for chapter in chapters:
            print(f"  {format_timestamp(chapter.start_time):>8} - {chapter.title}")
        
        print(f"\nSaved to: {output_path}")
        print("\nYouTube Description Format:")
        print(generate_youtube_description(chapters))
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
