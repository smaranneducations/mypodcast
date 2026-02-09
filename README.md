# MyPodcast - AI Deepfake Podcast Generator

A pipeline for generating photorealistic 30-minute podcast videos using DeepFaceLab, Flux.1-dev, and Google Cloud Platform.

## Architecture Overview

This project uses a **"Puppet Master"** approach — we do NOT generate video from text. We **transform real video** by swapping faces and syncing audio.

### The Pipeline

1. **Asset Generation** — Generate 3,000+ synthetic training images per character using Flux.1-dev + IP-Adapter
2. **Face Extraction & Alignment** — Crop and align faces from generated images and driver video
3. **Master Model Training** — Fine-tune a pre-trained SAEHD checkpoint with character identity (24-48h)
4. **Driver Video Prep** — Record/source real footage, sync AI audio with Wav2Lip
5. **Scene Fine-Tuning** — Adapt the Master Model to specific scene lighting (1-2h per scene)
6. **Render & Merge** — Export final deepfake video frame-by-frame

## Infrastructure (GCP)

| Component | Service | Purpose |
|-----------|---------|---------|
| Compute | Vertex AI Workbench | Jupyter Notebook with GPU |
| GPU | NVIDIA L4 (g2-standard-4) | Training & inference |
| Storage | Cloud Storage Bucket | Datasets, models, videos |

## Cloud Storage Structure

```
[prefix]-studio-assets/
├── [prefix]_00_seed_face_char_A/    # Source photo for Character A (CIO)
├── [prefix]_00_seed_face_char_B/    # Source photo for Character B (Podcaster)
├── [prefix]_01_input_faces_char_A/  # 3,000 generated images for Char A
├── [prefix]_02_input_faces_char_B/  # 3,000 generated images for Char B
├── [prefix]_03_models_pretrained/   # SAEHD pre-trained checkpoint
├── [prefix]_04_models_master/       # Trained identity models
├── [prefix]_05_driver_clips/        # Real video footage
├── [prefix]_06_driver_audio/        # AI-generated audio (ElevenLabs)
├── [prefix]_07_temp_workspace/      # Extracted frames during processing
└── [prefix]_08_final_output/        # Final rendered MP4s
```

## Characters

- **Character A (CIO)**: Seed file `Me.png`
- **Character B (Podcaster)**: Seed file `interviewer podcaster.png`

## Key Concepts

- **Master Model** = Identity (face shape, eyes, nose) — trained once
- **Fine-Tuning** = Scene adaptation (lighting, shadows) — done per video
- **Branching Workflow** = Load Master → Fine-tune for scene → Render → Discard branch
- **6-Dimensional Prompts** = Angles + Lighting + Expressions + Phonemes + Camera Lens + Clothing
