"""Paired B0 ablations on the frozen Tahap 4 assignments."""

import io
import os
import platform
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import torch
import yaml
from sklearn.metrics import roc_auc_score
from torch import nn
from torch.nn import functional as F

from experiments import stage4_b0_cv as cv

PLAN = cv.ROOT / "configs/stage5_b0_study.json"


class ContrastiveLoss(nn.Module):
    """Distance contrastive loss on the same sampled pairs and unit embeddings."""

    def __init__(self, margin):
        super().__init__()
        self.margin = margin

    def forward(self, left, right, labels):
        distance = torch.linalg.vector_norm(left - right, dim=1)
        return torch.where(
            labels == 1,
            distance.square(),
            (self.margin - distance).clamp_min(0).square(),
        ).mean()


def study_inputs(plan):
    fold_plan = cv.read_json(cv.PLAN)
    if cv.source_hash(cv.PLAN) != plan["baseline_plan_sha256"]:
        raise ValueError("Tahap 4 assignment differs from the recorded study.")
    project = yaml.safe_load((cv.ROOT / "configs/project.yaml").read_bytes())
    experiments = yaml.safe_load((cv.ROOT / "configs/experiments.yaml").read_bytes())
    metrics = cv.ROOT / project["paths"]["metrics"]
    baseline = metrics / plan["baseline_study"]
    original = cv.read_json(baseline / "study.json")
    if original["plan_sha256"] != cv.source_hash(cv.PLAN) or original[
        "runner_sha256"
    ] != cv.source_hash(Path(cv.__file__)):
        raise ValueError(
            "Tahap 4 checkpoint provenance differs from the local sources."
        )
    for path, digest in fold_plan["sources"].items():
        if cv.source_hash(cv.ROOT / path) != digest:
            raise ValueError(f"Baseline source changed: {path}")
    source = (cv.ROOT / project["dataset"]["path"]).read_bytes()
    if (
        cv.sha(source) != fold_plan["dataset_sha256"]
        or cv.sha(source) != original["dataset_sha256"]
    ):
        raise ValueError("Dataset differs from Tahap 4.")
    frame = pd.read_csv(io.BytesIO(source))
    features = cv.read_json(cv.ROOT / "configs/evaluation_lock.json")["feature_names"]
    if list(frame) != ["subject", "sessionIndex", "rep", *features]:
        raise ValueError("Unexpected feature order.")
    return frame, features, experiments, fold_plan, baseline, metrics / plan["study"]


def install_loss(runner, margin):
    original = runner["run_epoch"]
    criterion = ContrastiveLoss(margin)

    def run_epoch(pairs):
        runner["criterion"] = criterion
        return original(pairs)

    runner["run_epoch"] = run_epoch


def fitted_variant(
    frame, signed_log, features, ids, seed, fold_plan, config, runner, variant
):
    settings = deepcopy(config)
    if "dropout" in variant:
        settings["experiments"]["B0"]["dropout"] = variant["dropout"]
    for key in ("early_stopping_patience", "weight_decay"):
        if key in variant:
            settings["shared"]["training"][key] = variant[key]
    original_epoch = runner["run_epoch"]
    if "contrastive_margin" in variant:
        install_loss(runner, variant["contrastive_margin"])
    try:
        return cv.train_fold(
            signed_log if "feature_transform" in variant else frame,
            features,
            ids,
            seed,
            fold_plan,
            settings,
            runner,
        )
    finally:
        runner["run_epoch"] = original_epoch


def save_variant(output, run, variant, fit):
    destination = output / "trained" / variant / run
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        result, history, weights, scaler, trials = fit()
        with TemporaryDirectory(dir=destination.parent) as temporary:
            folder = Path(temporary) / run
            folder.mkdir()
            cv.write_json(folder / "result.json", result)
            cv.write_json(folder / "scaler.json", scaler)
            pd.DataFrame(history).to_csv(folder / "history.csv", index=False)
            torch.save(weights, folder / "checkpoint.pt")
            np.savez_compressed(folder / "scores.npz", **trials)
            folder.rename(destination)
        print(variant, run, f"best epoch {result['best_epoch']}", flush=True)
    return read_scores(destination / "scores.npz")


def read_scores(path):
    with np.load(path, allow_pickle=False) as stored:
        return {name: stored[name] for name in stored.files}


def analysis_rows(method, key, draw, scores, fold_plan, pick_balanced):
    val_y, val_s = scores["validation_labels"], scores["validation_scores"]
    test_y, test_s = scores["test_labels"], scores["test_scores"]
    points = [("balanced", pick_balanced(val_y, val_s)["threshold"])]
    for target in fold_plan["target_far"]:
        points.append(
            (
                f"far_{round(100 * target)}pct",
                cv.validation_threshold(val_y, val_s, target),
            )
        )
    test_auc = roc_auc_score(test_y, test_s)
    return [
        {
            "method": method,
            "split_seed": key[0],
            "fold": key[1],
            "training_seed": key[2],
            "draw": draw,
            "point": point,
            "threshold": threshold,
            "test_auc": test_auc,
            **{f"val_{k}": v for k, v in cv.rates(val_y, val_s, threshold).items()},
            **{f"test_{k}": v for k, v in cv.rates(test_y, test_s, threshold).items()},
        }
        for point, threshold in points
    ]


def partition(frame, features, subjects, scaler, runner):
    subset = frame[frame["subject"].isin(subjects)].reset_index(drop=True)
    grid = runner["observation_grid"](subset)
    values = scaler.transform(subset[features].to_numpy()).astype(np.float32)
    tensor = torch.from_numpy(values).to(runner["device"])
    early = tensor[grid[:, :4, :]].flatten(1, 2)
    late = tensor[grid[:, 4:, :]].flatten(1, 2)
    return early, late


def embeddings(model, tensor, runner):
    return runner["embed"](model, tensor.flatten(0, 1)).reshape(*tensor.shape[:2], -1)


def mean_scores(enrollment, probes, cohort=None, min_std=1e-6):
    means = enrollment.mean(dim=1)
    if (torch.linalg.vector_norm(means, dim=1) < 1e-8).any():
        raise ValueError("Enrollment mean is too close to zero.")
    reference = F.normalize(means, dim=1)
    scores = (probes.flatten(0, 1) @ reference.T).clamp(-1, 1)
    if cohort is not None:
        reference_scores = cohort @ reference.T
        std = reference_scores.std(dim=0, correction=0)
        if (std < min_std).any():
            raise ValueError("Z-norm training cohort has near-zero variance.")
        scores = (scores - reference_scores.mean(dim=0)) / std
    return scores.flatten().cpu().numpy().astype(np.float64)


def top_k_scores(enrollment, probes, k):
    flat = probes.flatten(0, 1)
    scores = torch.stack(
        [(flat @ rows.T).topk(k, dim=1).values.mean(dim=1) for rows in enrollment],
        dim=1,
    )
    return scores.clamp(-1, 1).flatten().cpu().numpy().astype(np.float64)


def manhattan_scores(enrollment, probes):
    return (
        -torch.cdist(probes.flatten(0, 1), enrollment.mean(dim=1), p=1)
        .flatten()
        .cpu()
        .numpy()
        .astype(np.float64)
    )


def with_scores(labels, evaluate):
    return {
        **{
            f"{name}_labels": labels[f"{name}_labels"]
            for name in ("validation", "test")
        },
        **{f"{name}_scores": evaluate(name) for name in ("validation", "test")},
    }


def subset(enrollment, size, seed):
    # Nested sample counts share a prefix of the same per-subject permutations.
    rng = np.random.default_rng(seed)
    columns = np.stack(
        [rng.permutation(enrollment.shape[1])[:size] for _ in enrollment]
    )
    return enrollment[np.arange(len(enrollment))[:, None], columns]


@torch.inference_mode()
def inference_variants(
    frame, features, ids, checkpoint_dir, config, runner, plan, baseline
):
    saved = cv.read_json(checkpoint_dir / "scaler.json")
    if (
        saved["feature_names"] != features
        or saved["training_rows"] != len(ids[0]) * 400
    ):
        raise ValueError("Unexpected frozen scaler provenance.")
    scaler = cv.StandardScaler()
    scaler.mean_, scaler.var_, scaler.scale_ = [
        np.asarray(saved[field]) for field in ("mean", "variance", "scale")
    ]
    scaler.n_features_in_ = len(features)
    scaler.n_samples_seen_ = saved["training_rows"]
    model = runner["SiameseMLP"](
        config["shared"]["model"], config["experiments"]["B0"]["dropout"]
    ).to(runner["device"])
    model.load_state_dict(
        torch.load(
            checkpoint_dir / "checkpoint.pt", map_location="cpu", weights_only=True
        )
    )

    raw = {
        role: partition(frame, features, subjects, scaler, runner)
        for role, subjects in zip(("validation", "test"), ids[1:], strict=True)
    }
    encoded = {}
    for role, (enrolled, probes) in raw.items():
        # Match the original batched encoder call to minimize numerical drift.
        combined = torch.cat((enrolled, probes), dim=1)
        all_embeddings = embeddings(model, combined, runner)
        encoded[role] = (
            all_embeddings[:, : enrolled.shape[1]],
            all_embeddings[:, enrolled.shape[1] :],
        )
    for role in encoded:
        np.testing.assert_allclose(
            mean_scores(*encoded[role]), baseline[f"{role}_scores"], rtol=0, atol=1e-6
        )
    _, train_probes = partition(frame, features, ids[0], scaler, runner)
    cohort = embeddings(model, train_probes, runner).flatten(0, 1)
    yield (
        "z_norm",
        -1,
        with_scores(
            baseline,
            lambda role: mean_scores(*encoded[role], cohort, plan["z_norm_min_std"]),
        ),
    )
    yield (
        "top5_200",
        -1,
        with_scores(baseline, lambda role: top_k_scores(*encoded[role], plan["top_k"])),
    )
    for draw in plan["enrollment_draw_seeds"]:
        for size in plan["enrollment_sizes"][:-1]:
            yield (
                f"mean_{size}",
                draw,
                with_scores(
                    baseline,
                    lambda role: mean_scores(
                        subset(encoded[role][0], size, draw), encoded[role][1]
                    ),
                ),
            )
    yield (
        "manhattan",
        -1,
        with_scores(baseline, lambda role: manhattan_scores(*raw[role])),
    )


def average_seeds(scores):
    combined = {}
    for role in ("validation", "test"):
        labels = scores[0][f"{role}_labels"]
        if any(not np.array_equal(labels, item[f"{role}_labels"]) for item in scores):
            raise ValueError("Ensemble trial alignment differs across seeds.")
        combined[f"{role}_labels"] = labels
        combined[f"{role}_scores"] = np.mean(
            [item[f"{role}_scores"] for item in scores], axis=0
        )
    return combined


def save_report(output, rows):
    full = pd.DataFrame(rows)
    full.to_csv(output / "operating_points.csv", index=False)
    metrics = ["test_auc", "test_far", "test_frr"]
    key = ["split_seed", "fold", "training_seed", "point"]
    comparison = full.groupby(["method", *key], as_index=False)[metrics].mean()
    reference = comparison[comparison.method == "B0_200"].drop(columns="method")
    reference = pd.concat(
        (
            reference,
            reference.groupby(["split_seed", "fold", "point"], as_index=False)[metrics]
            .mean()
            .assign(training_seed=-1),
        ),
        ignore_index=True,
    )
    paired = comparison.merge(
        reference, on=key, suffixes=("", "_b0"), validate="many_to_one"
    )
    for metric in metrics:
        paired["delta_" + metric] = paired[metric] - paired[metric + "_b0"]
    paired.to_csv(output / "paired_deltas.csv", index=False)
    mean = paired.groupby(["method", "point"], as_index=False)[
        metrics + ["delta_" + metric for metric in metrics]
    ].mean()
    mean.to_csv(output / "summary.csv", index=False)

    plot = mean[
        mean.method.isin(["mean_5", "mean_10", "mean_20", "mean_50", "B0_200"])
    ].copy()
    plot["enrollment"] = plot.method.str.extract(r"_(\d+)").astype(int)
    figure, ax = cv.plt.subplots(figsize=(6.4, 4), layout="constrained")
    for point, label in [
        ("far_1pct", "Validation FAR cap 1%"),
        ("far_5pct", "Validation FAR cap 5%"),
    ]:
        line = plot[plot.point == point].sort_values("enrollment")
        ax.plot(line.enrollment, 100 * line.test_frr, marker="o", label=label)
    ax.set(
        xscale="log",
        xlabel="Enrollment samples per identity",
        ylabel="Mean outer-test FRR (%)",
        title="B0 enrollment size and rejection rate",
    )
    ax.set_xticks([5, 10, 20, 50, 200], ["5", "10", "20", "50", "200"])
    ax.grid(alpha=0.25)
    ax.legend()
    figure.savefig(output / "enrollment.png", dpi=160)
    cv.plt.close(figure)
    print(mean.to_string(index=False))


def main():
    plan = cv.read_json(PLAN)
    frame, features, settings, fold_plan, baseline, output = study_inputs(plan)
    signed_log = frame.copy()
    block = frame[features].to_numpy()
    signed_log[features] = np.sign(block) * np.log1p(np.abs(block))
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(min(torch.get_num_threads(), 4))
    runner = cv.baseline_definitions(
        settings["shared"]["model"], settings["shared"]["training"], device
    )
    output.mkdir(parents=True, exist_ok=True)
    provenance = {
        "plan_sha256": cv.source_hash(PLAN),
        "runner_sha256": cv.source_hash(Path(__file__)),
        "baseline_study_sha256": cv.source_hash(baseline / "study.json"),
        "python": platform.python_version(),
        "torch": str(torch.__version__),
        "device": str(device),
    }
    study = output / "study.json"
    if study.exists() and cv.read_json(study) != provenance:
        raise ValueError(
            "Existing Tahap 5 results use different provenance. Use a new study ID."
        )
    cv.write_json(study, provenance)
    analyze = runner["choose_operating_point"]
    rows = []
    for split, fold, train, valid, test in cv.folds(fold_plan, set(frame.subject)):
        ids = (train, valid, test)
        seed_scores = []
        for index, seed in enumerate(fold_plan["training_seeds"]):
            key = (split, fold, seed)
            name = f"split{split}_fold{fold}_seed{seed}"
            directory = baseline / name
            previous = cv.read_json(directory / "result.json")
            if previous["subjects"] != dict(
                zip(("train", "validation", "test"), ids, strict=True)
            ):
                raise ValueError(f"Stage 4 subject mismatch for {name}.")
            scores = read_scores(directory / "scores.npz")
            seed_scores.append(scores)
            rows.extend(analysis_rows("B0_200", key, -1, scores, fold_plan, analyze))
            for method, draw, trial in inference_variants(
                frame, features, ids, directory, settings, runner, plan, scores
            ):
                if method == "manhattan" and index:
                    continue
                unit = (split, fold, -1) if method == "manhattan" else key
                rows.extend(
                    analysis_rows(method, unit, draw, trial, fold_plan, analyze)
                )
            for variant in plan["variants"]:
                trial = save_variant(
                    output,
                    name,
                    variant["name"],
                    lambda: fitted_variant(
                        frame,
                        signed_log,
                        features,
                        ids,
                        seed,
                        fold_plan,
                        settings,
                        runner,
                        variant,
                    ),
                )
                rows.extend(
                    analysis_rows(variant["name"], key, -1, trial, fold_plan, analyze)
                )
        ensemble = average_seeds(seed_scores)
        rows.extend(
            analysis_rows(
                "ensemble", (split, fold, -1), -1, ensemble, fold_plan, analyze
            )
        )
        print(f"Completed split {split}, fold {fold}.", flush=True)
    save_report(output, rows)


if __name__ == "__main__":
    main()
