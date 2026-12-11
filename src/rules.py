import re

from src.metric import NONE

UNIT = re.compile(r'^\s?(мм|см|м\b|м2|м²|кв|км|кг|г\b|гр|год|лет|шт|%|:|x|х\s?\d|\*\s?\d|×|-?ти|-?х\b|дн|час|мин|сот|этаж|комн|л\.с|лс|л\b|gb|гб|tb)', re.I)
TRAP = re.compile(r'(?i)доплат|скидк|доставк|обмен|пробег|телефон|номер|размер|толщин|высот|длин|ширин|вес\b|улиц|дом\s|кв\.')
CUE = re.compile(r'(?i)\bза\b|отдад|отдаш|забер|забрат|бюджет|готов|предлаг|предлож|максимум|макс\b|\bдо\b|продад|уступ|договор|рассмотр|возьм|купл|купит|могу|торг|руб|₽|\bр\b|тыс|\bк\b')


def is_trap(c):
    digits = re.sub(r'\D', '', c['text'])
    if len(digits) >= 10:
        return True
    if re.fullmatch(r'19[5-9]\d|20[0-3]\d', c['text']):
        return True
    if UNIT.match(c['after']):
        return True
    return bool(TRAP.search(c['before'][-30:]) or TRAP.search(c['after'][:20]))


def has_cue(c):
    return bool(CUE.search(c['before'] + ' ' + c['text'] + ' ' + c['after']))


def predict_max(cands, filter_traps=False, need_cue=False):
    if filter_traps:
        cands = [c for c in cands if not is_trap(c)]
    if need_cue:
        cands = [c for c in cands if has_cue(c)]
    if not cands:
        return NONE
    return max(cands, key=lambda c: c['value'])['text']
