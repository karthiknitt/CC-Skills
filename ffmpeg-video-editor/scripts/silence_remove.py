#!/usr/bin/env python3
"""
Silence Remover - Remove or shorten silence segments from video/audio.
Supports complete removal (jump cuts) or shortening for natural pacing.
"""

import subprocess
import sys
import os
import tempfile
from pathlib import Path
from typing import List, Tuple, Optional
from dataclasses import dataclass

from silence_detect import detect_silences, SilenceSegment, get_video_duration


@dataclass
class ContentSegment:
    """Represents a content (non-silence) segment to keep."""
    start: float
    end: float
    
    @property
    def duration(self) -> float:
        return self.end - self.start


def calculate_content_segments(
    total_duration: float,
    silences: List[SilenceSegment],
    keep_silence: float = 0.0
) -> List[ContentSegment]:
    """
    Calculate content segments to keep based on detected silences.
    
    Args:
        total_duration: Total video duration
        silences: List of detected silence segments
        keep_silence: How much of each silence to keep (0 = complete removal)
    
    Returns:
        List of ContentSegment objects representing parts to keep
    """
    if not silences:
        return [ContentSegment(start=0, end=total_duration)]
    
    segments = []
    current_pos = 0
    
    for silence in silences:
        # Add content before this silence
        if silence.start > current_pos:
            segments.append(ContentSegment(start=current_pos, end=silence.start))
        
        # If keeping partial silence, add a portion
        if keep_silence > 0 and silence.duration > keep_silence:
            # Keep half at end of previous content, half at start of next
            half_keep = keep_silence / 2
            if segments:
                # Extend previous segment slightly into silence
                segments[-1] = ContentSegment(
                    start=segments[-1].start,
                    end=min(silence.start + half_keep, silence.end)
                )
            current_pos = max(silence.end - half_keep, silence.start)
        else:
            current_pos = silence.end
    
    # Add final segment after last silence
    if current_pos < total_duration:
        segments.append(ContentSegment(start=current_pos, end=total_duration))
    
    return segments


def remove_silences(
    input_path: str,
    output_path: str,
    silences: List[SilenceSegment],
    mode: str = "complete",
    keep_duration: float = 0.3,
    show_progress: bool = True
) -> dict:
    """
    Remove or shorten silences from video.
    
    Args:
        input_path: Input video path
        output_path: Output video path
        silences: List of detected silences
        mode: "complete" for jump cuts, "shortened" to keep partial silence
        keep_duration: Duration to keep for "shortened" mode (default 0.3s)
        show_progress: Show progress during processing
    
    Returns:
        Dict with processing summary
    """
    total_duration = get_video_duration(input_path)
    
    # Calculate what to keep
    keep_silence = keep_duration if mode == "shortened" else 0.0
    segments = calculate_content_segments(total_duration, silences, keep_silence)
    
    if not segments:
        raise ValueError("No content segments to keep - entire file is silent")
    
    # Create temporary directory for segment files
    with tempfile.TemporaryDirectory() as temp_dir:
        segment_files = []
        
        # Extract each segment
        for i, seg in enumerate(segments):
            if show_progress:
                print(f"Processing segment {i+1}/{len(segments)} "
                      f"({seg.start:.2f}s - {seg.end:.2f}s)")
            
            segment_file = os.path.join(temp_dir, f"segment_{i:04d}.mp4")
            segment_files.append(segment_file)
            
            cmd = [
                'ffmpeg', '-v', 'warning', '-y',
                '-ss', str(seg.start),
                '-i', input_path,
                '-t', str(seg.duration),
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
                '-c:a', 'aac', '-b:a', '192k',
                '-avoid_negative_ts', 'make_zero',
                segment_file
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"Failed to extract segment {i}: {result.stderr}")
        
        # Create concat file list
        concat_file = os.path.join(temp_dir, "concat_list.txt")
        with open(concat_file, 'w') as f:
            for seg_file in segment_files:
                # Escape path for FFmpeg
                escaped_path = seg_file.replace("'", "'\\''")
                f.write(f"file '{escaped_path}'\n")
        
        # Concatenate all segments
        if show_progress:
            print(f"Concatenating {len(segments)} segments...")
        
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to concatenate: {result.stderr}")
    
    # Calculate summary
    new_duration = get_video_duration(output_path)
    total_silence = sum(s.duration for s in silences)
    
    return {
        "input_file": input_path,
        "output_file": output_path,
        "mode": mode,
        "original_duration": total_duration,
        "new_duration": new_duration,
        "silences_removed": len(silences),
        "time_removed": total_duration - new_duration,
        "segments_created": len(segments)
    }


def remove_silences_filter(
    input_path: str,
    output_path: str,
    threshold_db: float = -30,
    min_duration: float = 0.5,
    show_progress: bool = True
) -> dict:
    """
    Alternative method using FFmpeg's silenceremove filter.
    Faster but less control over results.
    """
    original_duration = get_video_duration(input_path)
    
    if show_progress:
        print("Removing silences with filter method...")
    
    # Build filter for silence removal
    # start_periods=1 removes silence from start
    # stop_periods=-1 removes all silence throughout
    af_filter = (
        f"silenceremove="
        f"start_periods=1:start_duration=0:start_threshold={threshold_db}dB:"
        f"stop_periods=-1:stop_duration={min_duration}:stop_threshold={threshold_db}dB"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-af', af_filter,
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to remove silences: {result.stderr}")
    
    new_duration = get_video_duration(output_path)
    
    return {
        "input_file": input_path,
        "output_file": output_path,
        "mode": "filter",
        "original_duration": original_duration,
        "new_duration": new_duration,
        "time_removed": original_duration - new_duration
    }


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Remove silences from video/audio")
    parser.add_argument("input", help="Input video/audio file")
    parser.add_argument("-o", "--output", help="Output file (default: input_trimmed.mp4)")
    parser.add_argument("-m", "--mode", choices=["complete", "shortened", "filter"],
                        default="complete",
                        help="Removal mode: complete (jump cuts), shortened (keep 0.3s), "
                             "filter (fast FFmpeg filter)")
    parser.add_argument("-k", "--keep", type=float, default=0.3,
                        help="Silence duration to keep in 'shortened' mode (default: 0.3)")
    parser.add_argument("-t", "--threshold", type=float, default=-30,
                        help="Silence threshold in dB (default: -30)")
    parser.add_argument("-d", "--duration", type=float, default=0.5,
                        help="Minimum silence duration in seconds (default: 0.5)")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    # Generate output path if not specified
    if args.output:
        output_path = args.output
    else:
        input_p = Path(args.input)
        output_path = str(input_p.parent / f"{input_p.stem}_trimmed{input_p.suffix}")
    
    try:
        if args.mode == "filter":
            # Use fast filter method
            result = remove_silences_filter(
                args.input,
                output_path,
                threshold_db=args.threshold,
                min_duration=args.duration,
                show_progress=not args.quiet
            )
        else:
            # Use segment-based method for more control
            if not args.quiet:
                print("Detecting silences...")
            
            silences = detect_silences(args.input, args.threshold, args.duration)
            
            if not silences:
                print("No silences detected - copying file as-is")
                subprocess.run(['ffmpeg', '-v', 'warning', '-y', '-i', args.input,
                               '-c', 'copy', output_path])
                return
            
            if not args.quiet:
                print(f"Found {len(silences)} silence segments")
            
            result = remove_silences(
                args.input,
                output_path,
                silences,
                mode=args.mode,
                keep_duration=args.keep,
                show_progress=not args.quiet
            )
        
        # Print summary
        print("\n" + "=" * 50)
        print("SILENCE REMOVAL COMPLETE")
        print("=" * 50)
        print(f"Output: {result['output_file']}")
        print(f"Original: {result['original_duration']:.2f}s")
        print(f"New: {result['new_duration']:.2f}s")
        print(f"Removed: {result['time_removed']:.2f}s "
              f"({(result['time_removed']/result['original_duration'])*100:.1f}%)")
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
