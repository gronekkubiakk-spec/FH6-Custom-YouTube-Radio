# fh6 modS
# FH6 Custom YouTube Radio

Własny kontroler radia z YouTube dla gry **Forza Horizon 6**, obsługiwany bezprzewodowo ze smartfona (Android / iOS) po lokalnej sieci Wi-Fi.

## Funkcje
- Wyszukiwanie utworów z YouTube bezpośrednio w aplikacji na telefonie (bez kopiowania linków)
- Kolejka odtwarzania, pauza, pomijanie utworów oraz suwak głośności na żywo
- Możliwość instalacji jako pełnoekranowa aplikacja (PWA) na ekranie głównym telefonu

## Wymagania i instalacja
1. Zainstaluj **Python 3.10+**, **FFmpeg** oraz **Deno**:
   ```powershell
   winget install Gyan.FFmpeg DenoLand.Deno
   ```
2. Zainstaluj wymagane biblioteki Pythona:
   ```bash
   pip install flask yt-dlp pygame
   ```
3. Uruchom skrypt `fh6_modS.py` i otwórz wyświetlony adres `http://192.168.X.X:5000` w przeglądarce na telefonie.

