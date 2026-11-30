# Integrasi (main.py, endpoint /chat)

```python
from profanity_filter import check_profanity
from story_prompt import build_system_prompt, in_character_block_reply

# paling awal di endpoint /chat, SEBELUM memanggil Groq dan SEBELUM menyimpan memori/history:
if check_profanity(req.message)["flagged"]:
    return in_character_block_reply(current_emotion_state)
```
- Ganti isi prompt_builder dengan `build_system_prompt(...)`.
- Pastikan format JSON balasan (reply/emotion/trust/stability) sama dengan yang dibaca json_parser & Unity.
- Ubah `data/game_state.json`: protagonist_name "George", wife_name "Claire".
- Filter juga di Unity (opsional) hanya sebagai UX; filter di backend yang utama.
