"""
============================================================
FACE RESTORER: Fix blurry seed photos using GFPGAN
============================================================
Uses GFPGAN (by Tencent) to hallucinate missing details
(eyelashes, skin pores) onto blurry source photos.

Run this BEFORE the image generation factory if your seed
photo is low quality.

USAGE (in Jupyter Notebook):
  Run cells below after uploading blurry photo to bucket.

PREREQUISITES:
  pip install gfpgan basicsr realesrgan
============================================================
"""

import os
import cv2
import matplotlib.pyplot as plt
from gfpgan import GFPGANer
from google.cloud import storage


def restore_face(bucket_name, project_prefix, character="A", image_name="Me.png"):
    """
    Downloads a blurry photo from GCS, restores it with GFPGAN,
    shows before/after comparison, and uploads the fixed version.
    """
    # Setup paths
    if character.upper() == "A":
        folder = f"{project_prefix}_00_seed_face_char_A"
    else:
        folder = f"{project_prefix}_00_seed_face_char_B"

    local_blurry = "blurry_input.jpg"
    local_fixed = "fixed_output.jpg"
    gcs_source_path = f"{folder}/{image_name}"

    # 1. Download blurry photo
    print(f"Downloading {gcs_source_path}...")
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(gcs_source_path)

    if not blob.exists():
        raise FileNotFoundError(f"Photo not found at {gcs_source_path}. Upload it first.")

    blob.download_to_filename(local_blurry)

    # 2. Run AI Restoration
    print("Restoring face details with GFPGAN...")
    restorer = GFPGANer(
        model_path='https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.3.pth',
        upscale=2,
        arch='clean',
        channel_multiplier=2,
        bg_upsampler=None
    )

    img = cv2.imread(local_blurry, cv2.IMREAD_COLOR)
    cropped_faces, restored_faces, restored_img = restorer.enhance(
        img, has_aligned=False, only_center_face=True, paste_back=True
    )

    cv2.imwrite(local_fixed, restored_img)

    # 3. Show Comparison
    print("PREVIEW (Left: Original | Right: Restored)")
    fig, axs = plt.subplots(1, 2, figsize=(10, 5))
    axs[0].imshow(cv2.cvtColor(cv2.imread(local_blurry), cv2.COLOR_BGR2RGB))
    axs[0].set_title("Original (Blurry)")
    axs[0].axis("off")
    axs[1].imshow(cv2.cvtColor(cv2.imread(local_fixed), cv2.COLOR_BGR2RGB))
    axs[1].set_title("AI Restored (Sharp)")
    axs[1].axis("off")
    plt.show()

    # 4. Upload the fixed version
    fixed_name = image_name.rsplit('.', 1)[0] + "_fixed." + image_name.rsplit('.', 1)[1]
    destination_blob_name = f"{folder}/{fixed_name}"
    blob = bucket.blob(destination_blob_name)
    blob.upload_from_filename(local_fixed)
    print(f"Uploaded fixed photo as: {fixed_name}")

    # Cleanup
    os.remove(local_blurry)
    os.remove(local_fixed)

    return fixed_name


if __name__ == "__main__":
    # Example usage - edit these values
    BUCKET_NAME = "mypodcast-studio-assets"
    PROJECT_PREFIX = "mypodcast"

    # Restore Character A
    restore_face(BUCKET_NAME, PROJECT_PREFIX, character="A", image_name="Me.png")
