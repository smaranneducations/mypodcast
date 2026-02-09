# MyPodcast — AI-Animated Podcast Generator

A pipeline for generating photorealistic 15-30 minute podcast videos using **Unreal Engine 5**, **MetaHuman**, **Blender**, **NVIDIA Audio2Face**, and **Google Cloud Platform**.

> **Status:** Paused — resuming within 1 week. GCP infrastructure is configured.

## Architecture Overview

This project uses a **fully animated** approach — no deepfakes, no real video. Every frame is rendered from 3D assets in Unreal Engine.

### The Pipeline

```
Text Script → AI Audio → Facial Animation → Body Animation → Camera Logic → Render → MP4
```

1. **Script** — LLM or manual script with dialogue, timestamps, and stage directions
2. **Audio** — ElevenLabs generates two distinct voice tracks (one per character)
3. **Facial Animation** — NVIDIA Audio2Face auto-generates lip sync + expressions from audio
4. **Body Animation** — Pre-built seated/idle animations with scripted gestures
5. **Camera Switching** — Python-driven camera cuts (wide shot, close-ups per speaker)
6. **Render** — Unreal Engine Movie Render Queue outputs final MP4

### Key Tools

| Component | Tool | Purpose |
|-----------|------|---------|
| Characters | MetaHuman Creator | Photorealistic human 3D models |
| Character DNA | MetaHuman DNA editing | Programmatic character variations |
| Scene/Props | Blender (export to UE5) | Podcast studio, desk, chairs, props |
| Rendering | Unreal Engine 5 | Real-time photorealistic rendering |
| Lip Sync | NVIDIA Audio2Face / ACE | Audio-driven facial animation |
| Voices | ElevenLabs API | AI voice generation |
| Automation | UE5 Python API | Scriptable pipeline (one command per episode) |

## Infrastructure (GCP)

| Component | Service | Purpose |
|-----------|---------|---------|
| Compute | Vertex AI Workbench | GPU instance for rendering |
| GPU | NVIDIA A100 (a2-highgpu-1g) | Phase 1: Scene setup, character import, test renders |
| GPU | NVIDIA L4 (g2-standard-4) | Phase 2: Per-episode rendering (cheaper) |
| Storage | Cloud Storage Bucket | Assets, audio, rendered output |
| Access | Remote Desktop (Parsec/Chrome) | GUI access for one-time scene setup |

## Cloud Storage Structure

```
mypodcast-studio-assets/
├── mypodcast_00_characters/          # MetaHuman assets, Blender character files
├── mypodcast_01_scene_assets/        # Studio set: desk, chairs, backdrop, lighting
├── mypodcast_02_audio_input/         # ElevenLabs voice tracks per episode
├── mypodcast_03_animations/          # Body animation clips, gesture library
├── mypodcast_04_unreal_project/      # Unreal Engine project backup
├── mypodcast_05_rendered_output/     # Final MP4s
└── mypodcast_06_temp_workspace/      # Working files during render
```

## Characters

- **Character A (Host):** Created in MetaHuman Creator (one-time, ~30 min)
- **Character B (Guest):** Created in MetaHuman Creator — swappable per episode
- **Guest Roster:** Build 10-20 guest MetaHumans upfront, swap via config file

## What's Done

- [x] GCP project configured (`documentanalyseragent`)
- [x] Cloud Storage bucket created (`mypodcast-studio-assets`)
- [x] GCP setup script ready (`scripts/gcp_setup.sh`)
- [x] Environment configuration (`.env`)
- [ ] Request GPU quota approval (A100 / L4)
- [ ] Create MetaHuman characters
- [ ] Build podcast studio scene in Blender → import to UE5
- [ ] Set up Audio2Face pipeline
- [ ] Build Python automation script
- [ ] First test render

## Quick Start (When Resuming)

```bash
# 1. Provision GCP instance (update gcp_setup.sh GPU type first)
bash scripts/gcp_setup.sh

# 2. Remote desktop into VM for one-time GUI setup
# 3. Create MetaHumans, build scene, configure Audio2Face
# 4. Per episode: run automation script
python scripts/render_episode.py --config episodes/episode_01.yaml
```
