import numpy as np, time, joblib, json, os
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)
import shop
from pathlib import Path

root = Path(os.getenv("DATA", "data"))
root.mkdir(exist_ok=True)


def features(rows):
    return [
        [
            max((r["ms"] or 0) for r in rows),
            sum(r["status"] != 200 for r in rows) / len(rows),
            (
                max((r["ms"] or 0) for r in rows if r["service"] != "Gateway")
                if len(rows) > 1
                else 0
            ),
        ]
    ]


def live(model, x):
    scale, forest = model
    return round(float(-forest.score_samples(scale.transform(x))[0]), 4)


def train():
    x = np.array([features(shop.probe())[0] for i in range(100)])
    np.savetxt(root / "baseline.csv", x, delimiter=",")
    scale = StandardScaler().fit(x)
    z = scale.transform(x)
    forest = IsolationForest(n_estimators=80, random_state=42).fit(z)
    svm = OneClassSVM(nu=0.05).fit(z)
    joblib.dump((scale, forest, svm), root / "model.joblib")
    return scale, forest


def experiment():
    shop.boot()
    scale, forest = train()
    z = scale.transform(np.loadtxt(root / "baseline.csv", delimiter=","))
    svm = OneClassSVM(nu=0.05).fit(z)
    ae = MLPRegressor(hidden_layer_sizes=(8, 2, 8), random_state=42, max_iter=1500).fit(
        z, z
    )
    samples = []
    for run in range(6):
        for mode in [None, "Delay", None, "Outage"]:
            shop.fault.update(
                target=shop.names[(run + 2) % 5], mode=mode, until=time.time() + 10
            )
            for _ in range(6):
                samples.append(features(shop.probe())[0] + [int(bool(mode))])
    np.savetxt("docs/experiment.csv", samples, delimiter=",")
    a = np.array(samples)
    v = scale.transform(a[:, :3])
    y = a[:, 3]
    results = {}
    for name, fn in {
        "Threshold": lambda: np.maximum(a[:, 0] / 130, a[:, 1] * 10),
        "Z-score": lambda: abs(v).max(1),
        "Isolation Forest": lambda: -forest.score_samples(v),
        "OCSVM": lambda: -svm.score_samples(v),
        "Autoencoder": lambda: ((ae.predict(v) - v) ** 2).mean(1),
    }.items():
        start = time.perf_counter()
        s = fn()
        us = (time.perf_counter() - start) * 1e6 / len(y)
        cut = 48
        t = max(np.unique(s[:cut]), key=lambda k: f1_score(y[:cut], s[:cut] >= k))
        b = y[cut:]
        p = s[cut:] >= t
        tn, fp, fnn, tp = confusion_matrix(b, p).ravel()
        results[name] = dict(
            threshold=t,
            precision=precision_score(b, p, zero_division=0),
            recall=recall_score(b, p),
            F1=f1_score(b, p),
            AUROC=roc_auc_score(b, s[cut:]),
            AP=average_precision_score(b, s[cut:]),
            FPR=fp / (fp + tn),
            FNR=fnn / (fnn + tp),
            microseconds=us,
            confusion=[[int(tn), int(fp)], [int(fnn), int(tp)]],
        )
    print(results)
    json.dump(results, open("docs/results.json", "w"), indent=2)


if __name__ == "__main__":
    experiment()
