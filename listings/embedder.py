import numpy as np
import tensorflow as tf
from transformers import CLIPProcessor, TFCLIPModel
from PIL import Image
import requests
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

# Lazy-loaded model and processor
_model = None
_processor = None

def load_model():
    global _model, _processor
    if _model is None:
        logger.info("Loading CLIP model (TF)...")
        model_name = "openai/clip-vit-base-patch32"   # good balance of speed/accuracy
        _model = TFCLIPModel.from_pretrained(model_name)
        _processor = CLIPProcessor.from_pretrained(model_name)
        logger.info("CLIP model loaded.")
    return _model, _processor

def get_image_embedding(image: Image.Image) -> list:
    """Return a list of floats for the image."""
    model, processor = load_model()
    inputs = processor(images=image, return_tensors="tf")
    image_features = _model.get_image_features(**inputs)
    # Normalize (CLIP already normalizes, but we'll ensure unit length)
    vec = image_features.numpy().flatten()
    vec = vec / np.linalg.norm(vec)
    return vec.tolist()

def download_and_embed_image(url: str) -> list | None:
    """Download an image from URL, return its embedding or None on failure."""
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("RGB")
        return get_image_embedding(img)
    except Exception as e:
        logger.error(f"Could not embed {url}: {e}")
        return None

def compute_similarities(query_embedding: list, ad_embeddings: list) -> list[tuple]:
    """
    Given a query embedding (list of floats) and a list of (ad_id, embedding_list) pairs,
    return sorted list of (ad_id, max_similarity) descending.
    Uses numpy for fast dot-product.
    """
    q = np.array(query_embedding)
    results = []
    for ad_id, emb in ad_embeddings:
        if not emb:
            continue
        emb = np.array(emb)
        # cosine similarity = dot product because vectors are normalized
        sim = np.dot(q, emb)
        results.append((ad_id, sim))
    results.sort(key=lambda x: x[1], reverse=True)
    return results