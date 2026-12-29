# Smart Chat Assistant

A clean, modern chat interface (light and dark themes, serif greeting, sidebar with recent chats). 100% free: open-source libraries + Groq's free API tier. No external fonts/CDNs, so it works on any Wi-Fi.

An AI chatbot built with **Streamlit**, **LangChain** and **Groq** (open-source LLMs).

## Features
- Real-time **streaming** answers, **light and dark mode** (moon button in the sidebar; remembered next time)
- **5 modes**: General Assistant, Study Tutor, Coding Helper, Interview Coach, Summarizer
- **Pictures in, pictures out**
  - Attach JPG / PNG / WebP / GIF with the **＋ button** and ask about them (read by Qwen 3.8, a free vision model on Groq)
  - Say *"draw a ..."* or `/image ...` to generate one (Pollinations.ai FLUX, free); follow up with *"make it nighttime"* to edit
- **Voice in any language**: mic button (Groq Whisper) + spoken replies in the language of the answer. Choose the languages you speak under *Voice & images*; with one language it is forced, with several the app corrects Whisper's look-alike mistakes (e.g. Bangla heard as Hindi)
- **Chat with your documents**: PDF, Word (.docx), TXT, MD, CSV, JSON and code files, with cited sources, plus one-click quick actions (summarize, quiz me, flashcards ...)
- **Web search with sources, like ChatGPT**: in *Auto* mode the app decides by itself when a question needs the web (facts, places, news, prices ...), writes a good search query, reads the top pages, answers with numbered citations [1] [2], and shows the source links and matching pictures under the answer. Searches run in English even if you write Bangla or Banglish, results about similarly named places are filtered out, and if nothing can be found the bot says so instead of guessing. Choose Auto / Always / Off in *Tools & personalization*
- **Follow-up suggestions** after each answer, **custom instructions** ("about you"), saved chats you can **rename / delete**, export as Markdown / JSON
- Friendly error messages, retry / regenerate, long-chat trimming
- 106 automated tests (`pytest`) and a browser QA run (`python tests/ui_check.py`) that checks layout on desktop/laptop/phone and text contrast in both themes

## Setup
```
pip install -r requirements.txt
copy .env.example .env      # then put your free key from console.groq.com in .env
streamlit run final_chatbot.py
```
Run the tests with `python -m pytest`. Layout QA across desktop/laptop/phone sizes: `python tests/ui_check.py`.

## Good to know (free-tier limits)
- **Images:** Pollinations' free tier allows ~1 picture per 45 s *per network*. The app waits automatically and shows a countdown. For a live demo, generate a picture beforehand (it stays in the chat), and avoid spamming image requests. An optional free key in `.env` (`POLLINATIONS_API_KEY`, from enter.pollinations.ai) lifts the limit; it is not required.
- **Privacy:** your image description is sent to Pollinations.ai; audio you record is sent to Groq for transcription. Nothing else leaves your machine except chat text sent to Groq.
- **Mic:** the browser asks for microphone permission the first time. It works on `localhost` (or HTTPS), so present from the same computer that runs the app.
- **Spoken replies** use your browser's voices; if it has none for a language (common for Bangla) the app falls back to Google's free online voice (unofficial, needs internet).
- **Web search** is a free best-effort service and can occasionally return nothing; the chat then answers normally.
- **Models:** the dropdown only lists models Groq currently serves; retired ones are hidden automatically.

## Structure
| File | Purpose |
|---|---|
| `final_chatbot.py` | Streamlit UI |
| `chatbot/llm.py` | model, prompts, streaming, error handling |
| `chatbot/rag.py` | document reading, chunking, retrieval |
| `chatbot/storage.py` | saving/loading/exporting chats |
| `chatbot/images.py` | image intent detection, prompt writing, free image download |
| `chatbot/voice.py` | speech-to-text (Whisper, language correction) and the spoken-reply player |
| `chatbot/attachments.py` | picture upload handling |
| `chatbot/search.py` | web search |
| `chatbot/settings.py` | remembers your preferences (`data/settings.json`) |
| `chatbot/config.py` | models, personas, limits |
| `chatbot/theme.py` | custom CSS theme + greeting |
| `.streamlit/config.toml` | colour theme |
| `tests/ui_check.py`, `tests/qa_server.py` | browser layout QA with a fake model |
| `presentation/` | showcase deck (HTML/PDF/PPTX) and the Bangla speaking script (`python presentation/build_deck.py`, `render.py`, `export_all.py`) |
| `tests/` | unit + UI tests (fake model, no network needed) |

## Demo script
1. Ask a question in *Study Tutor* mode and watch it stream.
2. Press ＋ in the message box, attach a lecture PDF and ask "summarize chapter 2" - open *Sources used*.
3. Click the mic, ask a question out loud and listen to the answer. Then say *"draw a friendly robot teacher"*.
4. Switch to *Interview Coach*, then reopen an older chat from the sidebar.
5. Download the chat as Markdown.
