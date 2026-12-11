import re

NUM = r'\d+(?:[ \u00a0]\d{3}(?!\d)|[.,]\d+)*'
MULT = r'(?:тыс(?:яч[аи]?|\.)?|тыщ[иуь]?|тсч|т\.?\s?р\.?|тр|тч|т|к|k|млн\.?|лям(?:а|ов)?|мил+ион(?:а|ов)?|мил\.?)'
CURW = r'(?:руб(?:лей|ля|\.)?|р\.?|долларов|usd|евро|тенге|тг|грн|юаней)'
CAND = re.compile(rf'(?<![\d:])({NUM})((?:\s?{MULT})?(?:\s?{CURW})?(?![а-яёa-z\d]))?(\s?[₽$€])?', re.I)

EMOJI = re.compile(r'\\u[0-9A-Fa-f]{4}')

MULT_VALUE = [(re.compile(r'(?i)млн|лям|мил'), 1e6), (re.compile(r'(?i)т|к|k'), 1e3)]


def to_value(full, num):
    s = num.replace('\u00a0', ' ')
    if re.fullmatch(r'\d{1,3}([ .,]\d{3})+', s) or s.count('.') + s.count(',') > 1:
        v = float(re.sub(r'[ .,]', '', s))
    else:
        v = float(s.replace(' ', '').replace(',', '.'))
    tail = full[len(num):]
    for rx, mult in MULT_VALUE:
        if rx.search(tail):
            return v * mult
    return v


def candidates(text):
    out = []
    for m in CAND.finditer(text):
        full = m.group(0)
        out.append({
            'text': full.rstrip('.'),
            'num': m.group(1),
            'start': m.start(),
            'end': m.end(),
            'value': to_value(full, m.group(1)),
        })
    return out


def dialog_candidates(buyer_texts):
    out = []
    for i, text in enumerate(buyer_texts):
        masked = EMOJI.sub(lambda m: ' ' * len(m.group()), text)
        for c in candidates(masked):
            c['text'] = text[c['start']:c['start'] + len(c['text'])]
            c['msg'] = i
            c['before'] = text[max(0, c['start'] - 40):c['start']]
            c['after'] = text[c['end']:c['end'] + 40]
            out.append(c)
    return out
