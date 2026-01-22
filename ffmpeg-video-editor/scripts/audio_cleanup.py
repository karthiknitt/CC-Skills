#!/usr/bin/env python3
"""
Audio Cleanup - Remove common screen recording audio issues.
Handles mouse clicks, keyboard noise, and audio normalization.
"""

import subprocess
import sys
from pathlib import Path
from typing import Optional, List
import json


def get_audio_info(input_path: str) -> dict:
    """Get audio stream information."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_streams', '-select_streams', 'a', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    return streams[0] if streams else {}


def remove_mouse_clicks(
    input_path: str,
    output_path: str,
    show_progress: bool = True
) -> str:
    """
    Remove mouse click sounds from audio.
    Uses high-pass filter to remove low-frequency clicks and
    dynamic normalization to reduce sudden spikes.
    
    Args:
        input_path: Source video/audio path
        output_path: Output path
        show_progress: Show progress
    
    Returns:
        Output path
    """
    # Filter chain:
    # 1. High-pass to remove very low frequency rumble/clicks
    # 2. Low-pass to focus on voice range
    # 3. Dynamic normalization to smooth out click spikes
    af_filter = (
        "highpass=f=80,"
        "lowpass=f=8000,"
        "dynaudnorm=f=150:g=15"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-af', af_filter,
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    if show_progress:
        print("Removing mouse click sounds...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to remove clicks: {result.stderr}")
    
    return output_path


def reduce_keyboard_noise(
    input_path: str,
    output_path: str,
    noise_floor: int = -25,
    show_progress: bool = True
) -> str:
    """
    Reduce keyboard typing noise using FFT-based noise reduction.
    
    Args:
        input_path: Source video/audio path
        output_path: Output path
        noise_floor: Noise floor in dB (default -25)
        show_progress: Show progress
    
    Returns:
        Output path
    """
    # FFT denoise filter - effective for repetitive mechanical sounds
    af_filter = f"afftdn=nf={noise_floor}:nt=w:om=o"
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-af', af_filter,
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    if show_progress:
        print("Reducing keyboard noise...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to reduce noise: {result.stderr}")
    
    return output_path


def normalize_audio(
    input_path: str,
    output_path: str,
    target_loudness: float = -14,
    true_peak: float = -1.5,
    show_progress: bool = True
) -> str:
    """
    Normalize audio to YouTube-recommended loudness levels.
    
    Args:
        input_path: Source video/audio path
        output_path: Output path
        target_loudness: Target integrated loudness in LUFS (YouTube uses -14)
        true_peak: Maximum true peak in dBTP
        show_progress: Show progress
    
    Returns:
        Output path
    """
    af_filter = f"loudnorm=I={target_loudness}:TP={true_peak}:LRA=11"
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-af', af_filter,
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    if show_progress:
        print(f"Normalizing audio to {target_loudness} LUFS...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to normalize audio: {result.stderr}")
    
    return output_path


def full_audio_cleanup(
    input_path: str,
    output_path: str,
    remove_clicks: bool = True,
    reduce_noise: bool = True,
    normalize: bool = True,
    noise_floor: int = -25,
    target_loudness: float = -14,
    show_progress: bool = True
) -> str:
    """
    Apply full audio cleanup pipeline.
    
    Args:
        input_path: Source video/audio path
        output_path: Output path
        remove_clicks: Apply click removal
        reduce_noise: Apply noise reduction
        normalize: Apply loudness normalization
        noise_floor: Noise floor for reduction
        target_loudness: Target loudness in LUFS
        show_progress: Show progress
    
    Returns:
        Output path
    """
    # Build combined filter chain
    filters = []
    
    if remove_clicks:
        filters.append("highpass=f=80")
        filters.append("lowpass=f=8000")
    
    if reduce_noise:
        filters.append(f"afftdn=nf={noise_floor}:nt=w:om=o")
    
    if normalize:
        filters.append(f"loudnorm=I={target_loudness}:TP=-1.5:LRA=11")
    
    # Add final dynamic normalization for smoothness
    filters.append("dynaudnorm=f=150:g=15")
    
    af_filter = ",".join(filters)
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-af', af_filter,
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    if show_progress:
        print("Applying full audio cleanup...")
        print(f"  - Click removal: {remove_clicks}")
        print(f"  - Noise reduction: {reduce_noise} (floor: {noise_floor}dB)")
        print(f"  - Normalization: {normalize} (target: {target_loudness} LUFS)")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Audio cleanup failed: {result.stderr}")
    
    return output_path


def extract_audio(
    input_path: str,
    output_path: str,
    format: str = "mp3",
    bitrate: str = "192k"
) -> str:
    """Extract audio track from video."""
    codec_map = {
        "mp3": ("libmp3lame", ".mp3"),
        "aac": ("aac", ".aac"),
        "wav": ("pcm_s16le", ".wav"),
        "flac": ("flac", ".flac")
    }
    
    if format not in codec_map:
        raise ValueError(f"Unknown format: {format}")
    
    codec, ext = codec_map[format]
    
    # Ensure correct extension
    output_path = str(Path(output_path).with_suffix(ext))
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vn',
        '-c:a', codec,
        '-b:a', bitrate,
        output_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to extract audio: {result.stderr}")
    
    return output_path


def replace_audio(
    video_path: str,
    audio_path: str,
    output_path: str,
    sync_offset: float = 0
) -> str:
    """
    Replace video's audio track with another audio file.
    
    Args:
        video_path: Source video path
        audio_path: New audio track path
        output_path: Output path
        sync_offset: Audio offset in seconds (positive = delay audio)
    
    Returns:
        Output path
    """
    cmd = ['ffmpeg', '-v', 'warning', '-y']
    
    if sync_offset != 0:
        cmd.extend(['-itsoffset', str(sync_offset)])
    
    cmd.extend([
        '-i', video_path,
        '-i', audio_path,
        '-map', '0:v',
        '-map', '1:a',
        '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k',
        '-shortest',
        output_path
    ])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to replace audio: {result.stderr}")
    
    return output_path


def adjust_volume(
    input_path: str,
    output_path: str,
    volume: float = 1.0,
    volume_db: Optional[float] = None
) -> str:
    """
    Adjust audio volume.
    
    Args:
        input_path: Source path
        output_path: Output path
        volume: Volume multiplier (1.0 = no change, 2.0 = double)
        volume_db: Volume adjustment in dB (overrides volume if provided)
    
    Returns:
        Output path
    """
    if volume_db is not None:
        af_filter = f"volume={volume_db}dB"
    else:
        af_filter = f"volume={volume}"
    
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
        raise RuntimeError(f"Failed to adjust volume: {result.stderr}")
    
    return output_path


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Audio cleanup for screen recordings")
    parser.add_argument("input", help="Input video/audio file")
    parser.add_argument("-o", "--output", help="Output file path")
    
    # Cleanup options
    parser.add_argument("--clicks", action="store_true",
                        help="Remove mouse click sounds")
    parser.add_argument("--keyboard", action="store_true",
                        help="Reduce keyboard noise")
    parser.add_argument("--normalize", action="store_true",
                        help="Normalize audio loudness")
    parser.add_argument("--full", action="store_true",
                        help="Apply full cleanup (clicks + keyboard + normalize)")
    
    # Parameters
    parser.add_argument("--noise-floor", type=int, default=-25,
                        help="Noise floor in dB for reduction (default: -25)")
    parser.add_argument("--loudness", type=float, default=-14,
                        help="Target loudness in LUFS (default: -14)")
    
    # Other operations
    parser.add_argument("--extract", choices=["mp3", "aac", "wav", "flac"],
                        help="Extract audio in specified format")
    parser.add_argument("--volume", type=float,
                        help="Adjust volume (1.0 = no change)")
    parser.add_argument("--volume-db", type=float,
                        help="Adjust volume in dB")
    
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    # Generate output path if not specified
    if args.output:
        output_path = args.output
    else:
        input_p = Path(args.input)
        suffix = "_cleaned" if not args.extract else ""
        ext = f".{args.extract}" if args.extract else input_p.suffix
        output_path = str(input_p.parent / f"{input_p.stem}{suffix}{ext}")
    
    try:
        if args.extract:
            # Extract audio
            result = extract_audio(args.input, output_path, args.extract)
            if not args.quiet:
                print(f"Audio extracted to: {result}")
        
        elif args.volume is not None or args.volume_db is not None:
            # Adjust volume
            result = adjust_volume(args.input, output_path, 
                                   args.volume or 1.0, args.volume_db)
            if not args.quiet:
                print(f"Volume adjusted: {result}")
        
        elif args.full:
            # Full cleanup
            result = full_audio_cleanup(
                args.input, output_path,
                noise_floor=args.noise_floor,
                target_loudness=args.loudness,
                show_progress=not args.quiet
            )
            if not args.quiet:
                print(f"\nOutput: {result}")
        
        elif args.clicks:
            result = remove_mouse_clicks(args.input, output_path, not args.quiet)
            if not args.quiet:
                print(f"Output: {result}")
        
        elif args.keyboard:
            result = reduce_keyboard_noise(
                args.input, output_path, args.noise_floor, not args.quiet)
            if not args.quiet:
                print(f"Output: {result}")
        
        elif args.normalize:
            result = normalize_audio(
                args.input, output_path, args.loudness, show_progress=not args.quiet)
            if not args.quiet:
                print(f"Output: {result}")
        
        else:
            # Default to full cleanup
            result = full_audio_cleanup(
                args.input, output_path,
                noise_floor=args.noise_floor,
                target_loudness=args.loudness,
                show_progress=not args.quiet
            )
            if not args.quiet:
                print(f"\nOutput: {result}")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
