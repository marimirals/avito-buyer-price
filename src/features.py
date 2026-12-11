import math
import re

import pandas as pd

from src.candidates import dialog_candidates
from src.rules import UNIT, has_cue, is_trap

MULT_TYPE = [('млн', re.compile(r'(?i)млн|лям|мил')), ('тыс', re.compile(r'(?i)т')), ('к', re.compile(r'(?i)к|k'))]
CURRENCY = re.compile(r'(?i)руб|р\b|р\.|₽|\$|€|долл|usd|евро')


WORDS = {
    'za': r'\bза\b',
    'do': r'\bдо\b',
    'budget': r'бюджет|располага|уложит|не более|не больше|около|рассчитыва',
    'ready': r'готов',
    'can': r'\bмогу\b|\bможем\b',
    'offer': r'предлаг|предлож',
    'max': r'максимум|\bмакс',
    'bargain': r'торг|уступ|скин|договор',
    'give': r'отдад|отдаш|продад|продаш',
    'take': r'забер|забрат|возьм|куплю|купить|беру',
    'consider': r'рассмотр',
    'delivery': r'доставк|перевез|отправ',
    'discount': r'скидк',
    'extra': r'доплат|обмен',
    'past': r'покупал|брал|было|нашел|нашёл|нашла|видел',
    'seller_price': r'стоит|стоимост|цена|сколько',
    'rent': r'аренд|в месяц|\bмес',
    'time': r'\bв\s*$|час|мин|утр|вечер|завтра|сегодня',
    'size': r'размер|мм\b|см\b|\bм\b|метр|кв|вес|кг|высот|длин|ширин|толщин',
    'year_age': r'\bгод|\bлет\b|г\.в',
    'km': r'км|пробег',
    'qty': r'шт|штук|\bраз',
    'question': r'\?',
}
WORD_RX = {name: re.compile(rx, re.I) for name, rx in WORDS.items()}


def word_flags(prefix, text):
    return {f'{prefix}_{name}': int(bool(rx.search(text))) for name, rx in WORD_RX.items()}


def mult_type(c):
    tail = c['text'][len(c['num']):]
    for name, rx in MULT_TYPE:
        if rx.search(tail):
            return name
    return 'нет'


def dialog_rows(row):
    cands = dialog_candidates(row['buyer'])
    if not cands:
        return []
    seller_values = [c['value'] for c in dialog_candidates(row['seller'])]
    seller_max = max(seller_values) if seller_values else 0
    values = [c['value'] for c in cands]
    max_value = max(values)
    n_msgs = len(row['buyer'])

    rows = []
    for c in cands:
        message = row['buyer'][c['msg']]
        row_features = {
            'chat_id': row['chat_id'],
            'vertical': row['vertical'],
            'text': c['text'],
            'kind': c['kind'],
            'value': c['value'],
            'log_value': math.log10(c['value'] + 1),
            'n_digits': sum(ch.isdigit() for ch in c['num']),
            'mult': mult_type(c),
            'has_currency': int(bool(CURRENCY.search(c['text'][len(c['num']):]))),
            'has_decimal': int(',' in c['num'] or '.' in c['num']),
            'has_groups': int(' ' in c['num'] or ' ' in c['num']),
            'dot_after': int(c['after'][:1] == '.'),
            'msg_idx': c['msg'],
            'msg_from_end': n_msgs - 1 - c['msg'],
            'n_msgs': n_msgs,
            'n_cands': len(cands),
            'value_rank': sorted(values, reverse=True).index(c['value']),
            'is_max': int(c['value'] == max_value),
            'ratio_to_max': c['value'] / max_value if max_value else 0,
            'n_same_value': values.count(c['value']),
            'is_trap': int(is_trap(c)),
            'has_cue': int(has_cue(c)),
            'unit_after': int(bool(UNIT.match(c['after']))),
            'seller_same_value': int(c['value'] in seller_values),
            'ratio_to_seller_max': c['value'] / seller_max if seller_max else -1,
            'has_question': int('?' in message),
            'msg_len': len(message),
        }
        row_features.update(word_flags('before', c['before'][-25:]))
        row_features.update(word_flags('after', c['after'][:25]))
        rows.append(row_features)
    return rows


def build(df):
    rows = []
    for _, row in df.iterrows():
        rows.extend(dialog_rows(row))
    table = pd.DataFrame(rows)
    if 'target' in df.columns:
        targets = dict(zip(df['chat_id'], df['target']))
        table['label'] = (table['text'] == table['chat_id'].map(targets)).astype(int)
    return table


CAT = ['vertical', 'mult', 'kind']
NUMERIC = ['log_value', 'n_digits', 'has_currency', 'has_decimal', 'has_groups', 'dot_after',
           'msg_idx', 'msg_from_end', 'n_msgs', 'n_cands', 'value_rank', 'is_max', 'ratio_to_max',
           'n_same_value', 'is_trap', 'has_cue', 'unit_after', 'seller_same_value',
           'ratio_to_seller_max', 'has_question', 'msg_len']
WORD_FEATURES = [f'{side}_{name}' for side in ('before', 'after') for name in WORDS]
FEATURES = CAT + NUMERIC + WORD_FEATURES
