# Протокол эксперимента A/B (делай строго по порядку)

Цель: сравнить код, который ИИ сгенерирует для функции `evaluate`, при минимальном (A) и расширенном (B) контексте.
Все числа в итоге берутся только из твоих реальных замеров. Подгонять результаты и время нельзя.

## 0. Что должно быть готово до запусков

- [ ] Инфраструктура работает: `pytest tests/dev` проходит везде, кроме `test_evaluate_dev.py` (там заглушка).
- [ ] Оценочные тесты (10 штук) написаны тобой, лежат **вне проекта** в `C:\Users\User\aicapms-eval-private\`, вместе с копиями `helpers.py` и `conftest.py`.
- [ ] Базовый коммит сделан и помечен тегом:
  ```powershell
  git add .
  git commit -m "Baseline prototype (Week 1)"
  git tag baseline-v1
  git rev-parse HEAD        # запиши этот идентификатор в журнал и отчёт ff5a648deb9a9841515788ab2cd86c854c90995a
  ```
- [ ] Тексты контекстов собраны на базовом коммите:
  ```powershell
  python experiment/build_contexts.py
  git add experiment
  git commit -m "Experiment contexts A and B"
  ```
  Если скрипт пишет, что нашёл оценочные тесты внутри проекта, перенеси их наружу и повтори.
- [ ] Часы/таймер под рукой (секундомер на телефоне).

## 1. Правила чистоты (нарушение портит весь эксперимент)

1. Одна и та же модель ИИ и одна и та же версия в обоих запусках. Запиши точное название модели.
2. **Каждый запуск в новом чате**, вне проекта «Диссертация», с выключенной памятью и без ссылок на прошлые чаты. Если можно, используй режим инкогнито / временный чат. В чат вставляй только текст контекста и ничего больше.
3. Используется **только первый ответ**. Никаких «исправь», «а теперь добавь».
4. Оценочные тесты ИИ не видит нигде, ни в этом чате, ни в запусках.
5. Тексты `context_A.md` и `context_B.md` после первого запуска не менять.
6. Всё сохраняется до любых правок: промпт, сырой ответ, исходная реализация.

## 2. Эксперимент A (минимальный контекст)

```powershell
git checkout -b exp-a baseline-v1
mkdir experiment\runs\A
```

1. Открой новый чат (см. правила). Запиши дату, время и название модели.
2. **Запусти таймер «Реализация».**
3. Вставь целиком содержимое `experiment/contexts/context_A.md` одним сообщением и отправь.
4. Сохрани полный ответ как `experiment/runs/A/response_raw.md` и скопируй промпт в `experiment/runs/A/prompt.md`.
5. Код из блока Python вставь в `src/aicapms/evaluate.py` **без единой правки**. **Останови таймер «Реализация»** и запиши минуты.
6. Зафиксируй оригинал:
   ```powershell
   git add src/aicapms/evaluate.py
   git commit -m "Experiment A: original generated evaluate (no edits)"
   git rev-parse HEAD
   ```
7. **Запусти таймер «Проверка».** Прогони оценочные тесты:
   ```powershell
   pytest -c pytest.ini C:\Users\User\aicapms-eval-private -p no:cacheprovider > experiment\runs\A\eval_output.txt
   ```
   Посчитай, сколько тестов прошло. Разбери каждое падение: найди **корневую причину**. Несколько упавших тестов с одной причиной это **один дефект**. Классифицируй каждый дефект по правилам из `docs/hypothesis.md` (Logic / Format / Integration). **Останови таймер «Проверка».**
8. **Запусти таймер «Исправление».** Исправь дефекты сама (ИИ для этого не нужен), пока все оценочные тесты не пройдут. Закоммить:
   ```powershell
   git commit -am "Experiment A: corrected"
   ```
   **Останови таймер «Исправление».** Если дефектов нет, исправление равно 0 минутам.
9. Занеси числа в `experiment/results.json` (раздел `A`).

## 3. Эксперимент B (расширенный контекст)

То же самое, но:

```powershell
git checkout main
git checkout -b exp-b baseline-v1
mkdir experiment\runs\B
```

- Новый чат, **другой**, не тот, где был A.
- Вставляешь `experiment/contexts/context_B.md`.
- Файлы сохраняешь в `experiment/runs/B/`.
- Коммиты называй `Experiment B: ...`.

Папки `experiment/runs/` на ветках не создаются заново: сохраняй их на `main` (переключись на `main`, положи файлы, закоммить), а на ветках `exp-a` и `exp-b` меняется только `evaluate.py`.

## 4. Подсчёт метрик

1. Скопируй `experiment/results_template.json` в `experiment/results.json` и заполни реальными значениями (инструкция по дефектам внутри файла).
2. Запусти:
   ```powershell
   pip install matplotlib      # один раз, для графика
   python experiment/make_results.py
   ```
   Получишь `experiment/results_table.md` (таблица для отчёта) и `experiment/results_chart.png` (график). Скрипт откажется работать, если какое-то число не заполнено.

## 5. Выбор лучшего решения и интеграция

Критерий выбора (запиши его в отчёте): выше TPR; при равенстве меньше дефектов; при равенстве меньше TDT.

```powershell
git checkout main
git checkout exp-a -- src/aicapms/evaluate.py      # или exp-b, смотря какая версия лучше
pytest                                             # dev-тесты: все должны пройти
pytest -c pytest.ini C:\Users\User\aicapms-eval-private -p no:cacheprovider   # оценочные: все должны пройти
python demo.py --evaluate
git add .
git commit -m "Final version: integrate selected evaluate"
git tag final-v1
git push
git push --tags
```

## 6. Что записать в журнал разработки

По записи на каждый из трёх этапов (запуск A, запуск B, исправления) в формате из `docs/dev_log.md`: модель, контекст, три времени, дефекты, решение и способ проверки.
