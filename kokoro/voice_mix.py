#!/usr/bin/env python3
"""
voice_mix.py

Mix two Kokoro voice embeddings by computing a weighted average.

Usage:
  python voice_mix.py --voice1 am_adam.pt --voice2 im_nicola.pt --out mixed_voice.pt --weight1 0.6 --weight2 0.4
  python voice_mix.py --voice1 am_adam.pt --voice2 im_nicola.pt --out mixed_voice.pt  # default 0.5/0.5
"""

import argparse
from pathlib import Path

import torch


def load_voice_embedding(path: Path) -> torch.Tensor:
    """Load a voice embedding .pt file."""
    if not path.exists():
        raise FileNotFoundError(f"Voice file not found: {path}")
    return torch.load(path, map_location="cpu")


def mix_embeddings(
    emb1: torch.Tensor,
    emb2: torch.Tensor,
    weight1: float = 0.5,
    weight2: float = 0.5,
) -> torch.Tensor:
    """
    Compute weighted average of two embeddings.
    
    Args:
        emb1: First voice embedding tensor
        emb2: Second voice embedding tensor
        weight1: Weight for first embedding (default: 0.5)
        weight2: Weight for second embedding (default: 0.5)
    
    Returns:
        Mixed embedding tensor
    """
    # Ensure same shape
    if emb1.shape != emb2.shape:
        raise ValueError(
            f"Shape mismatch: emb1={emb1.shape}, emb2={emb2.shape}. "
            "Both embeddings must have the same shape."
        )

    if emb1.dtype != emb2.dtype:
        emb2 = emb2.to(dtype=emb1.dtype)

    total = weight1 + weight2
    w1 = weight1 / total
    w2 = weight2 / total

    mixed = w1 * emb1 + w2 * emb2
    
    return mixed


def main():
    parser = argparse.ArgumentParser(
        description="Mix two Kokoro voice embeddings by weighted average"
    )
    parser.add_argument(
        "--voice1",
        type=Path,
        required=True,
        help="Path to first voice .pt file (e.g., voices/am_adam.pt)",
    )
    parser.add_argument(
        "--voice2",
        type=Path,
        required=True,
        help="Path to second voice .pt file (e.g., voices/im_nicola.pt)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("voices/mixed_voice.pt"),
        help="Output path for mixed voice .pt (default: voices/mixed_voice.pt)",
    )
    parser.add_argument(
        "--weight1",
        type=float,
        default=0.2,
        help="Weight for first voice (default: 0.5)",
    )
    parser.add_argument(
        "--weight2",
        type=float,
        default=0.8,
        help="Weight for second voice (default: 0.5)",
    )
    args = parser.parse_args()

    print(f"Loading voice 1: {args.voice1}")
    emb1 = load_voice_embedding(args.voice1)
    print(f"  Shape: {emb1.shape}, Dtype: {emb1.dtype}")

    print(f"Loading voice 2: {args.voice2}")
    emb2 = load_voice_embedding(args.voice2)
    print(f"  Shape: {emb2.shape}, Dtype: {emb2.dtype}")

    print(f"\nMixing with weights: {args.weight1:.3f} / {args.weight2:.3f}")
    mixed = mix_embeddings(emb1, emb2, args.weight1, args.weight2)
    print(f"Mixed shape: {mixed.shape}, dtype: {mixed.dtype}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(mixed, args.out)
    print(f"\nSaved mixed voice to: {args.out}")
    print(f"File size: {args.out.stat().st_size} bytes")
    print(f"\nYou can now use this voice in Kokoro TTS:")
    print(f'  --voice {args.out.stem}')

if __name__ == "__main__":
    main()
