CinemaHub NOVA 4.0
Mac: Terminal -> cd ~/Downloads/CinemaHub_NOVA
python3 -m pip install -r requirements.txt
python3 app.py
http://127.0.0.1:8081
Admin password printed in Terminal at startup. Optional CINEMA_ADMIN_PASSWORD environment variable sets a fixed password.
PDF_Tickets: automatic PDF files; downloaded PDF is regenerated with current payment status. All payments are simulated. Use fictional customer details.
Public temporary demo: install cloudflared from https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ then run in a separate Terminal: cloudflared tunnel --url http://localhost:8081 . Share the generated HTTPS URL. Both processes must stay running. Do not use real personal data. Not production-hardened.
Trailers link to YouTube official-trailer search; posters from TMDB, internet required. CSS 3D effects, not a 3D engine. Schedule is a demo timetable generated on launch for 7 days. Discount categories and promo codes can be combined. WEEKEND20 and FAMILY15 are demo codes without date/group restrictions. New archive has separate database; previous user orders are not imported.

GALAXY 5.0: Cinema Food, Cinema Quest, Cinema Vision.
Тағамды билетпен бірге сатып алу; әкімші код арқылы беруді растайды.
Ойын профилі осы браузерде сақталады. 100 ұпай = бір реттік 10% жеңілдік.
Vision — шартты өлшемдерге негізделген перспективалық модель.

GALAXY 5.1: жаңа навигация.

5.2: Кинобар жаңа дизайн. http://127.0.0.1:8082
Тағам фотосурет стиліндегі иллюстрациялар бекітілген AI макетінен алынды, жергілікті static/food ішінде.
