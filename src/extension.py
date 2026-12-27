"""
Extension analyses (E1 to E9) for the modeling phase. Plan: docs/extension_plan.md (fixed before these results existed).

Nothing here changes the primary analysis in modeling.py. Every data-dependent choice is made on training data only.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import betaln, gammaln, hyp2f1
from scipy.optimize import minimize
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score, log_loss,
                             precision_recall_curve, roc_auc_score)
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from features import assign_trips
from modeling import (BINARY, NUMERIC, REGION_GROUP_ORDER, ROOT, FACTORS_8, _late_flags,
                      baseline_rule, compute_t5, customer_table)

SEED = 42
FEATURES = NUMERIC + BINARY + ["region_group"]
TIMING = ["mean_gap", "last_gap", "recency_vs_gap", "occ_30d", "occ_60d", "is_repeat"]
EXPERIENCE = ["first_value", "items_per_occasion", "disc_rate_mean", "disc_rate_last", "proc_days_last", "deliv_days_last"]
SETS = {"Base": [], "Base + Timing": TIMING, "Base + Experience": EXPERIENCE, "Base + All": TIMING + EXPERIENCE}
_LOG_BASE = ["frequency", "monetary"]
_LOG_EXTRA = ["mean_gap", "last_gap", "recency_vs_gap", "first_value", "items_per_occasion", "proc_days_last", "deliv_days_last"]

# ---------------------------------------------------------------- data

def thresholds_for(THR: dict, train_cutoff) -> dict:
    """Thresholds recomputed from data before a given training cutoff (T5 and the discount median)."""
    return {**THR, **compute_t5(pd.Timestamp(train_cutoff))}


def extra_features(purchases: pd.DataFrame, cutoff, thr: dict, t1_hours: float = 3, key: str = "buyer_code") -> pd.DataFrame:
    """Candidate extension features. Orders created before the cutoff only; shipping and delivery events on or after the cutoff are unknown."""
    cutoff = pd.Timestamp(cutoff)
    p = purchases.copy()
    p["trip_no"] = assign_trips(p, t1_hours, key)
    b = p[p["created"] < cutoff].copy()
    day = pd.Timedelta(days=1)
    shipped_known = b["shipped"].notna() & (b["shipped"] < cutoff)
    delivered_known = b["delivered"].notna() & (b["delivered"] < cutoff)
    b["proc_days"] = np.where(shipped_known, (b["shipped"] - b["created"]) / day, (cutoff - b["created"]) / day)
    b["deliv_days"] = np.where(delivered_known, (b["delivered"] - b["shipped"]) / day,
                               np.where(shipped_known, (cutoff - b["shipped"]) / day, 0.0))
    occ = (b.groupby([key, "trip_no"])
             .agg(start=("created", "min"), net=("net_amount", "sum"), items=("n_items", "sum"),
                  sub=("subtotal_before_discount", "sum"), disc=("seller_discount", "sum"),
                  proc=("proc_days", "max"), deliv=("deliv_days", "max"))
             .reset_index().sort_values([key, "start"]))
    occ["gap"] = occ.groupby(key)["start"].diff() / day
    g = occ.groupby(key)
    out = pd.DataFrame({
        "mean_gap": g["gap"].mean(), "last_gap": g["gap"].last(),
        "first_value": g["net"].first(), "items_per_occasion": g["items"].mean(),
        "disc_rate_mean": (g["disc"].sum() / g["sub"].sum().replace(0, np.nan)),
        "disc_rate_last": (g["disc"].last() / g["sub"].last().replace(0, np.nan)),
        "proc_days_last": g["proc"].last(), "deliv_days_last": g["deliv"].last()})
    last_start = g["start"].max()
    recency = (cutoff - last_start) / day
    for d in (30, 60):
        out[f"occ_{d}d"] = occ[occ["start"] >= cutoff - pd.Timedelta(days=d)].groupby(key).size().reindex(out.index).fillna(0)
    out["is_repeat"] = (g.size() > 1).astype(int)
    out["recency_vs_gap"] = np.where(out["mean_gap"] > 0, recency / out["mean_gap"].where(out["mean_gap"] > 0), 0.0)
    for c in ["mean_gap", "last_gap"]:
        out[c] = out[c].fillna(0.0)
    for c in ["disc_rate_mean", "disc_rate_last"]:
        out[c] = out[c].fillna(0.0).clip(0, 1)
    out["proc_days_last"] = out["proc_days_last"].clip(lower=0)
    out["deliv_days_last"] = out["deliv_days_last"].clip(lower=0)
    out["first_value"] = out["first_value"].clip(lower=0)
    return out


def build_table(purchases: pd.DataFrame, cutoff, thr: dict, n_days: int = 90, t1: float = 3) -> pd.DataFrame:
    """Primary customer table plus the extension features."""
    t = customer_table(purchases, cutoff, thr, n_days, t1)
    return t.join(extra_features(purchases, cutoff, thr, t1)).copy()


# ---------------------------------------------------------------- models

def preprocessor(extra=()):
    """Same preprocessing as the primary analysis; extension columns are log-transformed (if skewed) and standardized."""
    log_cols = _LOG_BASE + [c for c in extra if c in _LOG_EXTRA]
    std_cols = [c for c in NUMERIC if c not in _LOG_BASE] + [c for c in extra if c not in _LOG_EXTRA and c != "is_repeat"]
    bin_cols = BINARY + [c for c in extra if c == "is_repeat"]
    return ColumnTransformer([
        ("log", Pipeline([("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")), ("std", StandardScaler())]), log_cols),
        ("std", StandardScaler(), std_cols),
        ("bin", "passthrough", bin_cols),
        ("region", OneHotEncoder(categories=[REGION_GROUP_ORDER], drop="first"), ["region_group"]),
    ])


def estimator(name: str, extra=(), **params):
    """Primary settings for each model (hyperparameters overridable)."""
    if name == "LR":
        m = LogisticRegression(penalty="l2", solver="lbfgs", max_iter=1000, class_weight="balanced", **{"C": 0.01, **params})
    elif name == "RF":
        m = RandomForestClassifier(n_estimators=500, max_features="sqrt", criterion="gini", class_weight="balanced_subsample",
                                   random_state=SEED, n_jobs=1, **{"max_depth": 10, "min_samples_leaf": 20, **params})
    elif name == "GB":
        m = HistGradientBoostingClassifier(max_iter=300, class_weight="balanced", early_stopping=False, random_state=SEED,
                                           **{"learning_rate": 0.03, "max_leaf_nodes": 7, "min_samples_leaf": 100, **params})
    else:
        raise ValueError(name)
    return Pipeline([("pre", preprocessor(extra)), ("model", m)])


GRIDS = {"LR": {"C": [0.01, 0.1, 1, 10]},
         "RF": {"max_depth": [None, 10, 20], "min_samples_leaf": [1, 5, 10, 20]},
         "GB": {"learning_rate": [0.03, 0.1], "max_leaf_nodes": [7, 15, 31], "min_samples_leaf": [20, 100]}}


def tune(name: str, X, y, extra=(), grids=None, n_jobs=-1):
    """Random-fold tuning exactly as in the primary analysis (5 stratified folds, PR-AUC)."""
    grids = grids or GRIDS
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    gs = GridSearchCV(estimator(name, extra), {f"model__{k}": v for k, v in grids[name].items()},
                      scoring="average_precision", cv=cv, n_jobs=n_jobs, refit=True)
    gs.fit(X, y)
    return gs


def f1_cutoff(est, X, y, n_jobs=-1):
    """F1-maximizing cut-off on out-of-fold training predictions (primary rule), and the out-of-fold scores."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    oof = cross_val_predict(est, X, y, cv=cv, method="predict_proba", n_jobs=n_jobs)[:, 1]
    pr, rc, th = precision_recall_curve(y, oof)
    f1 = 2 * pr * rc / np.where(pr + rc == 0, 1, pr + rc)
    return float(th[int(np.nanargmax(f1[:-1]))]), oof


def rf_rank(df):
    """Recency-frequency ranking used in the primary analysis."""
    return (df["frequency"] + (1 - df["recency"] / 1000)).to_numpy()


def pick_baseline(train: pd.DataFrame, grid=((1, 2, 3), (14, 30, 60, 90, 120))):
    """Rule-based baseline (T6): the (minimum occasions, maximum recency) pair with the best training F1."""
    best, arg = -1, None
    for m in grid[0]:
        for r in grid[1]:
            f = f1_score(train["y"], baseline_rule(train, m, r), zero_division=0)
            if f > best:
                best, arg = f, (m, r)
    return arg


def metrics(y, score, k_share: float = 0.10) -> dict:
    y = np.asarray(y); score = np.asarray(score, dtype=float)
    k = int(round(k_share * len(y)))
    top = np.argsort(-score, kind="stable")[:k]
    return {"PR-AUC": average_precision_score(y, score), "ROC-AUC": roc_auc_score(y, score),
            "precision@10%": y[top].mean(), "recall@10%": y[top].sum() / y.sum(), "lift@10%": y[top].mean() / y.mean()}


# ---------------------------------------------------------------- bootstrap

def paired_bootstrap(y, a, b, func=average_precision_score, n_boot: int = 1000, seed: int = SEED, strata=None):
    """Difference func(y, a) - func(y, b) over bootstrap resamples of customers; returns estimate, 2.5th, 5th, 97.5th percentile."""
    y = np.asarray(y); a = np.asarray(a, float); b = np.asarray(b, float)
    rng = np.random.default_rng(seed)
    n = len(y)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, n, n)
        diffs[i] = func(y[idx], a[idx]) - func(y[idx], b[idx])
    return {"estimate": func(y, a) - func(y, b), "p2.5": np.percentile(diffs, 2.5), "p5": np.percentile(diffs, 5),
            "p97.5": np.percentile(diffs, 97.5)}


def bootstrap_metric(y, a, func=average_precision_score, n_boot: int = 1000, seed: int = SEED):
    y = np.asarray(y); a = np.asarray(a, float)
    rng = np.random.default_rng(seed)
    n = len(y)
    v = np.array([func(y[idx], a[idx]) for idx in (rng.integers(0, n, n) for _ in range(n_boot))])
    return func(y, a), np.percentile(v, 2.5), np.percentile(v, 97.5)


def lift_at(y, s, share=0.10):
    y = np.asarray(y)
    k = max(1, int(round(share * len(y))))
    top = np.argsort(-np.asarray(s, float), kind="stable")[:k]
    return y[top].mean() / y.mean()


# ---------------------------------------------------------------- BG/NBD (Fader, Hardie & Lee, 2005)

class BGNBD:
    """Beta-geometric / negative-binomial-distribution model of repeat purchasing, fitted by maximum likelihood.
    x = repeat occasions, t_x = days from first to last occasion, T = days from first occasion to the cutoff."""

    def __init__(self):
        self.params_ = None

    @staticmethod
    def _ll(theta, x, tx, T):
        r, alpha, a, b = np.exp(theta[0]), np.exp(theta[1]), 1.001 + np.exp(theta[2]), np.exp(theta[3])
        A1 = gammaln(r + x) - gammaln(r) + r * np.log(alpha)
        A2 = betaln(a, b + x) - betaln(a, b)
        A3 = -(r + x) * np.log(alpha + T)
        with np.errstate(divide="ignore", invalid="ignore"):
            A4 = np.log(a) - np.log(np.where(x > 0, b + x - 1, 1.0)) - (r + x) * np.log(alpha + tx)
        term = np.where(x > 0, np.logaddexp(A3, A4), A3)
        return float(np.sum(A1 + A2 + term))

    @staticmethod
    def arrays(df: pd.DataFrame):
        x = (df["frequency"] - 1).to_numpy(float)
        T = np.maximum(df["tenure"].to_numpy(float), 0.5)
        tx = np.clip(df["tenure"].to_numpy(float) - df["recency"].to_numpy(float), 0.0, T)
        return x, tx, T

    def fit(self, df: pd.DataFrame):
        x, tx, T = self.arrays(df)
        best = None
        for start in ([0.0, 3.5, -0.5, 1.0], [-1.0, 4.5, 0.5, 0.5], [0.5, 3.0, -1.0, 1.5]):
            res = minimize(lambda th: -self._ll(th, x, tx, T), start, method="L-BFGS-B",
                           bounds=[(-7, 4), (-3, 9), (-9, 4), (-7, 6)])
            if best is None or res.fun < best.fun:
                best = res
        th = best.x
        self.params_ = dict(r=float(np.exp(th[0])), alpha=float(np.exp(th[1])), a=float(1.001 + np.exp(th[2])), b=float(np.exp(th[3])))
        self.loglik_ = -float(best.fun)
        self.converged_ = bool(best.success)
        return self

    def expected_purchases(self, df: pd.DataFrame, horizon: float = 90.0) -> np.ndarray:
        """Conditional expected number of repeat purchases in the next `horizon` days."""
        r, alpha, a, b = (self.params_[k] for k in ("r", "alpha", "a", "b"))
        x, tx, T = self.arrays(df)
        t = horizon
        z = t / (alpha + T + t)
        num = 1 - np.exp((r + x) * (np.log(alpha + T) - np.log(alpha + T + t))) * hyp2f1(r + x, b + x, a + b + x - 1, z)
        denom = 1 + np.where(x > 0, (a / np.where(x > 0, b + x - 1, 1.0)) *
                             np.exp((r + x) * (np.log(alpha + T) - np.log(alpha + tx))), 0.0)
        return (a + b + x - 1) / (a - 1) * num / denom

    def prob_alive(self, df: pd.DataFrame) -> np.ndarray:
        r, alpha, a, b = (self.params_[k] for k in ("r", "alpha", "a", "b"))
        x, tx, T = self.arrays(df)
        ratio = np.where(x > 0, (a / np.where(x > 0, b + x - 1, 1.0)) * np.exp((r + x) * (np.log(alpha + T) - np.log(alpha + tx))), 0.0)
        return 1.0 / (1.0 + ratio)


# ---------------------------------------------------------------- calibration and decisions

def _z(score, kind="prob"):
    s = np.asarray(score, float)
    return np.log(np.clip(s, 1e-6, None)) if kind == "log" else np.log(np.clip(s, 1e-6, 1 - 1e-6) / (1 - np.clip(s, 1e-6, 1 - 1e-6)))


class Platt:
    """Platt scaling: logistic regression of the outcome on the logit (or log) of the raw score, fitted on out-of-fold training scores."""

    def __init__(self, kind="prob"):
        self.kind = kind

    def fit(self, score, y):
        self.m_ = LogisticRegression(C=1e6, max_iter=1000).fit(_z(score, self.kind).reshape(-1, 1), y)
        return self

    def predict(self, score):
        return self.m_.predict_proba(_z(score, self.kind).reshape(-1, 1))[:, 1]


def fit_isotonic(score, y):
    return IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(np.asarray(score, float), y)


def calibration_summary(y, p) -> dict:
    """Brier, log-loss, expected calibration error (10 equal-count bins), calibration intercept and slope, mean prediction."""
    import statsmodels.api as sm
    y = np.asarray(y); p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    bins = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    ece = sum(abs(y[bins == k].mean() - p[bins == k].mean()) * (bins == k).sum() for k in range(10)) / len(y)
    lg = np.log(p / (1 - p))
    slope_fit = sm.Logit(y, sm.add_constant(lg)).fit(disp=0)
    intercept_fit = sm.GLM(y, np.ones(len(y)), family=sm.families.Binomial(), offset=lg).fit()
    return {"Brier": brier_score_loss(y, p), "log-loss": log_loss(y, p), "ECE": ece,
            "calibration slope": float(slope_fit.params[1]), "calibration-in-the-large": float(intercept_fit.params[0]),
            "mean predicted": float(p.mean()), "observed rate": float(y.mean())}


def decile_table(y, p) -> pd.DataFrame:
    y = np.asarray(y); p = np.asarray(p, float)
    d = pd.qcut(pd.Series(p).rank(method="first", ascending=False), 10, labels=range(1, 11))
    t = pd.DataFrame({"decile": d, "y": y, "p": p}).groupby("decile", observed=True).agg(
        customers=("y", "size"), returners=("y", "sum"), observed=("y", "mean"), predicted=("p", "mean")).reset_index()
    return t


def net_benefit(y, p, thresholds):
    """Decision-curve net benefit (Vickers and Elkin, 2006): TP/n - FP/n * pt/(1 - pt)."""
    y = np.asarray(y); p = np.asarray(p, float); n = len(y)
    out = []
    for pt in thresholds:
        flag = p >= pt
        tp, fp = (flag & (y == 1)).sum(), (flag & (y == 0)).sum()
        out.append(tp / n - fp / n * pt / (1 - pt))
    return np.array(out)


def treat_all(y, thresholds):
    prev = np.mean(y)
    return np.array([prev - (1 - prev) * pt / (1 - pt) for pt in thresholds])


# ---------------------------------------------------------------- thresholds and sample size

def quantile_thresholds(train_cutoff, q_late=75, q_disc=50, path: Path | None = None) -> dict:
    """T5-style thresholds at any percentile (lateness) and any percentile of the discount rate, from purchases before the cutoff."""
    from modeling import region_group
    path = path or ROOT / "data/processed/orders_level.csv"
    o = pd.read_csv(path, dtype={"Order ID": str}, parse_dates=["created", "shipped", "delivered"])
    o = o[o["is_purchase"] & (o["created"] < pd.Timestamp(train_cutoff))].copy()
    o["region_group"] = region_group(o["region"])
    proc = (o["shipped"] - o["created"]).dt.total_seconds() / 86400
    deliv = (o["delivered"] - o["shipped"]).dt.total_seconds() / 86400
    rate = (o["seller_discount"] / o["subtotal_before_discount"]).dropna()
    pct = f"p{q_late}"
    return {f"T5_delivery_{pct}_days": deliv.groupby(o["region_group"]).quantile(q_late / 100).to_dict(),
            f"T5_processing_{pct}_days": proc.groupby(o["order_type"]).quantile(q_late / 100).to_dict(),
            "high_discount_rate_above": float(rate.quantile(q_disc / 100))}


def chi_square(df, factor):
    tab = pd.crosstab(df[factor], df["y"]).reindex(columns=[0, 1], fill_value=0)
    chi2, p, dof, exp = stats.chi2_contingency(tab, correction=False)
    if exp.min() < 5 and tab.shape == (2, 2):
        p = stats.fisher_exact(tab)[1]
    v = np.sqrt(chi2 / (tab.values.sum() * (min(tab.shape) - 1)))
    return {"chi2": chi2, "p": p, "V": v, "min expected": exp.min()}


def riley_sample_size(n_params: int, prevalence: float, r2_cs: float, shrinkage: float = 0.9,
                      optimism: float = 0.05, margin: float = 0.01) -> dict:
    """Minimum sample size for a prediction model with a binary outcome (Riley et al., 2020; criteria i to iii)
    and the events-per-parameter check (criterion iv, 10 events per parameter)."""
    lnl_null_max = prevalence * np.log(prevalence) + (1 - prevalence) * np.log(1 - prevalence)
    max_r2 = 1 - np.exp(2 * lnl_null_max)                       # maximum possible Cox-Snell R2
    n1 = n_params / ((shrinkage - 1) * np.log(1 - r2_cs / shrinkage))
    nag = r2_cs / max_r2
    s_vh = r2_cs / (r2_cs + optimism * nag)
    n2 = n_params / ((s_vh - 1) * np.log(1 - r2_cs / s_vh))
    n3 = (1.96 / margin) ** 2 * prevalence * (1 - prevalence)
    n4 = 10 * n_params / prevalence
    return {"criterion (i) shrinkage 0.9": n1, "criterion (ii) optimism 0.05": n2,
            f"criterion (iii) risk margin {margin}": n3, "criterion (iv) 10 events per parameter": n4,
            "required": max(n1, n2, n3, n4), "max Cox-Snell R2": max_r2}


# ---------------------------------------------------------------- E11: refined models (post-hoc; plan section "Second addition")

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import SplineTransformer

_OTHER_NUM = [c for c in NUMERIC if c not in ("recency", "frequency", "monetary")]


class RecencySplineByRepeat(BaseEstimator, TransformerMixin):
    """Cubic spline of recency; with by_repeat=True also the spline multiplied by an indicator of two or more occasions."""

    def __init__(self, n_knots=5, by_repeat=False):
        self.n_knots = n_knots
        self.by_repeat = by_repeat

    def fit(self, X, y=None):
        X = pd.DataFrame(X)
        self.spl_ = SplineTransformer(n_knots=self.n_knots, degree=3, knots="quantile", extrapolation="constant").fit(X[["recency"]])
        return self

    def transform(self, X):
        X = pd.DataFrame(X)
        s = self.spl_.transform(X[["recency"]])
        if not self.by_repeat:
            return s
        rep = (X["frequency"].to_numpy() >= 2).astype(float)[:, None]
        return np.hstack([s, s * rep])

    def get_feature_names_out(self, input_features=None):
        k = self.spl_.n_features_out_
        names = [f"recency_s{i}" for i in range(k)]
        return np.array(names + ([f"recency_s{i}_x_repeat" for i in range(k)] if self.by_repeat else []))


def refined_preprocessor(by_repeat=False):
    """Inputs of the primary model, with recency and log frequency entered as cubic splines (5 quantile knots)."""
    return ColumnTransformer([
        ("rec", Pipeline([("spl", RecencySplineByRepeat(5, by_repeat)), ("std", StandardScaler())]), ["recency", "frequency"]),
        ("freq", Pipeline([("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                           ("spl", SplineTransformer(n_knots=5, degree=3, knots="quantile", extrapolation="constant")),
                           ("std", StandardScaler())]), ["frequency"]),
        ("log", Pipeline([("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")), ("std", StandardScaler())]), ["monetary"]),
        ("std", StandardScaler(), _OTHER_NUM),
        ("bin", "passthrough", BINARY),
        ("region", OneHotEncoder(categories=[REGION_GROUP_ORDER], drop="first"), ["region_group"]),
    ])


def refined_estimator(name: str, **params):
    if name == "R1":
        return Pipeline([("pre", refined_preprocessor(False)), ("model", LogisticRegression(
            penalty="l2", solver="lbfgs", max_iter=3000, class_weight="balanced", **{"C": 0.01, **params}))])
    if name == "R2":
        return Pipeline([("pre", refined_preprocessor(True)), ("model", LogisticRegression(
            penalty="l2", solver="lbfgs", max_iter=3000, class_weight="balanced", **{"C": 0.01, **params}))])
    if name == "R3":
        pre = preprocessor()
        # column order of preprocessor(): log [frequency, monetary], std [other numeric, recency first], binary, region dummies
        std_cols = [c for c in NUMERIC if c not in _LOG_BASE]
        n = len(_LOG_BASE) + len(std_cols) + len(BINARY) + len(REGION_GROUP_ORDER) - 1
        cst = [0] * n
        cst[_LOG_BASE.index("frequency")] = 1
        cst[len(_LOG_BASE) + std_cols.index("recency")] = -1
        gb = HistGradientBoostingClassifier(max_iter=300, class_weight="balanced", early_stopping=False, random_state=SEED,
                                            monotonic_cst=cst,
                                            **{"learning_rate": 0.03, "max_leaf_nodes": 7, "min_samples_leaf": 100, **params})
        return Pipeline([("pre", pre), ("model", gb)])
    raise ValueError(name)


REFINED_GRIDS = {"R1": {"C": [0.01, 0.1, 1, 10]}, "R2": {"C": [0.01, 0.1, 1, 10]}, "R3": GRIDS["GB"]}


def tune_refined(name: str, X, y, n_jobs=-1):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    gs = GridSearchCV(refined_estimator(name), {f"model__{k}": v for k, v in REFINED_GRIDS[name].items()},
                      scoring="average_precision", cv=cv, n_jobs=n_jobs, refit=True)
    gs.fit(X, y)
    return gs


def pooled_window_bootstrap(ys, a_scores, b_scores, n_boot: int = 1000, seed: int = SEED):
    """Mean over windows of AP(a) - AP(b); customers resampled within each window. Returns estimate and 2.5/97.5 percentiles."""
    rng = np.random.default_rng(seed)
    est = np.mean([average_precision_score(y, a) - average_precision_score(y, b) for y, a, b in zip(ys, a_scores, b_scores)])
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        d = []
        for y, a, b in zip(ys, a_scores, b_scores):
            idx = rng.integers(0, len(y), len(y))
            d.append(average_precision_score(y[idx], a[idx]) - average_precision_score(y[idx], b[idx]))
        diffs[i] = np.mean(d)
    return {"estimate": est, "p2.5": np.percentile(diffs, 2.5), "p97.5": np.percentile(diffs, 97.5)}
