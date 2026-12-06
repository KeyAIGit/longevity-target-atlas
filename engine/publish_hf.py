"""Publish a release to Hugging Face: the two datasets, public (and the atlas Space with HF_PUBLISH_SPACE=1).

Usage: HF_TOKEN=... python engine/publish_hf.py [DIST_DIR] [TAG]
Needs a Hugging Face token with write access to the owner's repositories.
"""
import os, sys, pathlib
from huggingface_hub import HfApi

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
TAG = sys.argv[2] if len(sys.argv) > 2 else "release"
OWNER = os.environ.get("HF_OWNER", "Bekzod25")

api = HfApi(token=os.environ["HF_TOKEN"])
print("publishing as", api.whoami()["name"])


def make_public(repo_id, repo_type):
    try:
        api.update_repo_settings(repo_id, repo_type=repo_type, visibility="public")
    except TypeError:  # older huggingface_hub
        api.update_repo_settings(repo_id, repo_type=repo_type, private=False)


for name, folder in (("longevity-target-atlas-data", DIST / "hf-data"),
                     ("longevity-target-atlas-dossiers", DIST / "hf-dossiers")):
    repo = f"{OWNER}/{name}"
    if not api.repo_exists(repo, repo_type="dataset"):
        api.create_repo(repo, repo_type="dataset", private=True)  # made public after the upload
    # delete_patterns removes files a release no longer ships (kept: .gitattributes)
    api.upload_folder(repo_id=repo, repo_type="dataset", folder_path=folder, delete_patterns="*",
                      commit_message=f"Release {TAG}")
    make_public(repo, "dataset")
    print("published", f"https://huggingface.co/datasets/{repo}")

# The Gradio Space needs a PRO account (or paid hardware) to run; publish it only when asked.
if os.environ.get("HF_PUBLISH_SPACE") == "1":
    space = f"{OWNER}/longevity-target-atlas"
    if not api.repo_exists(space, repo_type="space"):
        api.create_repo(space, repo_type="space", space_sdk="gradio", private=True)
    api.upload_folder(repo_id=space, repo_type="space", folder_path=ROOT / "space", delete_patterns="*",
                      commit_message=f"Release {TAG}")
    make_public(space, "space")
    print("published", f"https://huggingface.co/spaces/{space}")
