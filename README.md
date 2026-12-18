# Vitrina

A Telegram bot for small Instagram and Telegram sellers in Uzbekistan.
Send a phone photo of a product and get back professional ad photos, a short promo video and a ready caption in Uzbek and Russian.

Built at the Zero to One hackathon (Founders Hub, Tashkent, 18–20 December 2026). All code in this repository was written during the event.

## Run locally

1. Copy `.env.example` to `.env` and fill in `BOT_TOKEN`, `HF_API_KEY_ID`, `HF_API_KEY_SECRET`, `GEMINI_API_KEY`. Put your Telegram id (send `/id` to the bot) in `ADMIN_IDS`.
2. `uv sync`
3. `uv run python -m vitrina`

Admin commands: `/stats` (users, packs, videos), `/give <user_id> <packs>` (add paid packs).

## Website

The landing page is plain HTML/CSS/JS in `docs/` (no build step). Preview it with
`python3 -m http.server -d docs 8765` and open http://localhost:8765. GitHub Pages serves it from the `docs/` folder.
Links to the bot use `?start=site`, so `/stats` shows how many users came from the website.
