"""
============================================================
FACE SORTER: Separates mixed faces into identity clusters
============================================================
After extracting frames from a video, all faces end up in one folder.
This script uses face_recognition + DBSCAN clustering to automatically
separate them into Person_0, Person_1, etc.

This is the "WHO IS WHAT" step that maps characters to bodies.

USAGE:
  python sort_faces.py --input workspace/aligned_faces --output workspace/sorted

PREREQUISITES:
  pip install face_recognition scikit-learn
============================================================
"""

import face_recognition
import os
import shutil
from sklearn.cluster import DBSCAN
import numpy as np
import argparse


def sort_faces(input_folder, output_base):
    """
    Scans face images, generates encodings, clusters by identity,
    and moves files into separate Person_X folders.
    """
    # 1. LOAD FACES
    print(f"Reading faces from {input_folder}...")
    image_files = [f for f in os.listdir(input_folder) if f.lower().endswith(('.jpg', '.png', '.jpeg'))]
    encodings = []
    valid_files = []

    print(f"Found {len(image_files)} images. Generating face encodings...")

    for i, filename in enumerate(image_files):
        if i % 100 == 0:
            print(f"  Processing {i}/{len(image_files)}...")

        img_path = os.path.join(input_folder, filename)
        image = face_recognition.load_image_file(img_path)

        # Get the 128-d face encoding
        face_enc = face_recognition.face_encodings(image)

        if len(face_enc) > 0:
            encodings.append(face_enc[0])
            valid_files.append(filename)

    if len(encodings) == 0:
        print("ERROR: No faces found in any images!")
        return

    # 2. CLUSTER FACES (Find patterns)
    print("Clustering faces into identities...")
    clt = DBSCAN(metric="euclidean", n_jobs=-1, eps=0.5, min_samples=5)
    clt.fit(encodings)

    # 3. MOVE FILES
    labels = clt.labels_
    labelIDs = np.unique(labels)
    print(f"Found {len(labelIDs)} unique identities!")

    for labelID in labelIDs:
        # Create a folder for this person
        if labelID == -1:
            dir_name = os.path.join(output_base, "Unknown_Trash")
        else:
            dir_name = os.path.join(output_base, f"Person_{labelID}")

        os.makedirs(dir_name, exist_ok=True)

        # Find all images belonging to this person
        idxs = np.where(labels == labelID)[0]

        print(f"  Moving {len(idxs)} images to {dir_name}...")

        for idx in idxs:
            filename = valid_files[idx]
            src = os.path.join(input_folder, filename)
            dst = os.path.join(dir_name, filename)
            shutil.copy(src, dst)

    print("Sorting Complete!")
    print(f"Check the folders inside: {output_base}")
    print("Person_0 and Person_1 are your two characters.")
    print("Unknown_Trash contains blurry/unrecognizable faces.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sort mixed face images into identity clusters")
    parser.add_argument("--input", required=True, help="Folder with mixed face images")
    parser.add_argument("--output", required=True, help="Output folder for sorted identities")
    args = parser.parse_args()

    sort_faces(args.input, args.output)
