# Release Rescuer V3 evidence reel

A silent 30-second presentation of **real local HTTP decision receipts**, not a recording of the hosted browser UI. `run_receipt.json` contains three fresh synthetic fixture evaluations and a local verification of two historical Pinecone records. The tested V3 runtime is the same pinned source as the public Sprite lab. It did not perform a fresh connector read, contact real CI or deploy any release. See [the actual signed-out remote verification](../demo_v3/deployment_receipt.json) for prior evidence from Fly.io.

The three actual responses show missing-manifest BLOCKED, wrong-revision BLOCKED, and corrected-fixture READY FOR REVIEW. All have distinct run IDs; `proof` contains recorded historical evidence. The last frame explicitly identifies the source as local synthetic execution.

To render the reel from these exact saved receipts, install Pillow and FFmpeg independently and run `python3 judge_reel/render.py`, then from that directory:

```sh
ffmpeg -framerate 1/6 -i frame_%02d.png -vf 'fps=24,format=yuv420p' -c:v libx264 -preset fast -crf 20 -movflags +faststart Release_Rescuer_Evidence_Reel.mp4
```

The fonts are DejaVu Sans and DejaVu Sans Mono. The render uses typographic evidence cards, not a simulation of the public UI. No audio, artificial performance demonstration or external content is used.

Live interactive demo: https://release-rescuer-hackmas-cal4b.sprites.app/?v=3
