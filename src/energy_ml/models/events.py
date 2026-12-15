import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn import metrics as sk
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from energy_ml.datasets.price import SEED, A, R, data, fit, inner


def thresholds(y):
    return {
        "negative": 0,
        "p95": float(y.quantile(0.95)),
        "p99": float(y.quantile(0.99)),
    }


def label(y, key, limit):
    return (y < 0 if key == "negative" else y > limit).astype(int)


def choose(y, p):
    if np.unique(y).size < 2:
        return 0.5
    precision, recall, th = sk.precision_recall_curve(y, p)
    score = 2 * precision * recall / (precision + recall + 1e-12)
    return float(th[score[:-1].argmax()])


def evaluate(y, p, cut):
    positive = p >= cut
    tn, fp, fn, tp = sk.confusion_matrix(y, positive, labels=[0, 1]).ravel()
    events = y.ne(y.shift()).cumsum()
    detected = pd.Series(positive, index=y.index)[y == 1].groupby(events).any()
    return dict(
        auroc=sk.roc_auc_score(y, p),
        ap=sk.average_precision_score(y, p),
        precision=sk.precision_score(y, positive, zero_division=0),
        recall=sk.recall_score(y, positive),
        f1=sk.f1_score(y, positive),
        balanced_accuracy=sk.balanced_accuracy_score(y, positive),
        brier=sk.brier_score_loss(y, p),
        log_loss=sk.log_loss(y, p),
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
        episodes=len(detected),
        event_recall=detected.mean(),
    )


def events():
    tr, v, c = data()
    t, b = inner(tr)
    results = []
    forecasts = {}
    for key, limit in thresholds(t.target).items():
        yt, yb, yv = [label(d.target, key, limit) for d in (t, b, v)]
        forecasts[key] = yv.to_numpy()
        methods = {"frequency": np.repeat(yt.mean(), len(b) + len(v))}
        for code in ("P03", "P08"):
            for name, model in dict(
                logistic=make_pipeline(
                    StandardScaler(), LogisticRegression(max_iter=500)
                ),
                lgb=LGBMClassifier(
                    n_estimators=90,
                    num_leaves=15,
                    learning_rate=0.07,
                    verbosity=-1,
                    max_bin=63,
                    n_jobs=2,
                    random_state=SEED,
                    force_col_wise=True,
                ),
                xgb=XGBClassifier(
                    n_estimators=90,
                    max_depth=4,
                    learning_rate=0.07,
                    tree_method="hist",
                    n_jobs=2,
                    random_state=SEED,
                    max_bin=64,
                ),
            ).items():
                ident = code + "_" + name
                methods[ident] = fit(
                    key + "_" + ident,
                    model,
                    t[c[code]],
                    yt,
                    pd.concat([b, v])[c[code]],
                    True,
                )
        for method, p in methods.items():
            cut = choose(yb, p[: len(b)]) if method != "frequency" else 0.5
            prob = p[len(b) :]
            forecasts[key + "_" + method] = prob
            results.append(
                dict(
                    event=key,
                    model=method,
                    threshold=cut,
                    limit=limit,
                    train_count=yt.sum(),
                    train_rate=yt.mean(),
                    calibration_count=yb.sum(),
                    val_count=yv.sum(),
                    val_rate=yv.mean(),
                    **evaluate(yv, prob, cut),
                )
            )
    pd.DataFrame(results).to_csv(R / "classification_leaderboard.csv", index=False)
    pd.DataFrame(forecasts, index=v.index).to_parquet(A / "events.parquet")


if __name__ == "__main__":
    events()
