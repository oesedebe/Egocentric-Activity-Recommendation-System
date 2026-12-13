
from pathlib import Path

import numpy as np
import pandas as pd


def load_bpr_model(models_dir):
    """Load the selected trained BPR model and ID mappings."""

    models_dir = Path(models_dir)
    model_path = models_dir / "bpr_60_20_20_64_factors_reg_0.001.npz"

    with np.load(model_path, allow_pickle=True) as model:
        user_factors = model["user_factors"]
        item_factors = model["item_factors"]

    user_ids = np.load(
        models_dir / "bpr_60_20_20_user_ids.npy",
        allow_pickle=True
    )

    activity_ids = np.load(
        models_dir / "bpr_60_20_20_activity_ids.npy",
        allow_pickle=True
    )

    return user_factors, item_factors, user_ids, activity_ids


def generate_bpr_scores(
    user_id,
    user_factors,
    item_factors,
    user_ids,
    activity_ids
):
    """Generate raw BPR preference scores for an existing user."""

    user_indices = np.where(user_ids == str(user_id))[0]

    if len(user_indices) == 0:
        raise ValueError("User not found in the trained BPR model.")

    user_index = user_indices[0]
    scores = item_factors @ user_factors[user_index]

    return pd.DataFrame({
        "gmap_id": activity_ids,
        "bpr_score": scores
    })


def normalize_bpr_scores(candidates):
    """Apply min-max normalization to a single user's candidates."""

    result = candidates.copy()

    if result.empty:
        result["bpr_normalized"] = pd.Series(dtype=float)
        return result

    minimum = result["bpr_score"].min()
    maximum = result["bpr_score"].max()

    if maximum == minimum:
        result["bpr_normalized"] = 0.5
    else:
        result["bpr_normalized"] = (
            (result["bpr_score"] - minimum)
            / (maximum - minimum)
        )

    return result
