# THIS WAS FULLY WRITTEN BY AI

import datetime as dt
import json
import os
import re
import sys
import time
from typing import Any

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv


GENIUS_API_BASE = "https://api.genius.com"
ARTIST_NAME = "Current 93"
OUTPUT_FILE = "current93_lyrics.jsonl"

# Load .env from the current working directory/project root.
# override=True ensures .env values take precedence over any shell env vars.
load_dotenv(override=True)


def require_token() -> str:
	token = os.getenv("GENIUS_ACCESS_TOKEN", "").strip()
	if not token:
		raise RuntimeError(
			"Missing GENIUS_ACCESS_TOKEN. Set it in your environment before running."
		)
	return token


def genius_get(path: str, token: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
	url = f"{GENIUS_API_BASE}{path}"
	headers = {"Authorization": f"Bearer {token}"}
	response = requests.get(url, headers=headers, params=params, timeout=30)
	response.raise_for_status()
	return response.json()


def find_artist_id(token: str, artist_name: str) -> int:
	data = genius_get("/search", token, params={"q": artist_name})
	hits = data.get("response", {}).get("hits", [])

	for hit in hits:
		result = hit.get("result", {})
		primary_artist = result.get("primary_artist", {})
		name = str(primary_artist.get("name", "")).strip().lower()
		if name == artist_name.lower():
			return int(primary_artist["id"])

	if hits:
		first = hits[0].get("result", {}).get("primary_artist", {})
		if "id" in first:
			return int(first["id"])

	raise RuntimeError(f"Could not find artist id for '{artist_name}'.")


def get_all_artist_songs(token: str, artist_id: int) -> list[dict[str, Any]]:
	songs: list[dict[str, Any]] = []
	page = 1

	while True:
		data = genius_get(
			f"/artists/{artist_id}/songs",
			token,
			params={"per_page": 50, "page": page, "sort": "title"},
		)
		response = data.get("response", {})
		page_songs = response.get("songs", [])
		if not page_songs:
			break

		songs.extend(page_songs)
		next_page = response.get("next_page")
		if not next_page:
			break
		page = int(next_page)

	filtered: list[dict[str, Any]] = []
	for song in songs:
		pa = song.get("primary_artist", {})
		if str(pa.get("name", "")).strip().lower() == ARTIST_NAME.lower():
			filtered.append(song)

	return filtered


def fetch_song_details(token: str, song_id: int) -> dict[str, Any]:
	"""Fetch year and album from /songs/:id."""
	data = genius_get(f"/songs/{song_id}", token)
	song = data.get("response", {}).get("song", {})

	year = None
	rdc = song.get("release_date_components")
	if isinstance(rdc, dict):
		year = rdc.get("year")

	album = None
	album_obj = song.get("album")
	if isinstance(album_obj, dict):
		album = album_obj.get("name")

	return {"year": year, "album": album}


def scrape_lyrics(song_url: str) -> str | None:
	"""Scrape lyrics from a Genius song page using three fallback strategies."""
	headers = {
		"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
		"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
		"Accept-Language": "en-US,en;q=0.5",
		"Referer": "https://genius.com/",
	}
	response = requests.get(song_url, headers=headers, timeout=30)
	if response.status_code != 200:
		return None

	html = response.text
	soup = BeautifulSoup(html, "html.parser")

	# Strategy 1: current Genius structure — data-lyrics-container divs.
	containers = soup.find_all("div", attrs={"data-lyrics-container": "true"})
	if containers:
		lines: list[str] = []
		for container in containers:
			for br in container.find_all("br"):
				br.replace_with("\n")
			lines.append(container.get_text(separator=""))
		lyrics = "\n".join(lines).strip()
		if lyrics:
			return lyrics

	# Strategy 2: lyrics embedded in window.__PRELOADED_STATE__ JSON.
	for script in soup.find_all("script"):
		if not script.string:
			continue
		m = re.search(
			r'window\.__PRELOADED_STATE__\s*=\s*JSON\.parse\([\'"](.+?)[\'"]\)',
			script.string,
			re.DOTALL,
		)
		if m:
			try:
				raw = m.group(1).encode("utf-8").decode("unicode_escape")
				state = json.loads(raw)
				for song_data in state.get("entities", {}).get("songs", {}).values():
					lyrics = song_data.get("lyrics", {}).get("body", {}).get("plain", "")
					if lyrics:
						return lyrics.strip()
			except Exception:
				pass

	# Strategy 3: older Genius structure — class="lyrics" or Lyrics__Root.
	div = soup.find("div", class_=re.compile(r"^lyrics$|Lyrics__Root"))
	if div:
		for br in div.find_all("br"):
			br.replace_with("\n")
		lyrics = div.get_text(separator="").strip()
		if lyrics:
			return lyrics

	return None


def main() -> int:
	try:
		token = require_token()
		artist_id = find_artist_id(token, ARTIST_NAME)
		print(f"Artist ID: {artist_id}")

		songs = get_all_artist_songs(token, artist_id)
		print(f"Songs to process: {len(songs)}")

		saved = 0
		skipped = 0

		with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
			for i, song in enumerate(songs, 1):
				song_id = song.get("id")
				title = song.get("title", "").strip()
				url = song.get("url", "")

				print(f"[{i}/{len(songs)}] {title} ...", end=" ", flush=True)

				# Fetch year + album from the API.
				try:
					details = fetch_song_details(token, song_id or 0)
					time.sleep(0.3)
				except Exception:
					details = {"year": None, "album": None}

				# Scrape lyrics from the song page.
				lyrics = None
				if url:
					try:
						lyrics = scrape_lyrics(url)
						time.sleep(0.3)
					except Exception:
						lyrics = None

				if not lyrics:
					print("no lyrics, skipped.")
					skipped += 1
					continue

				record = {
					"id": song_id,
					"title": title,
					"album": details["album"],
					"year": details["year"],
					"url": url,
					"lyrics": lyrics,
					"retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
				}
				f.write(json.dumps(record, ensure_ascii=False) + "\n")
				saved += 1
				print(f"saved. (album: {details['album']}, year: {details['year']})")

		print(f"\nDone. Saved: {saved} | Skipped (no lyrics): {skipped}")
		print(f"Output: {OUTPUT_FILE}")
		return 0    

	except Exception as exc:
		print(f"Error: {exc}", file=sys.stderr)
		return 1


if __name__ == "__main__":
	raise SystemExit(main())
