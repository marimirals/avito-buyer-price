import re

NUM = r'\d+(?:[ \u00a0]\d{3}(?!\d)|[.,]\d+)*'
MULT = r'(?:тыс(?:яч[аи]?|\.)?|тыщ[иуь]?|тсч|т\.?\s?р\.?|тр|тч|т|к|k|млн\.?|лям(?:а|ов)?|мил+ион(?:а|ов)?|мил\.?)'
CURW = r'(?:руб(?:лей|ля|\.)?|р\.?|долларов|usd|евро|тенге|тг|грн|юаней)'
CAND = re.compile(rf'(?<![\d:])({NUM})((?:\s?{MULT})?(?:\s?{CURW})?(?![а-яёa-z\d]))?(\s?[₽$€])?', re.I)

EMOJI = re.compile(r'\\u[0-9A-Fa-f]{4}')
DATE = re.compile(r'(?<!\d)\d{1,2}\.\d{1,2}\.\d{2,4}(?!\d)')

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
        value = to_value(full, m.group(1))
        out.append({'text': full.rstrip('.'), 'num': m.group(1), 'start': m.start(), 'end': m.end(),
                    'value': value, 'kind': 'цифры'})
        if full.endswith('.'):
            out.append({'text': full, 'num': m.group(1), 'start': m.start(), 'end': m.end(),
                        'value': value, 'kind': 'с точкой'})
    return out


def blank(m):
    return ' ' * len(m.group())


def dialog_candidates(buyer_texts):
    out = []
    for i, text in enumerate(buyer_texts):
        masked = EMOJI.sub(blank, text)
        masked = DATE.sub(blank, masked)
        for c in candidates(masked) + extra_candidates(masked):
            if sum(ch.isdigit() for ch in c['text']) >= 10:
                continue
            c['text'] = text[c['start']:c['start'] + len(c['text'])]
            c['msg'] = i
            c['before'] = text[max(0, c['start'] - 40):c['start']]
            c['after'] = text[c['end']:c['end'] + 40]
            out.append(c)
    return out


NUMBER_WORDS = {
    'ноль': 0, 'один': 1, 'одну': 1, 'два': 2, 'две': 2, 'три': 3, 'четыре': 4, 'пять': 5, 'шесть': 6,
    'семь': 7, 'восемь': 8, 'девять': 9, 'десять': 10, 'одиннадцать': 11, 'двенадцать': 12,
    'тринадцать': 13, 'четырнадцать': 14, 'пятнадцать': 15, 'шестнадцать': 16, 'семнадцать': 17,
    'восемнадцать': 18, 'девятнадцать': 19, 'двадцать': 20, 'тридцать': 30, 'сорок': 40,
    'пятьдесят': 50, 'пятьсят': 50, 'шестьдесят': 60, 'семьдесят': 70, 'восемьдесят': 80, 'девяносто': 90,
    'сто': 100, 'двести': 200, 'двухсот': 200, 'триста': 300, 'трехсот': 300, 'трёхсот': 300,
    'четыреста': 400, 'пятьсот': 500, 'шестьсот': 600, 'семьсот': 700, 'восемьсот': 800, 'девятьсот': 900,
    'полтинник': 50, 'сотку': 100, 'сотка': 100, 'сотню': 100, 'десятку': 10, 'пятихатку': 500,
    'полтора': 1.5, 'полторы': 1.5,
}
MULT_WORDS = {
    'тысяча': 1e3, 'тысячу': 1e3, 'тысячи': 1e3, 'тысяч': 1e3, 'тыщ': 1e3, 'тыщи': 1e3, 'тыс': 1e3,
    'миллион': 1e6, 'миллиона': 1e6, 'миллионов': 1e6, 'мильон': 1e6, 'млн': 1e6,
    'лям': 1e6, 'ляма': 1e6, 'лямов': 1e6, 'лямон': 1e6, 'полмиллиона': 5e5,
}
ALL_WORDS = sorted(list(NUMBER_WORDS) + list(MULT_WORDS), key=len, reverse=True)
WORD = r'(?:' + '|'.join(ALL_WORDS) + r')'
WORDS_CAND = re.compile(rf'(?<![а-яё]){WORD}(?:\s+{WORD})*(?:\s?(?:руб(?:лей|ля)?|р)\b)?(?![а-яё])', re.I)
PREFIX_CAND = re.compile(rf'(?<![а-яё])(?:миллион|мил|лям|тысяч|тыс|рубл[яей]?)\s(?:за\s)?{NUM}(?!\d)', re.I)


def words_value(text):
    total, current = 0, 0
    for word in re.findall(r'[а-яё]+', text.lower()):
        if word in NUMBER_WORDS:
            current += NUMBER_WORDS[word]
        elif word in MULT_WORDS:
            total += (current or 1) * MULT_WORDS[word]
            current = 0
    return total + current


def prefix_value(text):
    number = float(re.search(r'\d+(?:[.,]\d+)?', text.replace(' ', '')).group().replace(',', '.'))
    word = text.lower()
    if word.startswith(('миллион', 'мил', 'лям')):
        return 1e6 + number * 1e3 if number < 1000 else 1e6 + number
    if word.startswith('тыс'):
        return number * 1e3
    return number


def extra_candidates(text):
    out = []
    for m in WORDS_CAND.finditer(text):
        out.append({'text': m.group(0), 'num': '', 'start': m.start(), 'end': m.end(),
                    'value': words_value(m.group(0)), 'kind': 'словами'})
    for m in PREFIX_CAND.finditer(text):
        out.append({'text': m.group(0), 'num': '', 'start': m.start(), 'end': m.end(),
                    'value': prefix_value(m.group(0)), 'kind': 'слово перед числом'})
    return out
