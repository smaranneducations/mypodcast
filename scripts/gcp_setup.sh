#!/bin/bash
# ============================================================
# DEEPFAKE STUDIO: COMPLETE GCP PROJECT SETUP
# ============================================================
# This script sets up the full Google Cloud infrastructure:
#   1. Finds your GCP Project ID from project name
#   2. Enables required APIs
#   3. Creates a Cloud Storage bucket with project folder hierarchy
#   4. Launches a Vertex AI Workbench instance with NVIDIA L4 GPU
#
# USAGE:
#   1. Open Google Cloud Shell (terminal icon in GCP Console)
#   2. Upload this file or paste contents into: nano setup.sh
#   3. Run: bash setup.sh
#   4. Follow the prompts
# ============================================================

# --- COLOR DEFINITIONS ---
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}----------------------------------------------------"
echo "DEEPFAKE STUDIO: COMPLETE PROJECT SETUP"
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
echo "Enabling Compute & AI APIs..."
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

# --- INPUTS (Seed Photos) ---
create_folder_if_missing "${PROJECT_PREFIX}_00_seed_face_char_A"
create_folder_if_missing "${PROJECT_PREFIX}_00_seed_face_char_B"

# --- DATASETS (Generated Images) ---
create_folder_if_missing "${PROJECT_PREFIX}_01_input_faces_char_A"
create_folder_if_missing "${PROJECT_PREFIX}_02_input_faces_char_B"

# --- MODELS ---
create_folder_if_missing "${PROJECT_PREFIX}_03_models_pretrained"
create_folder_if_missing "${PROJECT_PREFIX}_04_models_master"

# --- DRIVERS (Video/Audio) ---
create_folder_if_missing "${PROJECT_PREFIX}_05_driver_clips"
create_folder_if_missing "${PROJECT_PREFIX}_06_driver_audio"

# --- OUTPUTS ---
create_folder_if_missing "${PROJECT_PREFIX}_07_temp_workspace"
create_folder_if_missing "${PROJECT_PREFIX}_08_final_output"

# 5. LAUNCH GPU INSTANCE (Vertex AI Workbench - New API)
echo -e "${CYAN}----------------------------------------------------"
echo "CHECKING WORKSTATION STATUS"
echo "----------------------------------------------------${NC}"

INSTANCE_NAME="${PROJECT_PREFIX}-workstation"
ZONE="us-central1-a"

if gcloud workbench instances describe $INSTANCE_NAME --location=$ZONE > /dev/null 2>&1; then
    echo -e "${YELLOW}Instance '$INSTANCE_NAME' already exists. Skipping.${NC}"
else
    echo -e "${CYAN}Creating Vertex AI Workbench (NVIDIA L4)...${NC}"
    echo "This may take 5-10 minutes. Please wait..."

    # NOTE: Boot disk must be >= 150GB for the PyTorch image
    gcloud workbench instances create $INSTANCE_NAME \
        --project=$PROJECT_ID \
        --location=$ZONE \
        --machine-type=g2-standard-4 \
        --accelerator-type=NVIDIA_L4 \
        --accelerator-core-count=1 \
        --boot-disk-type=PD_SSD \
        --boot-disk-size=150 \
        --data-disk-type=PD_SSD \
        --data-disk-size=200 \
        --metadata=idle-timeout-seconds=3600,install-nvidia-driver=True

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Instance Created Successfully!${NC}"
    else
        echo -e "${RED}Instance creation failed. Check GPU quota or errors above.${NC}"
        echo -e "${RED}If QUOTA error: Go to IAM > Quotas > search 'GPUS_ALL_REGIONS' > Request increase to 1${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}----------------------------------------------------"
echo "SETUP COMPLETE!"
echo "----------------------------------------------------${NC}"
echo "1. Go to Vertex AI -> Workbench."
echo "2. Click 'OPEN JUPYTERLAB' next to $INSTANCE_NAME."
echo "3. Upload seed photos to: gs://$BUCKET_NAME/${PROJECT_PREFIX}_00_seed_face_char_A"
echo "4. Your storage bucket: gs://$BUCKET_NAME"
