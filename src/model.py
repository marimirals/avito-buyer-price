import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from sklearn.model_selection import GroupKFold

from src.features import CAT, FEATURES
from src.metric import NONE, VERTICALS, f1_exact

PARAMS = {'iterations': 2000, 'learning_rate': 0.05, 'depth': 6, 'eval_metric': 'Logloss',
          'random_seed': 42, 'verbose': 0}


def make_pool(X, with_label=True):
    label = X['label'] if with_label else None
    return Pool(X[FEATURES], label, cat_features=CAT)


def train_oof(X, n_folds=5):
    oof = np.zeros(len(X))
    best_iterations = []
    folds = GroupKFold(n_splits=n_folds).split(X, groups=X['chat_id'])
    for fold, (train_idx, valid_idx) in enumerate(folds):
        part_train, part_valid = X.iloc[train_idx], X.iloc[valid_idx]
        model = CatBoostClassifier(**PARAMS, early_stopping_rounds=100)
        model.fit(make_pool(part_train), eval_set=make_pool(part_valid))
        oof[valid_idx] = model.predict_proba(make_pool(part_valid))[:, 1]
        best_iterations.append(model.get_best_iteration())
        print(f'fold {fold}: лучшая итерация {best_iterations[-1]}')
    return oof, best_iterations


def train_final(X, n_iterations):
    model = CatBoostClassifier(**{**PARAMS, 'iterations': n_iterations})
    model.fit(make_pool(X))
    return model


def top_candidates(X, proba):
    scored = X[['chat_id', 'vertical', 'text']].copy()
    scored['p'] = proba
    best_rows = scored.groupby('chat_id')['p'].idxmax()
    return scored.loc[best_rows].set_index('chat_id')


def predict(df, top, thresholds):
    preds = []
    for chat_id in df['chat_id']:
        if chat_id in top.index:
            best = top.loc[chat_id]
            preds.append(best['text'] if best['p'] >= thresholds[best['vertical']] else NONE)
        else:
            preds.append(NONE)
    return preds


def choose_thresholds(df, top, grid=np.arange(0.05, 0.95, 0.025)):
    thresholds = {}
    for v in VERTICALS:
        part = df[df['vertical'] == v]
        scores = []
        for t in grid:
            preds = predict(part, top, {v: t})
            scores.append(f1_exact(part['target'].tolist(), preds))
        smoothed = np.convolve(scores, np.ones(5) / 5, mode='same')
        thresholds[v] = round(float(grid[np.argmax(smoothed)]), 3)
    return thresholds
