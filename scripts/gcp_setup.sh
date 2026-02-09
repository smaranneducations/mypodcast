#!/bin/bash
# ============================================================
# MYPODCAST: GCP INFRASTRUCTURE SETUP
# ============================================================
# Approach: Unreal Engine 5 + MetaHuman + Blender + Audio2Face
#
# This script sets up the full Google Cloud infrastructure:
#   1. Finds your GCP Project ID from project name
#   2. Enables required APIs
#   3. Creates a Cloud Storage bucket with project folder hierarchy
#   4. Launches a Vertex AI Workbench instance with GPU
#
# USAGE:
#   1. Open Google Cloud Shell (terminal icon in GCP Console)
#   2. Upload this file or paste contents into: nano setup.sh
#   3. Run: bash setup.sh
#   4. Follow the prompts
#
# GPU OPTIONS:
#   - Phase 1 (setup): a2-highgpu-1g with NVIDIA_A100 (powerful)
#   - Phase 2 (render): g2-standard-8 with NVIDIA_L4 (cheaper)
#   Change the MACHINE_TYPE and GPU_TYPE below as needed.
# ============================================================

# --- CONFIGURATION (change these for Phase 1 vs Phase 2) ---
MACHINE_TYPE="g2-standard-8"       # Phase 2: g2-standard-8 | Phase 1: a2-highgpu-1g
GPU_TYPE="NVIDIA_L4"               # Phase 2: NVIDIA_L4    | Phase 1: NVIDIA_A100
BOOT_DISK_SIZE=200                 # GB (UE5 needs more space)
DATA_DISK_SIZE=500                 # GB (project files, renders, assets)

# --- COLOR DEFINITIONS ---
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}----------------------------------------------------"
echo "MYPODCAST: GCP INFRASTRUCTURE SETUP"
echo "Approach: UE5 + MetaHuman + Blender + Audio2Face"
echo "----------------------------------------------------${NC}"

# 1. CONFIGURATION - Find Project ID from Name
while true; do
    read -p "Enter your Google Cloud Project NAME: " INPUT_PROJECT_NAME
    echo "Searching for Project ID..."
    FOUND_PROJECT_ID=$(gcloud projects list --filter="name='$INPUT_PROJECT_NAME'" --format="value(projectId)" --limit=1)

    if [ -z "$FOUND_PROJECT_ID" ]; then
        echo -e "${RED}Error: Could not find project '$INPUT_PROJECT_NAME'. Try again.${NC}"
    else
        echo -e "${GREEN}Found Project ID: $FOUND_PROJECT_ID${NC}"
        gcloud config set project $FOUND_PROJECT_ID
        export PROJECT_ID=$FOUND_PROJECT_ID
        break
    fi
done

read -p "Enter a unique PREFIX for this project (e.g., 'mypodcast'): " PROJECT_PREFIX

# 2. ENABLE APIS (Idempotent - safe to re-run)
echo "Enabling required APIs..."
gcloud services enable compute.googleapis.com notebooks.googleapis.com storage.googleapis.com iap.googleapis.com

# 3. CREATE BUCKET (With Existence Check)
BUCKET_NAME="${PROJECT_PREFIX}-studio-assets"

if gcloud storage buckets describe gs://$BUCKET_NAME > /dev/null 2>&1; then
    echo -e "${YELLOW}Bucket 'gs://$BUCKET_NAME' already exists. Skipping.${NC}"
else
    echo -e "${CYAN}Creating Bucket: gs://$BUCKET_NAME${NC}"
    if gcloud storage buckets create gs://$BUCKET_NAME --location=us-central1; then
        echo -e "${GREEN}Bucket Created.${NC}"
    else
        echo -e "${RED}Failed to create bucket. Name might be taken globally.${NC}"
        exit 1
    fi
fi

# 4. CREATE FOLDER STRUCTURE (With Existence Check)
echo "Checking Project Folder Hierarchy..."

create_folder_if_missing() {
    folder_name=$1
    if gcloud storage ls gs://$BUCKET_NAME/$folder_name/.keep > /dev/null 2>&1; then
        echo -e "  ${YELLOW}Exists: $folder_name${NC}"
    else
        touch .keep
        gcloud storage cp .keep gs://$BUCKET_NAME/$folder_name/.keep > /dev/null 2>&1
        rm .keep
        echo -e "  ${GREEN}Created: $folder_name${NC}"
    fi
}

# --- CHARACTERS (MetaHuman assets) ---
create_folder_if_missing "${PROJECT_PREFIX}_00_characters"

# --- SCENE ASSETS (Blender studio, props, lighting) ---
create_folder_if_missing "${PROJECT_PREFIX}_01_scene_assets"

# --- AUDIO (ElevenLabs voice tracks per episode) ---
create_folder_if_missing "${PROJECT_PREFIX}_02_audio_input"

# --- ANIMATIONS (body animation clips, gesture library) ---
create_folder_if_missing "${PROJECT_PREFIX}_03_animations"

# --- UNREAL PROJECT (UE5 project backup) ---
create_folder_if_missing "${PROJECT_PREFIX}_04_unreal_project"

# --- RENDERED OUTPUT (final MP4s) ---
create_folder_if_missing "${PROJECT_PREFIX}_05_rendered_output"

# --- TEMP WORKSPACE (working files during render) ---
create_folder_if_missing "${PROJECT_PREFIX}_06_temp_workspace"

# 5. LAUNCH GPU INSTANCE (Vertex AI Workbench)
echo -e "${CYAN}----------------------------------------------------"
echo "CHECKING WORKSTATION STATUS"
echo "----------------------------------------------------${NC}"

INSTANCE_NAME="${PROJECT_PREFIX}-workstation"
ZONE="us-central1-a"

if gcloud workbench instances describe $INSTANCE_NAME --location=$ZONE > /dev/null 2>&1; then
    echo -e "${YELLOW}Instance '$INSTANCE_NAME' already exists. Skipping.${NC}"
else
    echo -e "${CYAN}Creating Vertex AI Workbench ($GPU_TYPE on $MACHINE_TYPE)...${NC}"
    echo "This may take 5-10 minutes. Please wait..."

    gcloud workbench instances create $INSTANCE_NAME \
        --project=$PROJECT_ID \
        --location=$ZONE \
        --machine-type=$MACHINE_TYPE \
        --accelerator-type=$GPU_TYPE \
        --accelerator-core-count=1 \
        --boot-disk-type=PD_SSD \
        --boot-disk-size=$BOOT_DISK_SIZE \
        --data-disk-type=PD_SSD \
        --data-disk-size=$DATA_DISK_SIZE \
        --metadata=idle-timeout-seconds=3600,install-nvidia-driver=True

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Instance Created Successfully!${NC}"
    else
        echo -e "${RED}Instance creation failed. Check GPU quota or errors above.${NC}"
        echo -e "${RED}If QUOTA error: Go to IAM > Quotas > search 'GPUS_ALL_REGIONS' > Request increase${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}----------------------------------------------------"
echo "SETUP COMPLETE!"
echo "----------------------------------------------------${NC}"
echo ""
echo "NEXT STEPS:"
echo "1. Go to Vertex AI -> Workbench"
echo "2. Click 'OPEN JUPYTERLAB' next to $INSTANCE_NAME"
echo "3. Set up Remote Desktop (Parsec / Chrome Remote Desktop) for GUI access"
echo "4. Install: Unreal Engine 5, Blender, NVIDIA Audio2Face"
echo "5. Create MetaHuman characters at: metahuman.unrealengine.com"
echo "6. Your storage bucket: gs://$BUCKET_NAME"
echo ""
echo "GPU Config: $GPU_TYPE on $MACHINE_TYPE"
echo "To switch GPU (Phase 1 ↔ Phase 2), edit MACHINE_TYPE and GPU_TYPE at top of this script."
