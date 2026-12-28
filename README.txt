MUSIC LYRICS (Windows)

First time:   py -m pip install -r requirements.txt pyinstaller
Try it:       py main.py
Build app:    py -m PyInstaller --noconfirm --windowed --name "Music Lyrics" --icon icon.ico --add-data "web;web" --add-data "align.py;." --add-data "core;core" --collect-all webview --collect-all winrt main.py
Your app:     dist\Music Lyrics\Music Lyrics.exe

Offline use:  put songs named "Artist - Title.mp3" in your Music\Loved folder,
              keep the app open in Online mode for a minute (it saves by itself), then use Offline.

FILES
main.py            starts the app
core\players.py    reads Spotify / Windows media controls
core\matching.py   decides if lyrics belong to your song
core\online.py     lyrics and cover downloads
core\store.py      your songs and saved data
core\state.py      what is playing now
core\server.py     connects the window to Python
web\               how it looks (index.html, style.css, app.js, effects.js)
