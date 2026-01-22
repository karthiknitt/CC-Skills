#!/usr/bin/env python3
"""
Video Analyzer - Extract comprehensive video properties using ffprobe.
"""

import subprocess
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def analyze_video(input_path: str) -> Dict[str, Any]:
    """
    Extract comprehensive video properties using ffprobe.
    
    Returns dict with format info, video stream, audio stream details.
    """
    if not Path(input_path).exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', input_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr}")
    
    data = json.loads(result.stdout)
    
    # Parse into friendly format
    analysis = {
        "file_path": str(Path(input_path).resolve()),
        "file_name": Path(input_path).name,
        "format": {},
        "video": None,
        "audio": None,
        "issues": []
    }
    
    # Format info
    fmt = data.get("format", {})
    analysis["format"] = {
        "format_name": fmt.get("format_name"),
        "duration": float(fmt.get("duration", 0)),
        "duration_formatted": format_duration(float(fmt.get("duration", 0))),
        "size_bytes": int(fmt.get("size", 0)),
        "size_mb": round(int(fmt.get("size", 0)) / (1024 * 1024), 2),
        "bit_rate": int(fmt.get("bit_rate", 0)),
        "bit_rate_mbps": round(int(fmt.get("bit_rate", 0)) / 1_000_000, 2)
    }
    
    # Stream info
    for stream in data.get("streams", []):
        codec_type = stream.get("codec_type")
        
        if codec_type == "video" and analysis["video"] is None:
            analysis["video"] = parse_video_stream(stream)
            # Check for issues
            if is_variable_frame_rate(stream):
                analysis["issues"].append("Variable frame rate (VFR) detected - may cause sync issues")
        
        elif codec_type == "audio" and analysis["audio"] is None:
            analysis["audio"] = parse_audio_stream(stream)
    
    # Check for missing streams
    if analysis["video"] is None:
        analysis["issues"].append("No video stream found")
    if analysis["audio"] is None:
        analysis["issues"].append("No audio stream found")
    
    return analysis


def parse_video_stream(stream: Dict) -> Dict[str, Any]:
    """Parse video stream details."""
    # Calculate frame rate
    r_frame_rate = stream.get("r_frame_rate", "0/1")
    try:
        num, den = map(int, r_frame_rate.split('/'))
        fps = round(num / den, 2) if den else 0
    except:
        fps = 0
    
    return {
        "codec": stream.get("codec_name"),
        "codec_long": stream.get("codec_long_name"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "resolution": f"{stream.get('width')}x{stream.get('height')}",
        "aspect_ratio": stream.get("display_aspect_ratio"),
        "frame_rate": fps,
        "frame_rate_raw": r_frame_rate,
        "total_frames": int(stream.get("nb_frames", 0)) or None,
        "bit_rate": int(stream.get("bit_rate", 0)) or None,
        "pix_fmt": stream.get("pix_fmt"),
        "color_space": stream.get("color_space"),
        "is_vfr": is_variable_frame_rate(stream)
    }


def parse_audio_stream(stream: Dict) -> Dict[str, Any]:
    """Parse audio stream details."""
    return {
        "codec": stream.get("codec_name"),
        "codec_long": stream.get("codec_long_name"),
        "sample_rate": int(stream.get("sample_rate", 0)),
        "channels": stream.get("channels"),
        "channel_layout": stream.get("channel_layout"),
        "bit_rate": int(stream.get("bit_rate", 0)) or None,
        "bits_per_sample": stream.get("bits_per_sample")
    }


def is_variable_frame_rate(stream: Dict) -> bool:
    """Check if video has variable frame rate."""
    r_frame_rate = stream.get("r_frame_rate", "0/1")
    avg_frame_rate = stream.get("avg_frame_rate", "0/1")
    
    try:
        r_num, r_den = map(int, r_frame_rate.split('/'))
        a_num, a_den = map(int, avg_frame_rate.split('/'))
        
        r_fps = r_num / r_den if r_den else 0
        a_fps = a_num / a_den if a_den else 0
        
        # If reported and average frame rates differ significantly, likely VFR
        if r_fps > 0 and a_fps > 0:
            diff = abs(r_fps - a_fps) / r_fps
            return diff > 0.05  # More than 5% difference
    except:
        pass
    
    return False


def format_duration(seconds: float) -> str:
    """Format duration as HH:MM:SS.ms"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    else:
        return f"{minutes:02d}:{secs:06.3f}"


def print_analysis(analysis: Dict[str, Any]) -> None:
    """Print formatted analysis report."""
    print("=" * 60)
    print(f"VIDEO ANALYSIS: {analysis['file_name']}")
    print("=" * 60)
    
    # Format info
    fmt = analysis["format"]
    print(f"\n📁 FILE INFO")
    print(f"   Format: {fmt['format_name']}")
    print(f"   Duration: {fmt['duration_formatted']} ({fmt['duration']:.2f}s)")
    print(f"   Size: {fmt['size_mb']} MB")
    print(f"   Bitrate: {fmt['bit_rate_mbps']} Mbps")
    
    # Video info
    if analysis["video"]:
        v = analysis["video"]
        print(f"\n🎬 VIDEO STREAM")
        print(f"   Codec: {v['codec']} ({v['codec_long']})")
        print(f"   Resolution: {v['resolution']}")
        print(f"   Aspect Ratio: {v['aspect_ratio']}")
        print(f"   Frame Rate: {v['frame_rate']} fps {'(VFR!)' if v['is_vfr'] else ''}")
        print(f"   Pixel Format: {v['pix_fmt']}")
        if v['total_frames']:
            print(f"   Total Frames: {v['total_frames']}")
    else:
        print(f"\n🎬 VIDEO STREAM: Not found")
    
    # Audio info
    if analysis["audio"]:
        a = analysis["audio"]
        print(f"\n🔊 AUDIO STREAM")
        print(f"   Codec: {a['codec']} ({a['codec_long']})")
        print(f"   Sample Rate: {a['sample_rate']} Hz")
        print(f"   Channels: {a['channels']} ({a['channel_layout']})")
        if a['bit_rate']:
            print(f"   Bitrate: {a['bit_rate'] // 1000} kbps")
    else:
        print(f"\n🔊 AUDIO STREAM: Not found")
    
    # Issues
    if analysis["issues"]:
        print(f"\n⚠️  ISSUES DETECTED")
        for issue in analysis["issues"]:
            print(f"   - {issue}")
    
    print("\n" + "=" * 60)


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Analyze video file properties")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    
    try:
        analysis = analyze_video(args.input)
        
        if args.json:
            print(json.dumps(analysis, indent=2))
        else:
            print_analysis(analysis)
            
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
