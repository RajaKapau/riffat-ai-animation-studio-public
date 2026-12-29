"""Deterministic frame sampling and audio diagnostics. Python standard library only."""
import argparse
import json
from pathlib import Path
import wave


def sample_frames(start, end, count):
    if not 2 <= count <= end - start + 1:
        raise ValueError("sample count must fit the inclusive frame range")
    return [start + round(i * (end - start) / (count - 1)) for i in range(count)]


def inspect_audio(path, start, end, fps):
    if fps <= 0 or end < start:
        raise ValueError("invalid timeline")
    with wave.open(str(path), "rb") as sound:
        samples = sound.getnframes()
        rate = sound.getframerate()
        channels = sound.getnchannels()
        width = sound.getsampwidth()
        if len(sound.readframes(samples)) != samples * width * channels:
            raise ValueError("truncated audio")
    return dict(channels=channels, rate=rate, samples=samples,
                pad_samples=round((end - start + 1) * rate / fps) - samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", type=Path)
    parser.add_argument("--wav", type=Path)
    args = parser.parse_args()
    config = json.loads(args.preset.read_text())
    start, end = config["start"], config["end"]
    result = {"sample_frames": sample_frames(start, end, config["samples"])}
    if args.wav:
        result["audio"] = inspect_audio(args.wav, start, end, config["fps"])
    print(json.dumps(result, indent=2))
