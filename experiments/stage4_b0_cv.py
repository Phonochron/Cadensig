"""Repeat the frozen B0 method on new subject-disjoint folds."""

import ast
import hashlib
import io
import json
import os
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
import nbformat
import numpy as np
import pandas as pd
import sklearn
import torch
import yaml
from scipy.special import ndtri
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.nn import functional as F

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "configs/stage4_b0_cv.json"
BASELINE = "notebooks/02_baseline_model.ipynb"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_hash(path):
    return sha(path.read_bytes().replace(b"\r\n", b"\n"))


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def baseline_definitions(model_config, training, device):
    # R4 uses the same AST allowlist pattern. Skip all top-level notebook cells.
    names = {
        "SiameseMLP",
        "observation_grid",
        "sample_pairs",
        "check_pairs",
        "run_epoch",
        "check_embeddings",
        "cosine_scores",
        "embed",
        "choose_operating_point",
    }
    notebook = nbformat.read(ROOT / BASELINE, as_version=4)
    selected = [
        node
        for cell in notebook.cells
        if cell.cell_type == "code"
        for node in ast.parse(cell.source).body
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names
    ]
    if len(selected) != len(names) or {node.name for node in selected} != names:
        raise ValueError("Frozen B0 definitions are incomplete.")
    namespace = dict(
        globals(),
        model_config=model_config,
        batch_size=training["batch_size"],
        device=device,
    )
    exec(
        compile(ast.Module(body=selected, type_ignores=[]), BASELINE, "exec"), namespace
    )
    return namespace


def folds(plan, subjects):
    seeds = plan["training_seeds"]
    if len(plan["repeats"]) < 2 or len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError(
            "Need independent repeat assignments and unique training seeds."
        )
    repeat_seeds = [repeat["split_seed"] for repeat in plan["repeats"]]
    if len(set(repeat_seeds)) != len(repeat_seeds):
        raise ValueError("Duplicate split seeds.")
    for repeat in plan["repeats"]:
        groups = repeat["test_folds"]
        ordered = [subject for group in groups for subject in group]
        if (
            len(groups) != 5
            or len(ordered) != len(subjects)
            or set(ordered) != subjects
        ):
            raise ValueError("Each repeat must hold out every subject exactly once.")
        for index, test_ids in enumerate(groups):
            validation_ids = groups[(index + 1) % len(groups)]
            train_ids = sorted(subjects - set(test_ids) - set(validation_ids))
            if min(len(train_ids), len(validation_ids), len(test_ids)) < 2:
                raise ValueError(
                    "Every partition needs genuine and impostor comparisons."
                )
            yield repeat["split_seed"], index + 1, train_ids, validation_ids, test_ids


def validation_threshold(labels, scores, target_far):
    """Maximize validation TPR under the FAR cap. Favor the higher threshold on ties."""
    far, tpr, thresholds = roc_curve(labels, scores, drop_intermediate=False)
    feasible = np.flatnonzero(far <= target_far)
    index = feasible[np.argmax(tpr[feasible])]
    threshold = thresholds[index]
    if not np.isfinite(threshold):
        threshold = np.nextafter(scores.max(), np.inf)
    return float(threshold)


def rates(labels, scores, threshold):
    accepted = scores >= threshold
    false_accepts = int(accepted[~labels].sum())
    false_rejects = int((~accepted[labels]).sum())
    return {
        "far": false_accepts / int((~labels).sum()),
        "frr": false_rejects / int(labels.sum()),
        "false_accepts": false_accepts,
        "false_rejects": false_rejects,
    }


@torch.inference_mode()
def score_partition(runner, model, rows, grid, plan):
    embeddings = runner["embed"](model, rows)
    early = np.asarray(plan["enrollment_sessions"]) - 1
    late = np.asarray(plan["verification_sessions"]) - 1
    enrollment = torch.as_tensor(grid[:, early, :], device=rows.device)
    probes = torch.as_tensor(grid[:, late, :], device=rows.device)
    means = torch.stack([embeddings[rows.flatten()].mean(dim=0) for rows in enrollment])
    if (torch.linalg.vector_norm(means, dim=1) < 1e-8).any():
        raise ValueError("Enrollment mean is too close to zero.")
    references = F.normalize(means, dim=1)
    labels = np.repeat(np.eye(len(grid), dtype=bool), 200, axis=0).ravel()
    scores = runner["cosine_scores"](
        embeddings[probes.reshape(-1)] @ references.T
    ).ravel()
    if len(scores) != len(labels):
        raise ValueError("Unexpected verification trial count.")
    return labels, scores


def train_fold(data, features, partition_ids, seed, plan, experiments, runner):
    train_ids, validation_ids, test_ids = partition_ids
    partition_sets = [set(ids) for ids in partition_ids]
    if any(
        left & right
        for i, left in enumerate(partition_sets)
        for right in partition_sets[i + 1 :]
    ):
        raise ValueError("Subject leakage across partitions.")
    training = experiments["shared"]["training"]
    sampling = experiments["shared"]["pair_sampling"]
    device = runner["device"]
    model_config = experiments["shared"]["model"]
    baseline = experiments["experiments"]["B0"]

    def frame(ids):
        return data[data["subject"].isin(ids)].reset_index(drop=True)

    train = frame(train_ids)
    validation = frame(validation_ids)
    scaler = StandardScaler().fit(train[features].to_numpy())
    if scaler.n_samples_seen_ != 400 * len(train_ids):
        raise ValueError("Unexpected training-only scaler fit population.")

    def inputs(frame):
        return (
            torch.from_numpy(
                scaler.transform(frame[features].to_numpy()).astype(np.float32)
            ).to(device),
            runner["observation_grid"](frame),
        )

    train_x, train_grid = inputs(train)
    validation_x, validation_grid = inputs(validation)
    torch.manual_seed(seed)
    model = runner["SiameseMLP"](model_config, baseline["dropout"]).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=training["learning_rate"],
        weight_decay=training["weight_decay"],
    )
    criterion = nn.CosineEmbeddingLoss(margin=experiments["shared"]["loss"]["margin"])
    runner.update(
        model=model, optimizer=optimizer, criterion=criterion, train_x=train_x
    )
    pairs_per_epoch = (
        sampling["positive_pairs_per_epoch"],
        sampling["negative_pairs_per_epoch"],
    )
    best_auc, best_epoch, weights = -np.inf, 0, None
    history = []
    for epoch in range(1, training["max_epochs"] + 1):
        pairs = runner["sample_pairs"](
            train_grid, np.random.default_rng([seed, epoch]), pairs_per_epoch
        )
        runner["check_pairs"](pairs, train, pairs_per_epoch, set(train_ids))
        loss = runner["run_epoch"](pairs)
        labels, scores = score_partition(
            runner, model, validation_x, validation_grid, plan
        )
        auc = float(roc_auc_score(labels, scores))
        history.append({"epoch": epoch, "train_loss": loss, "validation_roc_auc": auc})
        if auc > best_auc:
            best_auc, best_epoch = auc, epoch
            weights = {
                name: value.detach().cpu().clone()
                for name, value in model.state_dict().items()
            }
        if epoch - best_epoch >= training["early_stopping_patience"]:
            break
    model.load_state_dict(weights, strict=True)
    val_labels, val_scores = score_partition(
        runner, model, validation_x, validation_grid, plan
    )
    if not np.isclose(
        roc_auc_score(val_labels, val_scores), best_auc, atol=1e-12, rtol=0
    ):
        raise ValueError(
            "Reloaded checkpoint differs from the selected validation epoch."
        )
    thresholds = {
        "balanced": runner["choose_operating_point"](val_labels, val_scores)[
            "threshold"
        ]
    }
    for target in plan["target_far"]:
        thresholds[f"far_{round(target * 100)}pct"] = validation_threshold(
            val_labels, val_scores, target
        )

    # Only construct and score the outer test tensors after freezing validation thresholds.
    test_x, test_grid = inputs(frame(test_ids))
    test_labels, test_scores = score_partition(runner, model, test_x, test_grid, plan)
    points = {
        name: {
            "threshold": threshold,
            "validation": rates(val_labels, val_scores, threshold),
            "test": rates(test_labels, test_scores, threshold),
        }
        for name, threshold in thresholds.items()
    }
    result = {
        "best_epoch": best_epoch,
        "epochs": len(history),
        "validation_roc_auc": best_auc,
        "test_roc_auc": float(roc_auc_score(test_labels, test_scores)),
        "genuine_trials": int(test_labels.sum()),
        "impostor_trials": int((~test_labels).sum()),
        "scaler_train_rows": int(scaler.n_samples_seen_),
        "operating_points": points,
    }
    scaler_data = {
        "feature_names": features,
        "mean": scaler.mean_.tolist(),
        "variance": scaler.var_.tolist(),
        "scale": scaler.scale_.tolist(),
        "training_rows": int(scaler.n_samples_seen_),
    }
    trials = dict(
        validation_labels=val_labels,
        validation_scores=val_scores,
        test_labels=test_labels,
        test_scores=test_scores,
    )
    return result, history, weights, scaler_data, trials


def summarize(output, results):
    rows = []
    for result in results:
        for name, op in result["operating_points"].items():
            rows.append(
                {
                    "run": result["run"],
                    "split_seed": result["split_seed"],
                    "fold": result["fold"],
                    "training_seed": result["training_seed"],
                    "point": name,
                    "test_roc_auc": result["test_roc_auc"],
                    "threshold": op["threshold"],
                    "validation_far": op["validation"]["far"],
                    "validation_frr": op["validation"]["frr"],
                    "test_far": op["test"]["far"],
                    "test_frr": op["test"]["frr"],
                    "test_genuine_trials": result["genuine_trials"],
                    "test_impostor_trials": result["impostor_trials"],
                }
            )
    frame = pd.DataFrame(rows)
    frame.to_csv(output / "operating_points.csv", index=False)
    measures = ["test_roc_auc", "validation_far", "test_far", "test_frr"]
    statistics = frame.groupby("point")[measures].agg(["mean", "std", "min", "max"])
    statistics.to_csv(output / "summary.csv")

    fig, ax = plt.subplots(figsize=(7, 5), layout="constrained")
    # Clip exact 0 and 1 at half the smallest observable error step for display only.
    edge = 0.5 / max(r["impostor_trials"] for r in results)

    def probit(rates):
        return ndtri(np.clip(rates, edge, 1 - edge))

    rendered_seeds = set()
    for result in results:
        seed = result["training_seed"]
        with np.load(
            output / result["run"] / "scores.npz", allow_pickle=False
        ) as scores:
            far, tpr, _ = roc_curve(scores["test_labels"], scores["test_scores"])
        color = f"C{sorted(frame.training_seed.unique()).index(seed)}"
        label = f"Training seed {seed}" if seed not in rendered_seeds else None
        ax.plot(
            probit(far),
            probit(1 - tpr),
            color=color,
            alpha=0.35,
            linewidth=1,
            label=label,
        )
        rendered_seeds.add(seed)
    ticks = [0.001, 0.01, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8]
    labels = [f"{tick * 100:g}%" for tick in ticks]
    ax.set_xticks(probit(ticks), labels)
    ax.set_yticks(probit(ticks), labels)
    ax.set(
        xlim=probit([0.0008, 0.85]),
        ylim=probit([0.0008, 0.85]),
        xlabel="False acceptance rate",
        ylabel="False rejection rate",
        title="B0 outer-test DET curves by fold and training seed",
    )
    ax.grid(alpha=0.25)
    ax.legend()
    fig.savefig(output / "det.png", dpi=160)
    plt.close(fig)
    print(statistics.to_string())


def main():
    plan = read_json(PLAN)
    for name, expected in plan["sources"].items():
        if source_hash(ROOT / name) != expected:
            raise ValueError(f"Research source changed since planning: {name}")
    if (plan["enrollment_sessions"], plan["verification_sessions"]) != (
        [1, 2, 3, 4],
        [5, 6, 7, 8],
    ):
        raise ValueError("Unexpected study session policy.")
    experiments = yaml.safe_load((ROOT / "configs/experiments.yaml").read_bytes())
    project = yaml.safe_load((ROOT / "configs/project.yaml").read_bytes())
    raw = (ROOT / project["dataset"]["path"]).read_bytes()
    if sha(raw) != plan["dataset_sha256"]:
        raise ValueError("Dataset fails the frozen content hash.")
    data = pd.read_csv(io.BytesIO(raw))
    lock = read_json(ROOT / "configs/evaluation_lock.json")
    features = lock["feature_names"]
    metadata = ["subject", "sessionIndex", "rep"]
    if (
        list(data.columns) != metadata + features
        or not np.isfinite(data[features].to_numpy()).all()
    ):
        raise ValueError("Mismatch in feature order or non-finite values.")
    subjects = set(data["subject"])
    if len(subjects) != 51 or len(data) != 20_400 or data.duplicated(metadata).any():
        raise ValueError("Unexpected benchmark subject or observation count.")
    expected = pd.MultiIndex.from_product([sorted(subjects), range(1, 9), range(1, 51)])
    if not pd.MultiIndex.from_frame(data[metadata].sort_values(metadata)).equals(
        expected
    ):
        raise ValueError("Incomplete CMU subject/session/repetition grid.")
    combinations = list(folds(plan, subjects))

    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(min(torch.get_num_threads(), 4))
    runner = baseline_definitions(
        experiments["shared"]["model"], experiments["shared"]["training"], device
    )
    output = ROOT / project["paths"]["metrics"] / plan["study"]
    output.mkdir(parents=True, exist_ok=True)
    info = {
        "plan_sha256": source_hash(PLAN),
        "runner_sha256": source_hash(Path(__file__)),
        "dataset_sha256": plan["dataset_sha256"],
        "python": platform.python_version(),
        "torch": str(torch.__version__),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "device": str(device),
        "cuda": torch.version.cuda,
        "hardware": torch.cuda.get_device_name(device)
        if device.type == "cuda"
        else platform.processor(),
        "threads": torch.get_num_threads(),
        "cublas_workspace_config": os.environ["CUBLAS_WORKSPACE_CONFIG"],
    }
    provenance = output / "study.json"
    if provenance.exists() and read_json(provenance) != info:
        raise ValueError(
            "Existing study has different provenance. Use a separate study ID."
        )
    write_json(provenance, info)
    print("Device:", info["device"], info["hardware"], flush=True)
    results = []
    for split_seed, fold, train, validation, test in combinations:
        for seed in plan["training_seeds"]:
            run = f"split{split_seed}_fold{fold}_seed{seed}"
            destination = output / run
            if destination.exists():
                result = read_json(destination / "result.json")
                if (destination / "scores.npz").is_file() and result["run"] == run:
                    results.append(result)
                    print("Reused", run, flush=True)
                    continue
                raise ValueError(f"Incomplete prior run {run}.")
            result, history, weights, scaler, scores = train_fold(
                data,
                features,
                (train, validation, test),
                seed,
                plan,
                experiments,
                runner,
            )
            result.update(
                run=run,
                split_seed=split_seed,
                fold=fold,
                training_seed=seed,
                subjects={"train": train, "validation": validation, "test": test},
            )
            with TemporaryDirectory(dir=output) as scratch:
                stage = Path(scratch) / run
                stage.mkdir()
                write_json(stage / "result.json", result)
                write_json(stage / "scaler.json", scaler)
                pd.DataFrame(history).to_csv(stage / "history.csv", index=False)
                torch.save(weights, stage / "checkpoint.pt")
                np.savez_compressed(stage / "scores.npz", **scores)
                stage.rename(destination)
            results.append(result)
            print(
                f"{run}: epoch {result['best_epoch']}/{result['epochs']} | test AUC {result['test_roc_auc']:.5f}",
                flush=True,
            )
    summarize(output, results)
    print(f"Completed {len(results)} runs. Local results: {output}", flush=True)


if __name__ == "__main__":
    main()
