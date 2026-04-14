import json
import os
import random
import re
from pathlib import Path
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup
from googletrans import Translator
from urllib.parse import quote_plus

DATA_FILE = Path(__file__).parent / 'user_words.json'
translator = Translator()


def load_words() -> List[Dict[str, str]]:
    if not DATA_FILE.exists():
        return []
    try:
        with DATA_FILE.open('r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except Exception as e:
        print(f"Ошибка загрузки файла {DATA_FILE}: {e}")
        return []


def save_words(words: List[Dict[str, str]]) -> None:
    try:
        with DATA_FILE.open('w', encoding='utf-8') as f:
            json.dump(words, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Ошибка сохранения файла {DATA_FILE}: {e}")


def clean_word_input(value: str) -> str:
    return value.strip()


def fetch_cambridge_definition(word: str) -> str:
    if not word:
        return ''
    try:
        clean_word = re.sub(r'[^a-z\-]', '', word.strip().lower().replace(' ', '-'))
        if not clean_word:
            return ''

        url = f'https://dictionary.cambridge.org/dictionary/english/{clean_word}'
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 404:
            return ''
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        def_tag = soup.find('div', class_='def ddef_d db')
        if not def_tag:
            return ''

        raw = def_tag.get_text()
        clean = re.sub(r'\s+', ' ', raw).strip().rstrip(':.')
        return clean
    except Exception:
        return ''


def fallback_translate_text(text: str, src: str, dest: str) -> Optional[str]:
    try:
        query = quote_plus(text)
        url = (
            'https://translate.googleapis.com/translate_a/single'
            f'?client=gtx&sl={src}&tl={dest}&dt=t&q={query}'
        )
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and data and isinstance(data[0], list):
            return ''.join([part[0] for part in data[0] if isinstance(part, list) and part])
    except Exception:
        return None
    return None


def translate_text(text: str, src: str, dest: str) -> Optional[str]:
    if not text:
        return None

    if src == dest:
        return text.strip()

    try:
        result = translator.translate(text, src=src, dest=dest)
        return result.text.strip()
    except Exception:
        pass

    return fallback_translate_text(text, src, dest)


def choose_translation(word: str, src: str, dest: str) -> Optional[str]:
    translation = translate_text(word, src=src, dest=dest)
    if translation:
        print(f"Предложенный перевод Google: {translation}")
    else:
        print('Не удалось получить перевод через Google Translate.')

    while True:
        print('\nВыберите действие:')
        if translation:
            print('1) Принять предложенный перевод')
            print('2) Ввести свой перевод')
        else:
            print('1) Ввести свой перевод')
        print('0) Отменить слово')

        choice = input('> ').strip()
        if choice == '0':
            return None
        if translation and choice == '1':
            return translation
        if (translation and choice == '2') or (not translation and choice == '1'):
            custom = input('Введите перевод: ').strip()
            if custom:
                return custom
            print('Пустой перевод. Попробуйте снова.')
            continue
        print('Неверный выбор. Попробуйте снова.')


def choose_definition(word_en: str, word_ru: str) -> str:
    definition_en = fetch_cambridge_definition(word_en)
    definition_ru = None
    if definition_en:
        definition_ru = translate_text(definition_en, src='en', dest='ru')

    print(f"\nСлово: {word_en}")
    print(f"Перевод: {word_ru}\n")

    if definition_en:
        print('Варианты определения:')
        print(f'1) Английское определение: {definition_en}')
        if definition_ru:
            print(f'2) Русский перевод определения: {definition_ru}')
        print('3) Ввести своё определение')
        print('4) Пропустить и сохранить без определения')
    else:
        print('Определение Cambridge не найдено.')
        print('1) Ввести своё определение')
        print('0) Пропустить и сохранить без определения')

    while True:
        choice = input('> ').strip()
        if definition_en:
            if choice == '1':
                return definition_en
            if choice == '2' and definition_ru:
                return definition_ru
            if choice == '3':
                custom = input('Введите своё определение: ').strip()
                return custom
            if choice == '4':
                return ''
        else:
            if choice == '1':
                custom = input('Введите своё определение: ').strip()
                return custom
            if choice == '0':
                return ''
        print('Неверный выбор. Попробуйте снова.')


def add_words_session(words: List[Dict[str, str]]) -> None:
    print('\n=== Добавление слов ===')
    while True:
        lang = input('Введите язык слов (ru/en) или 0 для выхода: ').strip().lower()
        if lang == '0':
            return
        if lang in ('ru', 'en'):
            break
        print('Пожалуйста, введите ru или en.')

    dest = 'en' if lang == 'ru' else 'ru'
    source_text = input('Введите слова через запятую: ').strip()
    items = [clean_word_input(w) for w in source_text.split(',') if w.strip()]
    if not items:
        print('Слова не найдены. Возвращаемся в меню.')
        return

    for raw_word in items:
        print(f'\nОбрабатываю слово: {raw_word}')
        translation = choose_translation(raw_word, src=lang, dest=dest)
        if not translation:
            print(f'Слово "{raw_word}" пропущено.')
            continue

        if lang == 'ru':
            word_ru = raw_word
            word_en = translation
        else:
            word_en = raw_word
            word_ru = translation

        definition = choose_definition(word_en, word_ru)
        words.append({
            'word': word_en,
            'translation': word_ru,
            'definition': definition,
        })
        save_words(words)
        print(f'✅ Сохранено: {word_en} — {word_ru}')

    print('Добавление слов завершено.')


def generate_options(words: List[Dict[str, str]], correct_value: str, field: str, count: int = 3) -> List[str]:
    if not words or not correct_value:
        return []
    all_values = []
    for w in words:
        if field in w and w[field] and str(w[field]).strip() != correct_value:
            value = str(w[field]).strip()
            if len(value) > 1:
                all_values.append(value)
    all_values = list(set(all_values))
    if len(all_values) < count:
        all_values.extend([f'Вариант {i+1}' for i in range(count - len(all_values))])
    random.shuffle(all_values)
    options = [correct_value] + all_values[:count]
    random.shuffle(options)
    return options[:4]


def run_quiz(words: List[Dict[str, str]]) -> None:
    if not words:
        print('Нет сохранённых слов. Сначала добавьте слова.')
        return

    quiz_words = words.copy()
    random.shuffle(quiz_words)
    quiz_words = quiz_words[:min(40, len(quiz_words))]

    questions = []
    translation_words = [w for w in quiz_words if w.get('word') and w.get('translation')][:5]
    for word in translation_words:
        options = generate_options(quiz_words, word['word'], 'word')
        if len(options) >= 4:
            questions.append({
                'type': 'translation',
                'word': word['word'],
                'translation': word['translation'],
                'correct': word['word'],
                'options': options,
            })

    definition_words = [w for w in quiz_words if w.get('word') and w.get('definition') and w['definition'].strip()][len(translation_words):len(translation_words)+5]
    for word in definition_words:
        options = generate_options(quiz_words, word['definition'], 'definition')
        if len(options) >= 4:
            questions.append({
                'type': 'definition',
                'word': word['word'],
                'definition': word['definition'],
                'correct': word['definition'],
                'options': options,
            })

    if len(questions) < 10 and len(quiz_words) > len(translation_words) + len(definition_words):
        remaining_words = quiz_words[len(translation_words) + len(definition_words):]
        for i, word in enumerate(remaining_words):
            if len(questions) >= 10:
                break
            if i % 2 == 0 and word.get('word') and word.get('translation'):
                options = generate_options(quiz_words, word['word'], 'word')
                if len(options) >= 4:
                    questions.append({
                        'type': 'translation',
                        'word': word['word'],
                        'translation': word['translation'],
                        'correct': word['word'],
                        'options': options[:4],
                    })
            elif word.get('word') and word.get('definition') and word['definition'].strip():
                options = generate_options(quiz_words, word['definition'], 'definition')
                if len(options) >= 4:
                    questions.append({
                        'type': 'definition',
                        'word': word['word'],
                        'definition': word['definition'],
                        'correct': word['definition'],
                        'options': options[:4],
                    })

    if not questions:
        print('Недостаточно данных для создания теста. Добавьте больше слов с переводами и определениями.')
        return

    random.shuffle(questions)
    score = 0

    for index, question in enumerate(questions, start=1):
        print(f'\nВопрос {index}/{len(questions)}:')
        if question['type'] == 'translation':
            print(f"Как переводится слово: {question['translation']}")
        else:
            print(f"Что означает слово: {question['word']}")

        for i, option in enumerate(question['options'], start=1):
            display = option if len(option) <= 120 else option[:117] + '...'
            print(f'{i}) {display}')

        while True:
            answer = input('Ваш ответ (номер): ').strip()
            if answer.isdigit() and 1 <= int(answer) <= len(question['options']):
                answer_idx = int(answer) - 1
                break
            print('Введите номер варианта от 1 до', len(question['options']))

        selected = question['options'][answer_idx]
        if selected.strip() == question['correct'].strip():
            print('✅ Верно!')
            score += 1
        else:
            print(f'❌ Неверно. Правильный ответ: {question["correct"]}')

    print('\n=== Результаты теста ===')
    print(f'Правильных ответов: {score} из {len(questions)}')
    print('Спасибо за тренировку!')


def show_words(words: List[Dict[str, str]]) -> None:
    if not words:
        print('Список слов пуст.')
        return
    print('\n=== Сохранённые слова ===')
    for idx, item in enumerate(words, start=1):
        print(f"{idx}. {item.get('word')} — {item.get('translation')}")
        if item.get('definition'):
            print(f"   Определение: {item['definition']}")


def main() -> None:
    print('=== Консольный обучающий бот English-Russian ===')
    words = load_words()
    while True:
        print('\nВыберите действие:')
        print('1) Добавить слова')
        print('2) Пройти тест')
        print('3) Показать сохранённые слова')
        print('0) Выйти')
        command = input('> ').strip()
        if command == '1':
            add_words_session(words)
        elif command == '2':
            run_quiz(words)
        elif command == '3':
            show_words(words)
        elif command == '0':
            print('До свидания!')
            break
        else:
            print('Неверный выбор. Попробуйте снова.')


if __name__ == '__main__':
    main()
