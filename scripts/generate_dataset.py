"""
============================================================
DEEPFAKE STUDIO: 6-DIMENSIONAL IMAGE GENERATION FACTORY
============================================================
Generates 3,000+ training images per character using Flux.1-dev + IP-Adapter.
Run this inside the Vertex AI Workbench JupyterLab notebook.

PREREQUISITES:
  1. pip install -U diffusers transformers accelerate sentencepiece protobuf huggingface_hub
  2. huggingface-cli login (or run: from huggingface_hub import login; login())
  3. Accept Flux license at: https://huggingface.co/black-forest-labs/FLUX.1-dev
  4. Upload seed photos to GCS bucket

CHARACTERS:
  - Character A (CIO): Seed file "Me.png" in _00_seed_face_char_A
  - Character B (Podcaster): Seed file "interviewer podcaster.png" in _00_seed_face_char_B
============================================================
"""

import torch
from diffusers import FluxPipeline
from diffusers.utils import load_image
from google.cloud import storage
import os
import random

# --- CONFIGURATION (EDIT THESE) ---
BUCKET_NAME = "mypodcast-studio-assets"   # <--- YOUR EXACT BUCKET NAME
PROJECT_PREFIX = "mypodcast"              # <--- YOUR PREFIX

# --- INTERACTIVE SETUP ---
print("=" * 50)
print("FACTORY SETUP: DEEP PODCAST MODE")
print("=" * 50)
print("How many images do you want to generate PER CHARACTER?")
print("  Type '5'    -> Quick Test (Do this first)")
print("  Type '3000' -> Full Overnight Production")
user_count = input("ENTER NUMBER: ").strip()
TOTAL_IMAGES = int(user_count)

# --- THE 6-DIMENSIONAL PROMPT MIXER ---

# 1. ANGLES (Geometry & Head Rotation)
angles = [
    "front view", "side profile view", "looking left", "looking right",
    "looking up", "looking down", "3/4 angle view", "extreme close up on eyes"
]

# 2. LIGHTING (Environment & Shadows)
lighting = [
    "soft studio lighting", "harsh sunlight", "dim cinematic lighting",
    "neon blue lighting", "warm sunset lighting", "office fluorescence",
    "dramatic rim lighting", "natural window light"
]

# 3. EXPRESSIONS (Emotion)
emotions = [
    "neutral expression", "smiling", "laughing hard",
    "serious focused expression", "surprised eyebrows raised", "suspicious squinting",
    "concerned look", "excited expression"
]

# 4. PHONEMES (Mouth Shapes - CRITICAL for Lip Sync)
mouth_shapes = [
    "mouth closed tightly", "mouth slightly open talking", "mouth wide open screaming",
    "biting lip", "pursed lips", "yawning", "making an 'O' sound", "making an 'E' sound"
]

# 5. CAMERA LENS (Distortion & Focal Length)
cameras = [
    "shot on 35mm lens", "shot on 85mm portrait lens", "wide angle selfie camera",
    "4k webcam footage", "high resolution dslr", "low angle shot", "high angle shot"
]

# 6. CLOTHING (To prevent 'suit-baking')
clothing = [
    "wearing a suit", "wearing a t-shirt", "wearing a hoodie",
    "wearing a button-down shirt", "wearing a turtle neck", "wearing a polo shirt"
]

# --- CHARACTER DEFINITIONS ---
jobs = [
    {
        "name": "Character A (CIO)",
        "seed_filename": "Me.png",
        "input_folder": f"{PROJECT_PREFIX}_00_seed_face_char_A",
        "output_folder": f"{PROJECT_PREFIX}_01_input_faces_char_A",
        "trigger_word": "man"
    },
    {
        "name": "Character B (Podcaster)",
        "seed_filename": "interviewer podcaster.png",
        "input_folder": f"{PROJECT_PREFIX}_00_seed_face_char_B",
        "output_folder": f"{PROJECT_PREFIX}_02_input_faces_char_B",
        "trigger_word": "woman"
    }
]


# --- HELPER: SAFETY CHECK (Clean old files before regenerating) ---
def check_and_clean_folder(bucket_obj, folder_path, storage_client_obj):
    """
    Checks if files exist in the output folder.
    Asks user for permission to delete before proceeding.
    """
    print(f"  Checking folder: {folder_path}...")
    blobs = list(bucket_obj.list_blobs(prefix=folder_path))
    file_count = len(blobs)

    if file_count > 0:
        print(f"  WARNING: Found {file_count} existing files in '{folder_path}'")
        print("    If you are restarting after a crash, type 'n' to keep old files.")
        print("    If this is a new run, type 'y' to delete old files.")
        user_input = input("  DELETE them and start fresh? (y/n): ").lower().strip()

        if user_input == 'y':
            print("  Cleaning up (Deleting files)...")
            for blob in blobs:
                blob.delete()
            print(f"  Deleted {file_count} files. Folder is clean.")
        else:
            print("  Keeping files. New images will be added/overwritten.")
    else:
        print("  Folder is clean.")


# --- INITIALIZATION ---
print("\nConnecting to Google Cloud Storage...")
storage_client = storage.Client()
bucket = storage_client.bucket(BUCKET_NAME)

# 1. RUN PRE-FLIGHT SAFETY CHECKS
print("\nRUNNING SAFETY CHECKS...")
for job in jobs:
    check_and_clean_folder(bucket, job['output_folder'], storage_client)

# 2. LOAD AI MODEL
print("\nLoading Flux.1-dev Engine... (This takes ~3 mins)")
pipe = FluxPipeline.from_pretrained(
    "black-forest-labs/FLUX.1-dev",
    torch_dtype=torch.bfloat16
)
# Load IP-Adapter (The Face Cloner)
pipe.load_ip_adapter_instance("huggingface/ip-adapter-flux", subfolder="flux-ip-adapter")
pipe.enable_model_cpu_offload()

# --- THE FACTORY LOOP ---
print(f"\nFACTORY STARTED. Target: {TOTAL_IMAGES} images per character.")

for job in jobs:
    print(f"\n{'=' * 50}")
    print(f"STARTING JOB: {job['name']}")
    print(f"{'=' * 50}")

    # A. Download Seed
    local_seed = f"local_{job['seed_filename']}"
    blob_path = f"{job['input_folder']}/{job['seed_filename']}"
    blob = bucket.blob(blob_path)

    if not blob.exists():
        print(f"ERROR: Could not find seed file at {blob_path}. Skipping.")
        continue

    blob.download_to_filename(local_seed)
    seed_image = load_image(local_seed)
    print(f"Loaded Seed: {job['seed_filename']}")

    # B. Generation Loop
    print(f"Generating {TOTAL_IMAGES} images...")
    for i in range(TOTAL_IMAGES):
        # --- THE 6-DIMENSIONAL MIXER ---
        angle = random.choice(angles)
        light = random.choice(lighting)
        emo = random.choice(emotions)
        mouth = random.choice(mouth_shapes)
        cam = random.choice(cameras)
        cloth = random.choice(clothing)

        # Construct the Prompt
        prompt = (
            f"photo of a {job['trigger_word']}, {angle}, {emo}, {mouth}, "
            f"{light}, {cam}, {cloth}, detailed skin texture, pores, 4k, photorealistic"
        )

        # Generate
        image = pipe(
            prompt,
            ip_adapter_image=seed_image,
            ip_adapter_scale=0.7,   # Identity Strength (0.6 - 0.8 is best)
            guidance_scale=3.5,
            num_inference_steps=25,
            height=1024,
            width=1024,
        ).images[0]

        # Save Local -> Upload Cloud -> Delete Local
        filename = f"{job['name'].split()[0]}_{i:04d}.jpg"
        image.save(filename)

        dest_blob = bucket.blob(f"{job['output_folder']}/{filename}")
        dest_blob.upload_from_filename(filename)

        os.remove(filename)

        # Progress Log (Every 10 images)
        if i % 10 == 0:
            print(f"  [{i}/{TOTAL_IMAGES}] {prompt[:80]}...")

    print(f"Job Finished for {job['name']}")

print(f"\n{'=' * 50}")
print("FACTORY SHUTDOWN. All jobs complete. Check your Bucket!")
print(f"{'=' * 50}")
