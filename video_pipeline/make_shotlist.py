#!/usr/bin/env python3
"""Timed shot list + generation cost estimate. Read-only: spends nothing.

Usage:
    python3 make_shotlist.py                 # print shot list + estimate
    python3 make_shotlist.py --json          # machine-readable
"""
import argparse
import json
import os

REEL_DUR = 15.0
FPS = 24
OUT_W, OUT_H = 1080, 1920

# PLACEHOLDER prices in USD per 5-second generated clip.
# Verify against the provider pricing page before approving a render:
#   https://fal.ai/pricing   https://runwayml.com/pricing
PRICING = {
    "fal:wan-i2v": {"usd_per_clip": 0.20, "note": "Wan 2.x I2V, fast tier"},
    "fal:kling-std": {"usd_per_clip": 0.35, "note": "Kling 1.6 standard I2V"},
    "runway:gen4_turbo": {"usd_per_clip": 0.50, "note": "Gen-4 Turbo I2V"},
}

SHOTS = [
    {
        "id": "shot1",
        "start": 0.0, "dur": 5.0,
        "title": "The court and Rama's preparation",
        "ref": "assets/refs/shot1_court.png",
        "prompt_file": "prompts/shot1.txt",
        "i2v": ("First frame: wide golden court, big-eyed Rama in yellow "
                "dhoti and crown standing before the pedestal holding the "
                "great gold bow, sage watching from the left. Action: Rama "
                "steps forward, plants his feet, sets both hands on the bow "
                "grip; courtiers hold their breath. Camera: slow push-in "
                "toward the bow. Ending frame: close on Rama's hands closed "
                "around the grip, eyes narrowed. Sound: soft court murmur, "
                "low drone, one deep drum hit as he grips."),
    },
    {
        "id": "shot2",
        "start": 5.0, "dur": 5.0,
        "title": "Lifting and drawing the bow",
        "ref": "assets/refs/shot2_grip.png",
        "prompt_file": "prompts/shot2.txt",
        "i2v": ("First frame: close on the gold bow, Rama's hands stacked on "
                "the grip. Action: Rama lifts the bow off its stand, plants "
                "it, and draws; his arms flex, the bow bends into a deep C, "
                "gold ornaments trembling; he grits his teeth. Camera: slow "
                "orbit left to right, ending on the bent bow's full arc. "
                "Ending frame: bow fully bent, string taut, flash about to "
                "burst. Sound: riser, creaking wood, accelerating drums that "
                "stop dead."),
    },
    {
        "id": "shot3",
        "start": 10.0, "dur": 5.0,
        "title": "The break and the reaction",
        "ref": "assets/refs/shot3_break.png",
        "prompt_file": "prompts/shot3.txt",
        "i2v": ("First frame: the fully bent gold bow in Rama's hands. "
                "Action: a blinding flash - the bow snaps in two; the string "
                "whips away, petals burst outward and rain down; shockwave "
                "rings expand; Sita throws her hands up in joy, the sage "
                "raises his staff, Rama lifts both arms in triumph. Camera: "
                "quick pull-back to wide as petals fall. Ending frame: the "
                "two halves resting on the floor, everyone rejoicing under "
                "falling petals. Sound: thunderclap crack, string whip, "
                "conch call swelling under cheers."),
    },
]


def estimate(provider_model):
    n = len(SHOTS)
    p = PRICING[provider_model]["usd_per_clip"]
    return {
        "provider_model": provider_model,
        "clips": n,
        "usd_per_clip": p,
        "total_usd": round(n * p, 2),
        "note": PRICING[provider_model]["note"] + " — PLACEHOLDER, verify",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--pricing-key", default="fal:wan-i2v",
                    choices=sorted(PRICING))
    args = ap.parse_args()

    est = estimate(args.pricing_key)
    if args.json:
        print(json.dumps({"reel_seconds": REEL_DUR, "shots": SHOTS,
                          "estimate": est}, indent=2))
        return

    print(f"Reel: {REEL_DUR:.0f}s @ {FPS} fps, {OUT_W}x{OUT_H} portrait\n")
    for s in SHOTS:
        print(f"[{s['id']}] {s['start']:>4.1f}s -> {s['start'] + s['dur']:>4.1f}s"
              f"  {s['title']}")
        print(f"    ref:    {s['ref']}")
        print(f"    prompt: {s['prompt_file']}\n")
    print("Cost estimate (not spent until you approve generation):")
    print(f"  {est['clips']} clips x ${est['usd_per_clip']:.2f} = "
          f"${est['total_usd']:.2f}  [{est['provider_model']}]")
    print(f"  ({est['note']})")
    print("\nNext step: review refs + prompts, then run e.g.")
    print("  python3 generate_shot.py shot1 --provider dry   # free placeholder")
    print("  python3 generate_shot.py shot1 --provider fal   # needs FAL_KEY")


if __name__ == "__main__":
    main()
