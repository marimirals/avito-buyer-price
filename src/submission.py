import csv

import pandas as pd

from src.metric import NONE, read_csv_str


def save_answer(test, preds, path):
    answer = pd.DataFrame({'chat_id': test['chat_id'], 'target_price': preds})
    answer.to_csv(path, index=False, encoding='utf-8', quoting=csv.QUOTE_MINIMAL)
    return answer


def check_answer(path, test):
    answer = read_csv_str(path)
    problems = []
    if list(answer.columns) != ['chat_id', 'target_price']:
        problems.append(f'заголовок: {list(answer.columns)}')
    if len(answer) != len(test):
        problems.append(f'строк {len(answer)}, а в test {len(test)}')
    if answer['chat_id'].duplicated().any():
        problems.append('есть повторяющиеся chat_id')
    if set(answer['chat_id']) != set(test['chat_id']):
        problems.append('chat_id не совпадают с test')
    if (answer['target_price'] == '').any():
        problems.append('есть пустые ответы')
    if problems:
        print('ОШИБКИ:', *problems, sep='\n- ')
    else:
        print('формат в порядке:', len(answer), 'строк, NONE:', int((answer['target_price'] == NONE).sum()))
    return answer
