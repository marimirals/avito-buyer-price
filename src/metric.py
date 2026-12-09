"""Метрика задания: F1 по точному совпадению текста цены, отдельно по вертикалям, затем среднее."""
import pandas as pd

NONE = "NONE"
VERTICALS = ["Goods", "Transport", "Realty", "Services"]


def f1_counts(y_true, y_pred):
    """Счётчики из условия: P — вернули цену, T — цена в эталоне, C — вернули и совпало посимвольно."""
    P = T = C = 0
    for t, p in zip(y_true, y_pred):
        if p != NONE:
            P += 1
        if t != NONE:
            T += 1
        if t != NONE and p == t:
            C += 1
    return P, T, C


def f1_exact(y_true, y_pred):
    P, T, C = f1_counts(y_true, y_pred)
    if P + T == 0:          # с обеих сторон только NONE — ошибок нет
        return 1.0
    return 2 * C / (P + T)


def macro_f1(df, true_col="target", pred_col="pred", vertical_col="vertical", verbose=False):
    """Среднее F1 по четырём вертикалям, каждая с весом 25%."""
    scores = {}
    for v in VERTICALS:
        part = df[df[vertical_col] == v]
        scores[v] = f1_exact(part[true_col].tolist(), part[pred_col].tolist())
    total = sum(scores.values()) / len(VERTICALS)
    if verbose:
        for v, s in scores.items():
            P, T, C = f1_counts(*(df.loc[df[vertical_col] == v, c].tolist() for c in (true_col, pred_col)))
            print(f"{v:<10} F1={s:.4f}  (P={P}, T={T}, C={C})")
        print(f"{'macro':<10} F1={total:.4f}")
    return total, scores


def read_csv_str(path):
    """Читаем всё как строки: '007' не станет 7, 'NONE' и пустые поля не станут NaN."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)
