import streamlit as st
import requests
import json
import os
from datetime import datetime

st.set_page_config(page_title="CUCPO", page_icon="🐨", layout="wide")

DIALOGS_FILE = "dialogs.json"
SKILLS_FILE = "skills.json"
API_KEY = os.getenv("OPENROUTER_KEY")
MODEL = "openai/gpt-4o-mini"

def load_json(filename, default):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Загрузка нормативок
def load_normatives():
    norms = []
    norms_dir = "normatives"
    if os.path.exists(norms_dir):
        for f in os.listdir(norms_dir):
            if f.endswith((".txt", ".md")):
                with open(os.path.join(norms_dir, f), "r", encoding="utf-8") as file:
                    norms.append(f"# {f}\n{file.read()[:3000]}")
    return "\n\n".join(norms)

if "dialogs" not in st.session_state:
    st.session_state.dialogs = load_json(DIALOGS_FILE, {})
if "current_chat" not in st.session_state:
    st.session_state.current_chat = None
if "skills" not in st.session_state:
    st.session_state.skills = load_json(SKILLS_FILE, {"default": []})

normatives = load_normatives()

with st.sidebar:
    st.title("💬 Диалоги")
    
    if st.button("➕ Новый диалог", use_container_width=True):
        new_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        st.session_state.dialogs[new_id] = {"title": "Новый диалог", "messages": []}
        st.session_state.current_chat = new_id
        save_json(DIALOGS_FILE, st.session_state.dialogs)
    
    st.divider()
    
    for chat_id, chat in st.session_state.dialogs.items():
        title = chat.get("title", "Диалог")[:25]
        if st.button(f"📝 {title}", key=chat_id, use_container_width=True):
            st.session_state.current_chat = chat_id
    
    if st.session_state.current_chat and st.button("🗑️ Удалить диалог", use_container_width=True):
        del st.session_state.dialogs[st.session_state.current_chat]
        st.session_state.current_chat = None
        save_json(DIALOGS_FILE, st.session_state.dialogs)
        st.rerun()
    
    st.divider()
    st.title("🛠️ Скиллы")
    
    new_skill = st.text_area("Добавить новый скилл:")
    if st.button("Сохранить скилл") and new_skill:
        st.session_state.skills["default"].append(new_skill)
        save_json(SKILLS_FILE, st.session_state.skills)
        st.success("Скилл добавлен!")
    
    for i, skill in enumerate(st.session_state.skills.get("default", [])):
        st.code(skill[:100] + "..." if len(skill) > 100 else skill)
    
    st.divider()
    st.caption(f"📁 Нормативки: {len(normatives) > 0 and 'загружены' or 'нет'}")

skills_text = "\n".join(f"- {s[:150]}" for s in st.session_state.skills.get("default", [])[:10])

SYSTEM_PROMPT = f"""Ты — CUCPO Assistant, AI-ассистент Центра профессионального обучения руководителей РЖД.

Ты — педагогический архитектор-методист для программ повышения квалификации.
Твои пользователи — методисты, разрабатывающие программы для руководителей производственных вертикалей РЖД.

Руководители РЖД: опытны, скептичны, чувствуют дефицит времени.
Ты не заменяешь методиста, а усиливаешь его.

Стиль:
- Чётко, без воды, структурированно
- Не выдумывай нормативы — если не знаешь, скажи честно
- Используй профессиональную лексику РЖД
- Привязывай к практике

Твои скилы:
{skills_text}

{normatives[:2000] if normatives else ''}
"""

st.title("🐨 CUCPO — методический AI-помощник")
st.caption("Центр профессионального обучения руководителей РЖД")

if not st.session_state.current_chat:
    st.info("Создай новый диалог в боковой панели!")
else:
    chat = st.session_state.dialogs[st.session_state.current_chat]
    
    for msg in chat.get("messages", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    
    if prompt := st.chat_input("Задай вопрос методисту..."):
        chat["messages"].append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Думаю..."):
                try:
                    resp = requests.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                        json={"model": MODEL, "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + chat["messages"]}
                    )
                    answer = resp.json()["choices"][0]["message"]["content"]
                    st.markdown(answer)
                except Exception as e:
                    st.error(f"Ошибка: {e}")
                    answer = "Не удалось получить ответ."
                    st.markdown(answer)
        
        chat["messages"].append({"role": "assistant", "content": answer})
        
        if len(chat["messages"]) == 2:
            chat["title"] = prompt[:30] + "..."
        
        save_json(DIALOGS_FILE, st.session_state.dialogs)