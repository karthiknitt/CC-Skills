#!/usr/bin/env python3
"""
Silence Detector - Detect silent segments in video/audio files.
Generates a detailed report for review before trimming.
"""

import subprocess
import re
import sys
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass


@dataclass
class SilenceSegment:
    """Represents a detected silence segment."""
    start: float
    end: float
    duration: float
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "start": self.start,
            "end": self.end,
            "duration": self.duration
        }


def detect_silences(
    input_path: str,
    threshold_db: float = -30,
    min_duration: float = 0.5
) -> List[SilenceSegment]:
    """
    Detect silent segments in a media file.
    
    Args:
        input_path: Path to video/audio file
        threshold_db: Volume threshold in dB (default -30dB)
        min_duration: Minimum silence duration in seconds (default 0.5s)
    
    Returns:
        List of SilenceSegment objects
    """
    if not Path(input_path).exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    cmd = [
        'ffmpeg', '-i', input_path, '-af',
        f'silencedetect=noise={threshold_db}dB:d={min_duration}',
        '-f', 'null', '-'
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Parse silencedetect output from stderr
    silences = []
    silence_start = None
    
    for line in result.stderr.split('\n'):
        # Match silence_start
        start_match = re.search(r'silence_start: ([\d.]+)', line)
        if start_match:
            silence_start = float(start_match.group(1))
        
        # Match silence_end
        end_match = re.search(r'silence_end: ([\d.]+)', line)
        if end_match and silence_start is not None:
            silence_end = float(end_match.group(1))
            duration = silence_end - silence_start
            silences.append(SilenceSegment(
                start=silence_start,
                end=silence_end,
                duration=duration
            ))
            silence_start = None
    
    return silences


def get_video_duration(input_path: str) -> float:
    """Get total duration of media file."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 0))


def generate_silence_report(
    input_path: str,
    silences: List[SilenceSegment],
    threshold_db: float,
    min_duration: float
) -> Dict[str, Any]:
    """Generate comprehensive silence report."""
    total_duration = get_video_duration(input_path)
    total_silence = sum(s.duration for s in silences)
    content_duration = total_duration - total_silence
    
    report = {
        "file": str(Path(input_path).resolve()),
        "settings": {
            "threshold_db": threshold_db,
            "min_duration": min_duration
        },
        "summary": {
            "total_duration": total_duration,
            "total_duration_formatted": format_time(total_duration),
            "silence_count": len(silences),
            "total_silence_duration": round(total_silence, 3),
            "content_duration": round(content_duration, 3),
            "silence_percentage": round((total_silence / total_duration) * 100, 1) if total_duration > 0 else 0
        },
        "silences": [s.to_dict() for s in silences],
        "removal_options": {
            "complete_removal": {
                "description": "Remove all silence completely (jump cuts)",
                "estimated_duration": round(content_duration, 3),
                "time_saved": round(total_silence, 3)
            },
            "shortened": {
                "description": "Shorten each silence to 0.3s for natural pacing",
                "estimated_duration": round(content_duration + (len(silences) * 0.3), 3),
                "time_saved": round(total_silence - (len(silences) * 0.3), 3)
            }
        }
    }
    
    return report


def format_time(seconds: float) -> str:
    """Format seconds as MM:SS.ms or HH:MM:SS.ms"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:05.2f}"
    return f"{minutes:02d}:{secs:05.2f}"


def print_report(report: Dict[str, Any]) -> None:
    """Print formatted silence report."""
    print("=" * 70)
    print("SILENCE DETECTION REPORT")
    print("=" * 70)
    
    print(f"\n📁 File: {Path(report['file']).name}")
    print(f"⚙️  Settings: {report['settings']['threshold_db']}dB threshold, "
          f"{report['settings']['min_duration']}s minimum")
    
    summary = report["summary"]
    print(f"\n📊 SUMMARY")
    print(f"   Total Duration: {summary['total_duration_formatted']}")
    print(f"   Silences Found: {summary['silence_count']}")
    print(f"   Total Silence: {format_time(summary['total_silence_duration'])} "
          f"({summary['silence_percentage']}%)")
    print(f"   Content Duration: {format_time(summary['content_duration'])}")
    
    if report["silences"]:
        print(f"\n🔇 SILENCE SEGMENTS")
        print(f"   {'#':<4} {'Start':<12} {'End':<12} {'Duration':<10}")
        print(f"   {'-'*4} {'-'*12} {'-'*12} {'-'*10}")
        
        for i, silence in enumerate(report["silences"], 1):
            print(f"   {i:<4} {format_time(silence['start']):<12} "
                  f"{format_time(silence['end']):<12} "
                  f"{silence['duration']:.2f}s")
    
    print(f"\n✂️  REMOVAL OPTIONS")
    opts = report["removal_options"]
    print(f"\n   Option 1: Complete Removal")
    print(f"   {opts['complete_removal']['description']}")
    print(f"   → New duration: {format_time(opts['complete_removal']['estimated_duration'])}")
    print(f"   → Time saved: {format_time(opts['complete_removal']['time_saved'])}")
    
    print(f"\n   Option 2: Shortened (Natural Pacing)")
    print(f"   {opts['shortened']['description']}")
    print(f"   → New duration: {format_time(opts['shortened']['estimated_duration'])}")
    print(f"   → Time saved: {format_time(opts['shortened']['time_saved'])}")
    
    print("\n" + "=" * 70)


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Detect silences in video/audio")
    parser.add_argument("input", help="Input video/audio file")
    parser.add_argument("-t", "--threshold", type=float, default=-30,
                        help="Silence threshold in dB (default: -30)")
    parser.add_argument("-d", "--duration", type=float, default=0.5,
                        help="Minimum silence duration in seconds (default: 0.5)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("-o", "--output", help="Save report to file")
    
    args = parser.parse_args()
    
    try:
        silences = detect_silences(args.input, args.threshold, args.duration)
        report = generate_silence_report(args.input, silences, args.threshold, args.duration)
        
        if args.json:
            output = json.dumps(report, indent=2)
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(output)
                print(f"Report saved to: {args.output}")
            else:
                print(output)
        else:
            print_report(report)
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(report, f, indent=2)
                print(f"\nJSON report saved to: {args.output}")
                
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
