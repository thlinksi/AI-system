import os, json, csv, time
from datetime import datetime, timedelta
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
st.set_page_config(page_title="BookVocab AI", layout="wide")
base = os.path.dirname(os.path.abspath(__file__))
v_file = os.path.join(base, "vocabulary.csv")
ev_dir = os.path.abspath(os.path.join(base, "..", "evidence"))
os.makedirs(ev_dir, exist_ok=True)
l_file = os.path.join(ev_dir, "run_log.txt")
key = os.getenv("GEMINI_API_KEY")
models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.0-flash"]

if "last_res" not in st.session_state:
    st.session_state.last_res = None
if "last_m" not in st.session_state:
    st.session_state.last_m = ""
if "last_txt" not in st.session_state:
    st.session_state.last_txt = ""

def save_vocab(v_list):
    exists = os.path.isfile(v_file)
    with open(v_file, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["Дата", "Слово / Фраза", "Значення в контексті", "Частина мови", "Приклад"])
        dt = datetime.now().strftime("%Y-%m-%d %H:%M")
        for x in v_list:
            w.writerow([dt, x.get("word", ""), x.get("context_meaning", ""), x.get("part_of_speech", ""), x.get("example", "")])

st.title("BookVocab AI - Помічник для читання англійською")
st.write("Вставте уривок із книги та власний варіант перекладу. Система перевірить точність, пояснить нюанси та поповнить словник.")
if not key:
    st.error("Не знайдено GEMINI_API_KEY у .env")
    st.stop()
client = genai.Client(api_key=key)

def get_res(txt, tr):
    p = f"""Ти — доброзичливий репетитор англійської мови для початківця.
Користувач читає книгу англійською та намагається перекласти уривок українською.
Оригінальний уривок: "{txt}"
Переклад користувача: "{tr}"
Виконай 3 завдання:
1. Оціни переклад користувача (accuracy_score від 1 до 10).
2. Дай короткий фідбек українською мовою: що добре, а де втрачено сенс. Запропонуй природний літературний варіант перекладу.
3. Виділи 5-7 корисних слів або виразів з уривку (word, context_meaning, part_of_speech, example).
Відповідь поверни СУВОРО у форматі JSON:
{{
    "accuracy_score": 8,
    "feedback": "Текст фідбеку...",
    "reference_translation": "Літературний переклад...",
    "vocabulary": [
        {{
            "word": "word",
            "context_meaning": "переклад",
            "part_of_speech": "дієслово",
            "example": "Simple example."
        }}
    ]
}}"""
    err = None
    for m in models:
        try:
            r = client.models.generate_content(
                model=m,
                contents=p,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3)
            )
            return json.loads(r.text), m
        except Exception as e:
            err = e
            if any(c in str(e) for c in ["503", "404", "UNAVAILABLE"]):
                time.sleep(1)
                continue
            raise e
    raise RuntimeError(f"Моделі недоступні: {err}")

def get_word_res(word, txt):
    p = f"""Користувач читає уривок англійською: "{txt}"
Він натиснув на слово "{word}", щоб додати у словник.
Визнач значення слова "{word}" у цьому контексті та поверни СУВОРО JSON:
{{
    "word": "початкова форма",
    "context_meaning": "переклад у контексті",
    "part_of_speech": "частина мови",
    "example": "Simple example."
}}"""
    err = None
    for m in models:
        try:
            r = client.models.generate_content(
                model=m,
                contents=p,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3)
            )
            return json.loads(r.text)
        except Exception as e:
            err = e
            if any(c in str(e) for c in ["503", "404", "UNAVAILABLE"]):
                time.sleep(1)
                continue
            raise e
    raise RuntimeError(f"Моделі недоступні: {err}")
c1, c2 = st.columns(2)
txt_in = c1.text_area("1. Оригінальний уривок англійською:", height=180, placeholder="The rain tapped softly against the windowpane...")
tr_in = c2.text_area("2. Ваш варіант перекладу українською:", height=180, placeholder="Дощ тихо стукав у шибку...")

if st.button("Перевірити переклад і зібрати слова", type="primary"):
    if not txt_in.strip() or not tr_in.strip():
        st.warning("Заповніть обидва поля.")
    else:
        with st.spinner("Аналізую..."):
            try:
                res, m_used = get_res(txt_in, tr_in)
                st.session_state.last_res = res
                st.session_state.last_m = m_used
                st.session_state.last_txt = txt_in
                v_items = res.get("vocabulary", [])
                if v_items:
                    save_vocab(v_items)
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    prev = txt_in[:50].replace("\n", " ") + "..."
                    with open(l_file, "a", encoding="utf-8") as f:
                        f.write(f"[{ts}] SUCCESS ({m_used}) | Уривок: \"{prev}\" | Оцінка: {res['accuracy_score']}/10 | Слів: {len(v_items)}\n")
                    st.toast(f"Додано слів: {len(v_items)}")
            except Exception as e:
                st.error(f"Помилка: {e}")

if st.session_state.last_res:
    res = st.session_state.last_res
    m_used = st.session_state.last_m
    st.divider()
    rc1, rc2 = st.columns([1, 3])
    rc1.metric("Точність", f"{res['accuracy_score']} / 10")
    rc1.caption(f"Модель: {m_used}")
    rc2.subheader("Розбір перекладу")
    rc2.write(res["feedback"])
    rc2.info(f"Еталонний переклад: {res['reference_translation']}")
    st.subheader("Словник уривку")
    v_items = res.get("vocabulary", [])

    if v_items:
        df = pd.DataFrame(v_items)
        df.columns = ["Слово / Фраза", "Значення в контексті", "Частина мови", "Приклад"]
        st.table(df)
    st.write("Натисніть на слово з уривку, щоб додати його у словник:")
    raw_words = "".join(ch if ch.isalpha() or ch in ("'", "-") else " " for ch in st.session_state.last_txt).split()
    unique_words = list(dict.fromkeys([w.strip("'-") for w in raw_words if len(w.strip("'-")) > 2]))
    picked = st.pills("Слова уривку:", unique_words, selection_mode="single", label_visibility="collapsed")

    if picked:
        if st.button(f"Додати слово «{picked}»"):
            with st.spinner("Додаю..."):
                try:
                    w_data = get_word_res(picked, st.session_state.last_txt)
                    save_vocab([w_data])
                    st.success(f"Додано: {w_data['word']} — {w_data['context_meaning']}")
                except Exception as e:
                    st.error(f"Помилка: {e}")
st.divider()
st.subheader("Мій накопичений словник")

if os.path.isfile(v_file):
    df_all = pd.read_csv(v_file)
    if not df_all.empty:
        df_edit = df_all.copy()
        df_edit.insert(0, "Видалити", False)
        edited = st.data_editor(
            df_edit,
            hide_index=True,
            use_container_width=True,
            disabled=["Дата", "Слово / Фраза", "Значення в контексті", "Частина мови", "Приклад"],
            key="vocab_table"
        )
        to_del = edited[edited["Видалити"] == True]
        if not to_del.empty:
            if st.button(f"Видалити обрані ({len(to_del)})"):
                df_keep = edited[edited["Видалити"] == False].drop(columns=["Видалити"])
                df_keep.to_csv(v_file, index=False, encoding="utf-8")
                st.rerun()
    else:
        st.caption("Словник поки порожній.")
else:
    st.caption("Словник поки порожній.")