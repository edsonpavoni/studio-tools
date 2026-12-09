# Oracle chat page

**Use when:** you want to read the conversation with the Oracle (MsCurator) as a conversation, without the monitor events, tool calls, session reports and recaps that fill her terminal.

`./serve.sh` → http://localhost:8891 (refreshes itself every 15 s, scrolls to the latest line).

What it shows, in time order:
- 🎙 what you said by AirPods (from `~/.cache/oracle_inbox.txt`, noise lines dropped)
- what you typed to her (from her session transcript)
- 🔊 every line she spoke in your ear (gold bar)
- her full on-screen reply when you typed to her

Source: `chat_server.py`. The session id is at the top of it; change it if the Oracle moves to a new session.
