"""Export only numbers. Pin the release public key separately from model files."""

import hashlib
import json
from pathlib import Path

import numpy as np
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from .features import WIDTH


def canonical(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def design(matrix, version):
    z = np.asarray(matrix, float)[:, : WIDTH[version]].copy()
    if version == "v1":
        # Encode missing deviation as a neutral input alongside the explicit thin flag.
        z[:, 1] = np.clip(z[:, 1], 0, 18)
        z[:, 2] = np.clip(z[:, 2], -6, 15)
        z[:, 7] = np.minimum(z[:, 7], 60)
        z[:, 10] = np.log1p(z[:, 10])
        return np.nan_to_num(z)
    return z


def fit(matrix, labels, version):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression

    X = design(matrix, version)
    if version == "v1":
        lr = LogisticRegression(max_iter=1500, tol=1e-8, random_state=42).fit(X, labels)
        result = dict(
            version=version, base=float(lr.intercept_[0]), coef=lr.coef_[0].tolist()
        )
        native = lr
    else:
        gb = HistGradientBoostingClassifier(
            max_iter=80,
            max_leaf_nodes=12,
            min_samples_leaf=35,
            learning_rate=0.075,
            l2_regularization=2,
            early_stopping=False,
            random_state=42,
        ).fit(X, labels)
        trees = []
        for stage in gb._predictors:
            trees.append(
                [
                    [
                        int(n["feature_idx"]),
                        float(n["num_threshold"]),
                        int(n["missing_go_to_left"]),
                        int(n["left"]),
                        int(n["right"]),
                        float(n["value"]),
                        int(n["is_leaf"]),
                    ]
                    for n in stage[0].nodes
                ]
            )
        result = dict(
            version=version, base=float(gb._baseline_prediction[0, 0]), trees=trees
        )
        native = gb
    np.testing.assert_allclose(
        predict(result, matrix[:3000]), native.predict_proba(X[:3000])[:, 1], atol=1e-10
    )
    return result


def predict(model, matrix):
    X = design(matrix, model["version"])
    value = np.full(len(X), model["base"], float)
    if "coef" in model:
        value += X @ model["coef"]
    else:
        for tree in model["trees"]:
            pending = [(0, np.arange(len(X)))]
            while pending:
                node, ids = pending.pop()
                f, t, missing, left, right, weight, leaf = tree[node]
                if leaf:
                    value[ids] += weight
                else:
                    col = X[ids, f]
                    mask = (col <= t) | (np.isnan(col) & bool(missing))
                    if mask.any():
                        pending.append((left, ids[mask]))
                    if not mask.all():
                        pending.append((right, ids[~mask]))
    return 1 / (1 + np.exp(-np.clip(value, -700, 700)))


def sign(models, directory: Path):
    key = Ed25519PrivateKey.generate()
    for name, m in models.items():
        raw = canonical(m)
        (directory / f"{name}.json").write_bytes(
            canonical(
                dict(
                    model=m,
                    sha256=hashlib.sha256(raw).hexdigest(),
                    signature=key.sign(raw).hex(),
                )
            )
        )
    (directory / "release.pub").write_text(key.public_key().public_bytes_raw().hex())


def load(directory: Path, version):
    if version not in WIDTH:
        raise ValueError("Unknown release")
    wrapper = json.loads((directory / f"{version}.json").read_bytes())
    model = wrapper["model"]
    raw = canonical(model)
    if (
        model["version"] != version
        or hashlib.sha256(raw).hexdigest() != wrapper["sha256"]
    ):
        raise ValueError("Invalid model digest")
    Ed25519PublicKey.from_public_bytes(
        bytes.fromhex((directory / "release.pub").read_text())
    ).verify(bytes.fromhex(wrapper["signature"]), raw)
    return model
