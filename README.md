# Mirza Clipboard — Setup

Cinema-editing-inspired YouTube clip downloader, with login/signup and a filmstrip-style range picker.

## Zaroorat (ek baar install karni hai)

1. **Python 3.10+**
2. **FFmpeg**:
   - Windows: https://www.gyan.dev/ffmpeg/builds/ se download karein, `bin` folder PATH mein add karein.
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`

## Local chalane ka tareeqa

```bash
cd yt-clip-tool
pip install -r requirements.txt
python app.py
```

Browser mein `http://127.0.0.1:5000` kholein — pehle sign up karna hoga, phir login.

## Deploy (Render.com, free)

1. Is folder ko GitHub repo mein push karein.
2. render.com par account banayein, "New Web Service" → apni repo select karein.
3. Render khud `Dockerfile` detect kar lega — kuch aur config nahi chahiye.
4. **Environment variable add karein**: `SECRET_KEY` = koi bhi random lambi string (login sessions secure rakhne ke liye).
5. Free plan select karke Deploy dabayein — 3-5 minute mein live URL mil jayega.
6. Wahi URL Android browser mein khol lein, chahen to "Add to Home Screen" kar lein.

## Zaroori note

- User signup/login local SQLite database (`users.db`) mein store hota hai — passwords hashed hote hain, plain text mein nahi.
- Tool poora video download nahi karta — sirf selected portion fetch hota hai (yt-dlp ke `download_ranges` se).
- Public launch se pehले: Render free tier par disk data restart par reset ho sakta hai — agar users permanently save karne hain to Render ka paid "Persistent Disk" ya ek proper database (Postgres) add karni hogi. Abhi ye chhote/personal scale ke liye taiyar hai.
