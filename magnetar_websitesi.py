#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MAGNETAR #10205  ·  the team website, in one Python file
=========================================================

FIRST Robotics Competition team of İzmir Özel Türk Koleji, İzmir, Türkiye.

The whole site (text in English and Turkish, styles, the WebGL neutron star and
the web server) lives in this file. It needs nothing but Python 3.8 or newer.

RUN IT
    python magnetar_websitesi.py              start the site and open it in your browser
    python magnetar_websitesi.py --dev        the same, restarting whenever this file is saved
    python magnetar_websitesi.py --port 5000  choose another port
    python magnetar_websitesi.py --lan        make it reachable from other devices on your network
    python magnetar_websitesi.py --export out write a static copy (out/index.html + assets) for any web host
    python magnetar_websitesi.py --check      build the page and report anything that is missing

FILES NEXT TO THIS ONE
    magnetar_assets/          photos, sponsor logos and fonts. The site still works without this
                              folder (the logo is embedded below), it just shows fewer pictures.
    magnetar_messages.jsonl   created automatically: one line per message sent through the contact form.

PUT IT ONLINE (PythonAnywhere, where the previous site is hosted)
    1. Upload this file and the magnetar_assets folder, e.g. to /home/<you>/magnetar/
    2. Web tab: open your web app (or "Add a new web app" > "Manual configuration" > Python 3)
    3. Replace the contents of its WSGI configuration file with:
           import sys
           sys.path.insert(0, "/home/<you>/magnetar")
           from magnetar_websitesi import application
    4. (optional, faster) Static files:  URL /assets/  ->  /home/<you>/magnetar/magnetar_assets/
    5. Press "Reload". Old addresses such as /aboutus or /projectDetails/17 keep working.

EDIT IT
    All the words, numbers, sponsors, projects and photos are in section 2, "CONTENT".

Map of this file
    1. SETTINGS      2. CONTENT       3. RENDERING     4. STYLES (CSS)
    5. SCRIPT (JS)   6. SERVER        7. EMBEDDED LOGO 8. COMMAND LINE
"""

import argparse
import base64
import datetime
import gzip
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs

__version__ = "2.0"

# ══════════════════════════════════════════════════════════════════════════════
#  1. SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

# The public address of the site, used for link previews, the sitemap and search engines.
SITE_URL = "https://www.magnetar10205.com"

HERE = Path(__file__).resolve().parent
ASSET_DIR = HERE / "magnetar_assets"                 # photos, logos, fonts
MESSAGES_FILE = HERE / "magnetar_messages.jsonl"     # contact form inbox

DEFAULT_HOST = "127.0.0.1"                            # only this computer; use --lan to share
DEFAULT_PORT = 8000

# Contact form limits: at most this many messages per visitor in the given number of minutes.
MESSAGE_LIMIT, MESSAGE_WINDOW_MIN = 5, 10


# ══════════════════════════════════════════════════════════════════════════════
#  2. CONTENT  —  everything a visitor reads lives in this section.
#
#  HOW TO EDIT
#  • Every text is written twice:  T("English text", "Türkçe metin").
#  • Plain text only. A few marks are understood inside any text:
#        **bold**      ^superscript^      [link text](https://example.com)
#    and a blank line starts a new paragraph in the longer texts.
#  • To add a sponsor, project, news item or photo: copy an existing entry in
#    the list below and change its values. Image files go into the folder
#    "magnetar_assets/img" that sits next to this file.
#  • Save the file and restart it (or just reload the page while it is running
#    with --dev) to see the change.
# ══════════════════════════════════════════════════════════════════════════════


def T(en, tr):
    """A piece of text in both site languages."""
    return {"en": en, "tr": tr}


TEAM = {
    "name": "Magnetar",
    "number": 10205,
    "school": T("İzmir Özel Türk Koleji", "İzmir Özel Türk Koleji"),
    "school_short": "İTK",
    "city": T("İzmir, Türkiye", "İzmir, Türkiye"),
    "rookie_year": 2025,
    # The team's slogan is English in both languages; the Turkish line is shown as a gloss.
    "slogan": ("CREATIVE MINDS,", "ENDURING TOMORROW"),
    "slogan_gloss": T("", "Yaratıcı zihinler, kalıcı yarınlar"),
    "lead": T(
        "We are Magnetar, the FIRST Robotics Competition team of İzmir Özel Türk Koleji: "
        "run entirely by students, and named after the most powerful magnets in the universe.",
        "Biz Magnetar'ız: İzmir Özel Türk Koleji'nin, tamamen öğrenciler tarafından yürütülen "
        "FIRST Robotics Competition takımı. Adımızı evrenin en güçlü mıknatıslarından alıyoruz.",
    ),
    "description": T(
        "Magnetar #10205 is the student-run FIRST Robotics Competition team of İzmir Özel Türk Koleji "
        "in İzmir, Türkiye. Rookie All Star 2025.",
        "Magnetar #10205, İzmir Özel Türk Koleji'nin tamamen öğrenciler tarafından yürütülen "
        "FIRST Robotics Competition takımıdır. 2025 Rookie All Star.",
    ),
}

# Where the team can be reached. Leave a value empty ("") to hide it on the site.
CONTACT = {
    "email": "",                                             # e.g. "team@example.com"
    "instagram": "https://www.instagram.com/magnetar.10205/",
    "youtube": "https://www.youtube.com/@Magnetar10205",
    "tiktok": "https://www.tiktok.com/@magnetar10205",
    "linkedin": "https://www.linkedin.com/company/magnetar10205",
    "github": "https://github.com/Magnetar10205",
    "x": "",
    "campus": T("İzmir Özel Türk Koleji · Bahattin Tatış Campus", "İzmir Özel Türk Koleji · Bahattin Tatış Kampüsü"),
    "address": T("Mithatpaşa Cad. No: 687–689, 35280 Köprü, Konak / İzmir, Türkiye",
                 "Mithatpaşa Cad. No: 687–689, 35280 Köprü, Konak / İzmir"),
    "lat": 38.403938, "lon": 27.098662,
    "maps_url": "https://www.google.com/maps/search/?api=1&query=38.403938,27.098662",
    "school_url": "https://www.ozelturkkoleji.com/",
    "tba_url": "https://www.thebluealliance.com/team/10205",
    "first_url": "https://frc-events.firstinspires.org/team/10205",
}

# The headline numbers under the opening view.
STATS = [
    {"value": 2025, "plain": True, "label": T("Rookie season", "Çaylak sezonu")},
    {"value": 50, "label": T("Students", "Öğrenci")},
    {"value": 12, "label": T("Mentor teachers", "Mentör öğretmen")},
    {"value": 4, "label": T("İTK campuses, one team", "İTK kampüsü, tek takım")},
    {"value": 12, "suffix": "+", "label": T("Community projects", "Toplum projesi")},
]

ABOUT = {
    "kicker": T("Who we are", "Biz kimiz"),
    "title": T("A robotics team run entirely by students.", "Tamamen öğrencilerin yürüttüğü bir robotik takımı."),
    "body": T(
        "Magnetar brings together 50 young people who are passionate about technology and engineering, "
        "and the mentors who guide us. We act with a team spirit that fosters innovation, promotes STEM "
        "and sharpens problem-solving skills.\n\n"
        "The team was founded in 2024 by students and teachers from four İzmir Özel Türk Koleji campuses: "
        "Bahattin Tatış, Büyükçiğli, Bornova and Manisa. At our very first regional, in March 2025, we were "
        "named **Rookie All Star**. Since the 2026–27 season the name has a younger sibling too: FIRST Tech "
        "Challenge team #38076 Magnetar, from our school's middle school.\n\n"
        "A season is more than a robot. Alongside design, wiring and code we run workshops for children, "
        "visit foundations and schools, clean beaches and publish our own science journal, because "
        "engineering only matters when it reaches people.",
        "Magnetar; teknoloji ve mühendisliğe tutkuyla bağlı 50 genci ve bize yol gösteren mentörlerimizi "
        "bir araya getirir. İnovasyonu besleyen, STEM'i yaygınlaştıran ve problem çözme becerilerini "
        "geliştiren bir takım ruhuyla hareket ederiz.\n\n"
        "Takımımız, 2024'te İzmir Özel Türk Koleji'nin dört kampüsünden (Bahattin Tatış, Büyükçiğli, Bornova "
        "ve Manisa) öğrenci ve öğretmenlerin ortak çalışmasıyla kuruldu. Mart 2025'te, katıldığımız ilk "
        "bölgesel yarışmada **Rookie All Star** ödülünü kazandık. 2026–27 sezonundan itibaren adımızı taşıyan "
        "bir kardeşimiz de var: okulumuzun ortaokulundan FIRST Tech Challenge takımı #38076 Magnetar.\n\n"
        "Bizim için bir sezon, robottan ibaret değil. Tasarım, elektronik ve yazılımın yanında çocuklar "
        "için atölyeler düzenliyor, vakıfları ve okulları ziyaret ediyor, kıyıları temizliyor ve kendi "
        "bilim dergimizi yayımlıyoruz; çünkü mühendislik, insanlara ulaştığında anlam kazanır.",
    ),
    "photo": "team-2026",
    "photo_caption": T("Team Magnetar on the steps of Uşakizade Mansion, 2026 season", "Magnetar takımı Uşakizade Köşkü'nün merdivenlerinde, 2026 sezonu"),
    "vision_title": T("Our vision", "Vizyonumuz"),
    "vision": T(
        "To be recognised as a leading team in both national and international robotics arenas, and to "
        "inspire the engineers of the future by reaching ever broader platforms.\n\n"
        "We aim for global, sustainable success by nurturing people in STEM who possess 21st-century "
        "skills, who follow technological innovation and use it effectively in their projects. Keeping "
        "the team itself sustainable is one of our primary goals: students trained with the Magnetar "
        "discipline pass their experience on to the generations that follow.",
        "Ulusal ve uluslararası robotik arenalarında öncü bir takım olarak tanınmak ve daha geniş "
        "platformlara ulaşarak geleceğin mühendislerine ilham vermek.\n\n"
        "21. yüzyıl becerilerine sahip, teknolojik yenilikleri takip eden ve bunları projelerinde etkin "
        "biçimde kullanan STEM bireyleri yetiştirerek küresel ve sürdürülebilir bir başarıyı hedefliyoruz. "
        "Takımın sürdürülebilirliği de öncelikli hedeflerimizden biri: Magnetar disipliniyle yetişen "
        "öğrencilerimiz, deneyimlerini kendilerinden sonraki nesillere aktarır.",
    ),
    "mission_title": T("Our mission", "Misyonumuz"),
    "mission": T(
        "To make STEM accessible to everyone, without discrimination, by raising interest in technology "
        "and engineering at a young age.\n\n"
        "We use the FRC platform to develop analytical thinking, problem-solving and collaboration. Our "
        "goal is to reach the highest level of success in every competition while contributing to our "
        "community and our future, by raising awareness of science, technology, engineering and "
        "mathematics within the scope of 21st-century skills.",
        "Teknoloji ve mühendisliğe duyulan ilgiyi küçük yaşlarda artırarak STEM'i, hiçbir ayrım "
        "gözetmeksizin herkes için erişilebilir kılmak.\n\n"
        "FRC platformunu analitik düşünme, problem çözme ve iş birliği becerilerini geliştirmek için "
        "kullanıyoruz. Hedefimiz; her yarışmada en üst düzeyde başarıya ulaşırken, 21. yüzyıl becerileri "
        "kapsamında bilim, teknoloji, mühendislik ve matematik alanlarında farkındalık yaratarak "
        "topluma ve geleceğe katkı sağlamak.",
    ),
}

# Team structure: two "poles", three sub-teams each.
STRUCTURE = {
    "kicker": T("Team structure", "Takım yapısı"),
    "title": T("Two poles, one field.", "İki kutup, tek alan."),
    "intro": T(
        "A magnet has two poles and neither works alone. Magnetar is organised the same way: one half "
        "builds the robot, the other half carries what we do to the world.",
        "Bir mıknatısın iki kutbu vardır ve hiçbiri tek başına çalışmaz. Magnetar da böyle örgütlenir: "
        "bir yarımız robotu inşa eder, diğer yarımız yaptıklarımızı dünyaya taşır.",
    ),
    "poles": [
        {
            "id": "mechanics",
            "name": T("Mechanics", "Mekanik"),
            "tag": T("North pole · the robot", "Kuzey kutbu · robot"),
            "teams": [
                {"id": "cad", "name": T("CAD & Mechanics", "CAD ve Mekanik"), "text": T(
                    "The CAD team designs the robot's structure and components with advanced 3D modelling "
                    "software. Their detailed blueprints guide the mechanics and electronics teams, so that "
                    "every part is optimised for performance in competition.",
                    "CAD ekibi, robotun yapısını ve parçalarını gelişmiş 3B modelleme yazılımlarıyla tasarlar. "
                    "Hazırladıkları ayrıntılı teknik çizimler mekanik ve elektronik ekiplerine yol gösterir; "
                    "böylece her parça yarışma performansı için en iyi hâline getirilir.")},
                {"id": "electronics", "name": T("Electronics", "Elektronik"), "text": T(
                    "The Electronics team integrates sensors, motors and control systems so that the robot "
                    "operates efficiently. Their collaboration with the other teams is what makes the robot "
                    "reliable on the field.",
                    "Elektronik ekibi; sensörleri, motorları ve kontrol sistemlerini bir araya getirerek robotun "
                    "verimli çalışmasını sağlar. Diğer ekiplerle kurdukları iş birliği, robotu sahada güvenilir "
                    "kılan şeydir.")},
                {"id": "programming", "name": T("Programming", "Yazılım"), "text": T(
                    "The Programming team develops the software that controls the robot, from autonomous "
                    "routines to driver control. They work closely with Electronics and keep refining the "
                    "robot's behaviour through rigorous testing.",
                    "Yazılım ekibi, otonom görevlerden sürücü kontrolüne kadar robotu yöneten yazılımı geliştirir. "
                    "Elektronik ekibiyle yakın çalışır; titiz testlerle robotun davranışını sürekli iyileştirir.")},
            ],
        },
        {
            "id": "pr",
            "name": T("Public Relations", "Halkla İlişkiler"),
            "tag": T("South pole · the reach", "Güney kutbu · etki"),
            "teams": [
                {"id": "srp", "name": T("Social Responsibility", "Sosyal Sorumluluk"), "text": T(
                    "The SRP team runs our community initiatives and sustainability projects, from "
                    "environmental conservation to educational programmes. Their goal is to make a positive "
                    "impact and to encourage others to contribute too.",
                    "SRP ekibi; çevre korumadan eğitim programlarına uzanan toplumsal girişimlerimizi ve "
                    "sürdürülebilirlik projelerimizi yürütür. Amaçları olumlu bir etki yaratmak ve başkalarını "
                    "da katkı sunmaya teşvik etmektir.")},
                {"id": "sponsorship", "name": T("Sponsorship", "Sponsorluk"), "text": T(
                    "Magnetar #10205 depends on sponsors who provide vital resources: financial support, "
                    "components and mentorship. This team builds and looks after those partnerships.",
                    "Magnetar #10205; maddi destek, malzeme ve mentörlük gibi hayati kaynakları sağlayan "
                    "sponsorlarına dayanır. Bu ekip, söz konusu iş birliklerini kurar ve sürdürür.")},
                {"id": "media", "name": T("Media & Promotion", "Medya ve Tanıtım"), "text": T(
                    "This team showcases Magnetar's work and events on social media and other platforms, to "
                    "raise awareness of STEM and to connect with people who share our passion for innovation.",
                    "Bu ekip, Magnetar'ın çalışmalarını ve etkinliklerini sosyal medyada ve diğer platformlarda "
                    "görünür kılar; STEM farkındalığını artırmayı ve inovasyon tutkumuzu paylaşan insanlarla "
                    "bağ kurmayı hedefler.")},
            ],
        },
    ],
}


# ── Seasons ───────────────────────────────────────────────────────────────────
# Results are taken from FIRST's official event pages (frc-events.firstinspires.org).
# A match is (number, our alliance colour, our score, opponent score, partners, opponents).
# Set SHOW_MATCH_LOG = False to hide the per-match charts and keep only the headline results.
SHOW_MATCH_LOG = True

SEASONS_INTRO = {
    "kicker": T("Seasons", "Sezonlar"),
    "title": T("Our light curve so far.", "Bugüne kadarki ışık eğrimiz."),
    "intro": T(
        "Astronomers read a star through its light curve: brightness plotted against time, pulse after "
        "pulse. Ours started in 2025. Every bar below is one qualification match.",
        "Gök bilimciler bir yıldızı ışık eğrisinden okur: zamana karşı parlaklık, atım atım. Bizimki 2025'te "
        "başladı. Aşağıdaki her çubuk bir sıralama maçını gösterir.",
    ),
}

SEASONS = [
    {
        "year": 2025,
        "game": "REEFSCAPE",
        "game_full": "REEFSCAPE℠ presented by Haas",
        "status": "done",
        "headline": T("Rookie All Star at our very first regional.", "İlk bölgesel yarışmamızda Rookie All Star."),
        "summary": T(
            "Our debut. In REEFSCAPE, alliances scored coral, harvested algae and climbed onto the barge before "
            "time ran out. We travelled to İstanbul for the Haliç Regional, a field of 50 teams from six "
            "countries, won more qualification matches than we lost, and came home with the "
            "**Rookie All Star Award**.",
            "İlk sezonumuz. REEFSCAPE'te ittifaklar süre dolmadan mercan yerleştirdi, yosun topladı ve mavnaya "
            "tırmandı. Altı ülkeden 50 takımın yarıştığı Haliç Regional için İstanbul'a gittik; sıralama "
            "maçlarını galibiyet ağırlıklı tamamladık ve **Rookie All Star Ödülü** ile döndük.",
        ),
        "event": {
            "name": "Haliç Regional",
            "place": T("İstanbul Fuar Merkezi, İstanbul", "İstanbul Fuar Merkezi, İstanbul"),
            "dates": T("7–9 March 2025", "7–9 Mart 2025"),
            "url": "https://frc-events.firstinspires.org/2025/team/10205",
        },
        "record": (5, 4, 0), "rank": 35, "field": 50,
        "awards": [T("Rookie All Star Award", "Rookie All Star Ödülü")],
        "matches": [
            (8, "blue", 41, 73, (2905, 8759), (9021, 6429, 10202)),
            (14, "blue", 46, 25, (9523, 10185), (8056, 9025, 8759)),
            (21, "red", 56, 46, (8209, 10549), (9497, 10234, 9694)),
            (26, "red", 43, 81, (9690, 8308), (9231, 10396, 7298)),
            (39, "red", 47, 25, (9077, 10261), (6988, 9464, 8182)),
            (49, "red", 41, 65, (4191, 9464), (10542, 9070, 7672)),
            (56, "red", 51, 50, (9468, 9583), (10321, 10230, 10234)),
            (67, "blue", 106, 88, (6417, 7050), (6838, 7758, 9247)),
            (74, "blue", 51, 84, (8760, 10234), (9502, 6417, 7444)),
        ],
        "photo": "team-halic-2025",
        "photo_caption": T("Haliç Regional, İstanbul, March 2025", "Haliç Regional, İstanbul, Mart 2025"),
    },
    {
        "year": 2026,
        "game": "REBUILT",
        "game_full": "REBUILT™ presented by Haas",
        "status": "done",
        "headline": T("A harder second year, and a wider reach.", "Daha zorlu bir ikinci yıl, daha geniş bir etki."),
        "summary": T(
            "Back in İstanbul for the Marmara Regional. In REBUILT, alliances scored fuel, crossed obstacles "
            "and climbed the tower. On the field the results were tougher than in our rookie year. Around the "
            "field the season kept growing: **MagneTalks** brought scientists and industry professionals to "
            "campus, we built our own scouting app, and we translated the season's official game videos into "
            "Turkish for every team that needed them.",
            "Marmara Regional için yeniden İstanbul'daydık. REBUILT'te ittifaklar yakıt topladı, engelleri aştı "
            "ve kuleye tırmandı. Sahadaki sonuçlar çaylak yılımıza göre daha zorluydu. Sahanın çevresinde ise "
            "sezon büyümeye devam etti: **MagneTalks** bilim insanlarını ve sektör profesyonellerini kampüse "
            "getirdi, kendi scouting uygulamamızı geliştirdik ve sezonun resmî oyun videolarını ihtiyaç duyan "
            "tüm takımlar için Türkçeye çevirdik.",
        ),
        "event": {
            "name": "Marmara Regional",
            "place": T("Ataköy Atletizm Salonu, İstanbul", "Ataköy Atletizm Salonu, İstanbul"),
            "dates": T("28–30 March 2026", "28–30 Mart 2026"),
            "url": "https://frc-events.firstinspires.org/2026/team/10205",
        },
        "record": (3, 6, 0), "rank": 38, "field": 43,
        "awards": [],
        "matches": [
            (2, "red", 45, 106, (9043, 7742), (6038, 7466, 9468)),
            (8, "red", 51, 64, (11120, 10132), (7086, 9468, 11000)),
            (15, "blue", 44, 50, (9468, 5655), (9451, 8209, 10598)),
            (24, "blue", 40, 325, (10999, 9231), (8153, 8595, 9025)),
            (34, "red", 80, 67, (10234, 10185), (8056, 9043, 9020)),
            (41, "blue", 103, 56, (11240, 10959), (11120, 10947, 10234)),
            (48, "red", 59, 432, (10598, 10947), (11216, 10502, 10131)),
            (57, "blue", 128, 47, (6941, 8795), (5665, 9026, 10953)),
            (63, "blue", 34, 48, (11000, 9026), (10999, 10959, 10185)),
        ],
        "photo": "team-2026",
        "photo_caption": T("The 2026 team on the steps of Uşakizade Mansion", "2026 takımı, Uşakizade Köşkü'nün merdivenlerinde"),
    },
    {
        "year": 2027,
        "game": "BIOCORE",
        "game_full": "BIOCORE™ presented by Haas",
        "status": "upcoming",
        "headline": T("The season comes home to İzmir.", "Sezon, İzmir'e geliyor."),
        "summary": T(
            "BIOCORE is still under wraps: FIRST reveals the game at Kickoff on 9 January 2027. This time we "
            "are a Kickoff host ourselves, welcoming teams to Atatürk's House, Uşakizade Mansion, on our own "
            "campus. And in April we compete on home ground, at the **İzmir Regional**: the first FRC regional "
            "played in İzmir since 2022.",
            "BIOCORE henüz bir sır: FIRST, oyunu 9 Ocak 2027'deki Kickoff'ta açıklayacak. Bu kez Kickoff'a biz "
            "ev sahipliği yapıyoruz; takımları kendi kampüsümüzde, Atatürk Evi Uşakizade Köşkü'nde ağırlıyoruz. "
            "Nisan ayında ise kendi şehrimizde, **İzmir Regional**'da yarışıyoruz: 2022'den bu yana İzmir'de "
            "oynanan ilk FRC bölgesel yarışması.",
        ),
        "event": {
            "name": "İzmir Regional",
            "place": T("İzmir Institute of Technology (İYTE) Sports Hall, Urla / İzmir", "İzmir Yüksek Teknoloji Enstitüsü (İYTE) Spor Salonu, Urla / İzmir"),
            "dates": T("9–11 April 2027", "9–11 Nisan 2027"),
            "url": "https://frc-events.firstinspires.org/2027/team/10205",
        },
        "record": None, "rank": None, "field": None,
        "awards": [],
        "matches": [],
        "photo": "n-kickoff-2027",
        "photo_caption": T("FRC Kickoff 2027 poster", "FRC Kickoff 2027 afişi"),
        # Countdown targets, in İzmir local time (UTC+3).
        "countdowns": [
            {"id": "kickoff", "when": "2027-01-09T12:00:00+03:00",
             "label": T("FRC Kickoff 2027 at İTK · 9 January, doors 12:00", "İTK'da FRC Kickoff 2027 · 9 Ocak, kapı açılışı 12.00"),
             "done": T("FRC Kickoff 2027 took place on 9 January 2027.", "FRC Kickoff 2027, 9 Ocak 2027'de gerçekleşti.")},
            {"id": "regional", "when": "2027-04-09T00:00:00+03:00",
             "label": T("İzmir Regional · 9–11 April", "İzmir Regional · 9–11 Nisan"),
             "done": T("The İzmir Regional took place on 9–11 April 2027.", "İzmir Regional, 9–11 Nisan 2027'de gerçekleşti.")},
        ],
        # The day's programme as published on frcturkiye.org (it may still change).
        "programme_title": T("Kickoff day at İTK", "İTK'da Kickoff günü"),
        "programme": [
            ("12:00", T("Team registration", "Takım kayıtları")),
            ("13:00", T("Opening and reception", "Açılış ve karşılama")),
            ("13:50", T("Workshops: CAD, Java, C++, AI, XR/VR, web design, first aid, occupational safety and more",
                        "Atölyeler: CAD, Java, C++, yapay zekâ, XR/VR, web tasarımı, ilk yardım, iş güvenliği ve daha fazlası")),
            ("18:00", T("Dinner", "Akşam yemeği")),
            ("20:00", T("Official FIRST Kickoff broadcast, with Turkish simultaneous translation", "Resmî FIRST Kickoff yayını, Türkçe simultane çeviriyle")),
            ("21:00", T("Kit of parts distribution", "Kit dağıtımı")),
        ],
        "programme_note": T(
            "Programme as listed by FRC Türkiye; details may change. [See the event page](https://frcturkiye.org/izmir-ozel-turk-koleji-kickoff-2027/)",
            "Program FRC Türkiye'nin duyurduğu şekildedir; ayrıntılar değişebilir. [Etkinlik sayfası](https://frcturkiye.org/izmir-ozel-turk-koleji-kickoff-2027/)",
        ),
        "note": T(
            "**About the venue.** Uşakizade Mansion was built in 1860. From September 1922 it served as "
            "Atatürk's headquarters in İzmir, and he married Latife Hanım there on 29 January 1923. In 1951 "
            "the founder of our school, Bahattin Tatış, rented it as the school's main building. Today it "
            "stands at the heart of our campus.",
            "**Mekân hakkında.** Uşakizade Köşkü 1860'ta inşa edildi. Eylül 1922'den itibaren Atatürk'ün "
            "İzmir'deki karargâhı olarak kullanıldı; Atatürk, Latife Hanım ile 29 Ocak 1923'te burada evlendi. "
            "Okulumuzun kurucusu Bahattin Tatış köşkü 1951'de okulun ana binası olarak kiraladı. Köşk bugün "
            "kampüsümüzün tam kalbinde yer alıyor.",
        ),
    },
]

AWARD = {
    "kicker": T("Haliç Regional · 2025", "Haliç Regional · 2025"),
    "title": T("Rookie All Star", "Rookie All Star"),
    "body": T(
        "FIRST describes this award as celebrating \"the rookie team exemplifying a young but strong "
        "partnership effort, as well as implementing the mission of FIRST to inspire students to learn more "
        "about science and technology.\" We received it at our very first event.",
        "FIRST bu ödülü şöyle tanımlar: \"Genç ama güçlü bir ortaklık çabasını örnekleyen ve öğrencileri bilim "
        "ve teknoloji hakkında daha fazla bilgi edinmeye teşvik etmek olan FIRST misyonunu hayata geçiren "
        "çaylak ekibi kutlar.\" Ödülü, katıldığımız ilk yarışmada aldık.",
    ),
    # The judges' words, as published on FIRST's awards page for the event.
    "citation": T(
        "This team created a strong team spirit by attracting their vocational high school friends like a "
        "magnet from a FIRST team that had closed down. With this collaboration, they demonstrated the power "
        "of solidarity and partnership while spreading FIRST values. The way they shared their success with "
        "different friends and the dedication they showed despite being a rookie team impressed not only "
        "their community but also the judges.",
        "Bu takım, kapanan bir FIRST takımından meslek lisesi öğrencisi arkadaşlarını bir mıknatıs gibi "
        "kendine çekerek güçlü bir takım ruhu yarattı. Bu iş birliğiyle FIRST değerlerini yayarken "
        "dayanışmanın ve ortaklığın gücünü gösterdi. Başarılarını farklı arkadaşlarıyla paylaşma biçimleri "
        "ve çaylak bir takım olmalarına rağmen gösterdikleri adanmışlık yalnızca çevrelerini değil, jüriyi "
        "de etkiledi.",
    ),
    "citation_by": T("The judges, 2025 Haliç Regional", "Jüri, 2025 Haliç Regional (İngilizceden çeviri)"),
    "citation_url": "https://frc-events.firstinspires.org/2025/TUHC/awards",
    "photo": "stands-halic-2025",
    "photo_caption": T("10205 in the stands, Haliç Regional 2025", "Tribünde 10205, Haliç Regional 2025"),
    "source": "https://www.ozelturkkoleji.com/magnetar-basariya-giden-yolda-zirveye-cikti/",
}


# ── Projects & outreach ───────────────────────────────────────────────────────
# "legacy" lists the page numbers these projects had on the previous website, so
# that old links such as /projectDetails/17 still land on the right card.
# "photo": None shows a drawn placeholder instead of a picture.
IMPACT = {
    "kicker": T("Projects & outreach", "Projeler ve toplum"),
    "title": T("What we radiate.", "Yaydığımız enerji."),
    "intro": T(
        "Throughout the season Magnetar carries out projects in many fields, from engineering to social "
        "responsibility. Our aim is to raise awareness of global issues and to bring STEAM values into "
        "everyday life.",
        "Magnetar, sezon boyunca mühendislikten sosyal sorumluluğa pek çok alanda proje yürütür. Amacımız "
        "küresel sorunlara dair farkındalık yaratmak ve STEAM değerlerini gündelik hayatın parçası kılmak.",
    ),
    "categories": [
        ("all", T("All", "Tümü")),
        ("community", T("Community", "Toplum")),
        ("education", T("STEM education", "STEM eğitimi")),
        ("environment", T("Environment", "Çevre")),
        ("open", T("Open resources", "Açık kaynaklar")),
        ("learning", T("Learning", "Öğrenme")),
    ],
    "figures": [
        {"value": 13, "label": T("official FRC videos translated into Turkish", "Türkçeye çevrilen resmî FRC videosu")},
        {"value": 12, "label": T("bags of waste cleared from one beach", "tek bir kıyıdan toplanan çöp torbası")},
        {"value": 3, "label": T("visits to the Nar Taneleri centre", "Nar Taneleri ziyareti")},
    ],
}

PROJECTS = [
    {
        "id": "nar-taneleri", "cat": "community", "legacy": (25, 26, 29),
        "season": "2024–25", "photo": "p-nar-3",
        "title": T("Nar Taneleri", "Nar Taneleri"),
        "summary": T("Three volunteer visits to the special-education centre in Narlıdere: songs, poetry, ceramics and a walk in nature.",
                     "Narlıdere'deki özel eğitim merkezine üç gönüllü ziyaret: şarkılar, şiirler, seramik ve bir doğa yürüyüşü."),
        "parts": [
            {"photo": "p-nar-1", "title": T("First visit", "İlk ziyaret"), "text": T(
                "Our first volunteer visit to Nar Taneleri in Narlıdere, the centres run by the Narlıdere "
                "association for people with intellectual disabilities. We met many people on the autism spectrum "
                "and had a great time together: we sang some of their favourite songs, read poetry and joined a "
                "ceramics workshop. With these visits we want to form a real bond, and to make the day "
                "unforgettable for them and for us.",
                "Narlıdere Zihinsel Engelliler Derneği'nin yürüttüğü Nar Taneleri'ne ilk gönüllü ziyaretimiz. "
                "Otizm spektrumundaki pek çok bireyle tanıştık ve birlikte çok güzel vakit geçirdik: en sevdikleri "
                "şarkıları söyledik, şiirler okuduk, seramik atölyesine katıldık. Bu ziyaretlerle gerçek bir bağ "
                "kurmayı; günü hem onlar hem bizim için unutulmaz kılmayı amaçlıyoruz.")},
            {"photo": "p-nar-2", "title": T("Second visit · Children's Rights Day, 20 November 2024", "İkinci ziyaret · 20 Kasım 2024, Dünya Çocuk Hakları Günü"), "text": T(
                "Every child is unique. We celebrated Children's Rights Day with our friends with special needs at "
                "Nar Taneleri, working together on a design that became more beautiful with every touch. Hand in "
                "hand, for a world that grows with love.",
                "Her çocuk özeldir. Dünya Çocuk Hakları Günü'nü Nar Taneleri'ndeki özel gereksinimli "
                "arkadaşlarımızla kutladık; her dokunuşla daha da güzelleşen bir tasarımı birlikte ortaya çıkardık. "
                "Sevgiyle büyüyen bir dünya için el ele.")},
            {"photo": "p-nar-3", "title": T("Third visit", "Üçüncü ziyaret"), "text": T(
                "An unforgettable day: feeding the animals, a walk in nature and many precious memories. With every "
                "visit we are reminded of the beauty of connection and understanding. We keep growing and learning "
                "from one another.",
                "Unutulmaz bir gün: hayvanları besledik, doğa yürüyüşü yaptık ve çok değerli anılar biriktirdik. Her "
                "ziyaret bize bağ kurmanın ve anlamanın güzelliğini yeniden hatırlatıyor. Birbirimizden öğrenerek "
                "birlikte büyümeye devam ediyoruz.")},
        ],
    },
    {
        "id": "losev", "cat": "education", "legacy": (27, 33),
        "season": "2024–26", "photo": "p-losev-stem",
        "title": T("LÖSEV: STEM for children", "LÖSEV: çocuklar için STEM"),
        "summary": T("Circuit kits, games and a robotics stand with LÖSEV, the Foundation for Children with Leukemia.",
                     "LÖSEV (Lösemili Çocuklar Sağlık ve Eğitim Vakfı) ile devre kitleri, oyunlar ve bir robotik standı."),
        "parts": [
            {"photo": "p-losev-stem", "title": T("STEM education", "STEM eğitimi"), "text": T(
                "The first week of a social responsibility project carried out with LÖSEV. We trained our young "
                "friends with electronic circuit kits and helped them take their first steps into STEM: how circuits "
                "work, and what you can build with a little imagination. Every child learned, discovered and tried "
                "something new, in a fun and creative way.",
                "LÖSEV ile yürüttüğümüz sosyal sorumluluk projesinin ilk haftası. Küçük arkadaşlarımıza elektronik "
                "devre kitleriyle eğitim vererek STEM dünyasına ilk adımlarını atmalarına yardımcı olduk: devreler "
                "nasıl çalışır, biraz hayal gücüyle neler yapılabilir? Her çocuk eğlenceli ve yaratıcı bir şekilde "
                "öğrendi, keşfetti, yeni şeyler denedi.")},
            {"title": T("Play and fun activities", "Oyun ve eğlence etkinliği"), "text": T(
                "At a gathering with children recovering through LÖSEV, we played interactive games such as "
                "Make 'n' Break and Speed Cups: teamwork, creativity and smiles all around.",
                "LÖSEV ile iyileşen çocuklarla bir araya geldiğimiz buluşmada Make 'n' Break ve Speed Cups gibi "
                "etkileşimli oyunlar oynadık: takım çalışması, yaratıcılık ve bolca gülümseme.")},
            {"title": T("Week for Children with Leukemia, November 2026", "Lösemili Çocuklar Haftası, Kasım 2026"), "text": T(
                "At the \"Mucize ve Umudun Adı LÖSEV\" event held for LÖSEV's awareness week, our stand gave primary "
                "and middle-school pupils basic robotics and electrical-electronics lessons.",
                "Lösemili Çocuklar Haftası kapsamında düzenlenen \"Mucize ve Umudun Adı LÖSEV\" etkinliğinde kurduğumuz "
                "stantta ilkokul ve ortaokul öğrencilerine temel robotik ve elektrik-elektronik eğitimleri verdik."),
             "source": "https://www.ozelturkkoleji.com/itkdan-loseve-anlamli-destek/"},
        ],
    },
    {
        "id": "turkish-videos", "cat": "open", "legacy": (),
        "season": "2025–26", "photo": None,
        "title": T("FRC, in Turkish", "Türkçe FRC"),
        "summary": T("We dub and subtitle FIRST's official game and field videos so that every Turkish team can follow them.",
                     "FIRST'ün resmî oyun ve saha videolarını, tüm Türk takımları izleyebilsin diye Türkçeye çeviriyoruz."),
        "parts": [
            {"text": T(
                "When a new game is revealed, the official videos are in English. On our YouTube channel we "
                "publish Turkish versions: the 2025 REEFSCAPE game animation with Turkish dubbing and subtitles, "
                "the 2026 REBUILT game animation, and the field tour videos of both seasons. Thirteen videos so "
                "far, free for any team to use.",
                "Yeni oyun açıklandığında resmî videolar İngilizcedir. YouTube kanalımızda bunların Türkçe "
                "versiyonlarını yayımlıyoruz: Türkçe dublajlı ve altyazılı 2025 REEFSCAPE oyun animasyonu, 2026 "
                "REBUILT oyun animasyonu ve her iki sezonun saha tanıtım videoları. Şimdiye kadar on üç video; "
                "hepsi tüm takımların kullanımına açık."),
             "source": "https://www.youtube.com/@Magnetar10205"},
        ],
    },
    {
        "id": "scouting-app", "cat": "open", "legacy": (),
        "season": "2025–26", "photo": None,
        "title": T("Magnetar Scouting", "Magnetar Scouting"),
        "summary": T("Our own match-scouting web app, in Turkish and English, with its source code open to everyone.",
                     "Türkçe ve İngilizce destekli, kaynak kodu herkese açık kendi maç gözlem (scouting) uygulamamız."),
        "parts": [
            {"text": T(
                "For the 2026 season our programmers built Magnetar Scouting, a web app for recording what every "
                "robot does in a match. It runs in the browser, works in Turkish and English, and its source code "
                "is public on our GitHub account for other teams to study or reuse. "
                "[Open the app](https://magnetar10205.github.io/MagnetarScoutingFront-end/)",
                "2026 sezonu için yazılım ekibimiz, her robotun maçta yaptıklarını kaydetmeye yarayan Magnetar "
                "Scouting adlı web uygulamasını geliştirdi. Tarayıcıda çalışır, Türkçe ve İngilizce kullanılabilir; "
                "kaynak kodu, diğer takımlar inceleyebilsin ya da kullanabilsin diye GitHub hesabımızda açıktır. "
                "[Uygulamayı açın](https://magnetar10205.github.io/MagnetarScoutingFront-end/)"),
             "source": "https://github.com/Magnetar10205"},
        ],
    },
    {
        "id": "beach-cleanup", "cat": "environment", "legacy": (17,),
        "season": "2024–25", "photo": "beach-1",
        "title": T("Beach clean-up at Sahilevleri", "Sahilevleri kıyı temizliği"),
        "summary": T("Twelve bags of waste cleared from the shore, and a conversation about marine life that outlasted the day.",
                     "Kıyıdan toplanan on iki torba atık ve günün ötesine taşan bir deniz yaşamı sohbeti."),
        "parts": [
            {"photo": "beach-2", "text": T(
                "We organised a beach clean-up at Sahilevleri to draw attention to nature conservation and marine "
                "life. It began with just our team members, but soon attracted other students and parents from the "
                "area, which let us clean far more effectively.\n\n"
                "Working in an organised way we collected 12 bags of waste from the shore, and saw at first hand what "
                "plastic and other waste do to marine habitats.\n\n"
                "The day did not end with the clean-up. Conversations between students, parents and team members "
                "about marine life and environmental protection raised everyone's sense of responsibility.",
                "Doğanın ve deniz yaşamının korunmasına dikkat çekmek için Sahilevleri'nde bir kıyı temizliği "
                "düzenledik. Etkinlik yalnızca takım üyelerimizle başladı; kısa sürede çevredeki öğrenci ve velilerin "
                "de katılmasıyla çok daha etkili bir temizlik yapabildik.\n\n"
                "Düzenli bir çalışmayla kıyıdan 12 torba atık topladık; plastiğin ve diğer atıkların deniz "
                "canlılarının yaşam alanlarına verdiği zararı yerinde gözlemledik.\n\n"
                "Gün, temizlikle bitmedi. Öğrenciler, veliler ve takım üyeleri arasında deniz yaşamı ve çevre koruma "
                "üzerine yapılan sohbetler herkesin çevre sorumluluğunu artırdı.")},
        ],
    },
    {
        "id": "chess", "cat": "education", "legacy": (28,),
        "season": "2024–25", "photo": "p-chess",
        "title": T("Chess lessons at 80. Yıl Cumhuriyet Primary School", "80. Yıl Cumhuriyet İlkokulu'nda satranç eğitimi"),
        "summary": T("The board, the pieces, the rules, and then a real game.", "Tahta, taşlar, kurallar ve ardından gerçek bir oyun."),
        "parts": [
            {"text": T(
                "Team members taught young pupils the chessboard, how each piece moves and the basic rules, then "
                "helped them practise what they had learned by playing. We hope the interest in chess that began "
                "that day will continue.",
                "Takım üyelerimiz küçük öğrencilere satranç tahtasını, taşların hareketlerini ve temel kuralları "
                "öğretti; ardından oyun oynayarak öğrendiklerini pekiştirmelerine yardımcı oldu. O gün başlayan "
                "satranç ilgisinin süreceğini umuyoruz.")},
        ],
    },
    {
        "id": "play-house", "cat": "education", "legacy": (),
        "season": "2024–25", "photo": None,
        "title": T("Simple science at the Mutlu Çocuklar play house", "Mutlu Çocuklar Oyun Evi'nde basit deneyler"),
        "summary": T("Science experiments with three-to-five-year-olds at Konak Municipality's free play house in Kemeraltı.",
                     "Konak Belediyesi'nin Kemeraltı'ndaki ücretsiz oyun evinde 3-5 yaş grubuyla bilim deneyleri."),
        "parts": [
            {"text": T(
                "Team members visited the Ayla Ökmen Mutlu Çocuklar Oyun Evi, Konak Municipality's free play house "
                "for children aged three to five in Kemeraltı, and carried out simple science experiments with the "
                "children.",
                "Takım üyelerimiz, Konak Belediyesi'nin Kemeraltı'nda 3-5 yaş grubuna ücretsiz hizmet veren Ayla "
                "Ökmen Mutlu Çocuklar Oyun Evi'ni ziyaret etti ve çocuklarla birlikte basit bilim deneyleri yaptı."),
             "source": "https://www.egedesonsoz.com/mutlu-cocuklar-oyun-evleri-buyuyor"},
        ],
    },
    {
        "id": "archaeology-kits", "cat": "education", "legacy": (31,),
        "season": "2025–26", "photo": "p-namik-kemal",
        "title": T("A mini dig at Namık Kemal Primary School", "Namık Kemal İlkokulu'nda mini kazı"),
        "summary": T("Pupils excavated with mini archaeology kits, then presented what they found.",
                     "Öğrenciler mini arkeoloji kitleriyle kazı yaptı, ardından bulduklarını sundu."),
        "parts": [
            {"text": T(
                "At Namık Kemal Primary School, pupils used mini archaeology kits to carry out a fun and "
                "educational excavation, followed by a presentation about archaeology in which they shared what "
                "they had learned. Archaeology was the theme of the 2025–26 FIRST season.",
                "Namık Kemal İlkokulu'nda öğrenciler, mini arkeoloji kitleriyle eğlenceli ve öğretici bir kazı "
                "deneyimi yaşadı; ardından arkeoloji üzerine bir sunumla öğrendiklerini paylaştı. Arkeoloji, "
                "2025–26 FIRST sezonunun temasıydı.")},
        ],
    },
    {
        "id": "lego-excavator", "cat": "education", "legacy": (34,),
        "season": "2025–26", "photo": None,
        "title": T("Lego excavator workshop", "Lego ekskavatör atölyesi"),
        "summary": T("Children built and coded their own excavator robots.", "Çocuklar kendi ekskavatör robotlarını kurup kodladı."),
        "parts": [
            {"text": T(
                "We organised a workshop for children from underprivileged areas, where they built and coded Lego "
                "excavator robots. They picked up hands-on engineering and programming skills, brought their own "
                "creations to life and explored STEM while having fun.",
                "Dezavantajlı bölgelerden gelen çocuklar için bir atölye düzenledik; çocuklar Lego ekskavatör "
                "robotları kurdu ve kodladı. Uygulayarak mühendislik ve programlama becerileri edindiler, kendi "
                "tasarımlarına hayat verdiler ve eğlenerek STEM'i keşfettiler.")},
        ],
    },
    {
        "id": "mandarin-harvest", "cat": "environment", "legacy": (32,),
        "season": "2025–26", "photo": "p-tangerine",
        "title": T("Mandarin harvest at İyilik Bahçesi", "İyilik Bahçesi'nde mandalina hasadı"),
        "summary": T("A harvest day in the \"Goodness Garden\", whose fruit funds equal opportunities for children.",
                     "Geliri çocuklar için fırsat eşitliğine ayrılan \"İyilik Bahçesi\"nde bir hasat günü."),
        "parts": [
            {"text": T(
                "Team members joined our school's mandarin harvest at İyilik Bahçesi (the \"Goodness Garden\"), "
                "the orchard in Narlıdere run by the Hayalime Ortak Ol community. The income from the fruit "
                "supports equal opportunities for children and young people. A hands-on day in nature, about "
                "sustainability and community impact.",
                "Takım üyelerimiz, okulumuzun İyilik Bahçesi'ndeki mandalina hasadına katıldı. Narlıdere'deki "
                "bahçeyi Hayalime Ortak Ol Topluluğu işletiyor; meyvelerden elde edilen gelir çocuklar ve gençler "
                "için fırsat eşitliği çalışmalarına aktarılıyor. Sürdürülebilirlik ve toplumsal fayda üzerine, "
                "doğanın içinde uygulamalı bir gün.")},
        ],
    },
    {
        "id": "nursing-home", "cat": "community", "legacy": (35,),
        "season": "2025–26", "photo": "p-nursing",
        "title": T("Visit to a nursing home", "Huzurevi ziyareti"),
        "summary": T("Conversations, games and time well spent with the residents.", "Sakinlerle sohbetler, oyunlar ve güzel geçen bir gün."),
        "parts": [
            {"text": T(
                "We visited a local nursing home and spent time with the residents through conversations, games "
                "and small activities together. A day about connection, empathy and being part of a community.",
                "Yakınımızdaki bir huzurevini ziyaret ettik; sakinlerle sohbet ederek, oyunlar oynayarak ve küçük "
                "etkinlikler yaparak vakit geçirdik. Bağ kurmaya, empatiye ve bir topluluğun parçası olmaya dair "
                "bir gün.")},
        ],
    },
    {
        "id": "archaeologist", "cat": "learning", "legacy": (36,),
        "season": "2025–26", "photo": "p-archaeologist",
        "title": T("A conversation with archaeologist Prof. Dr. Feriştah Alanyalı", "Arkeolog Prof. Dr. Feriştah Alanyalı ile söyleşi"),
        "summary": T("Archaeology, research methods and how the past is explored, with the head of the Side excavations.",
                     "Side kazılarının başkanıyla arkeoloji, araştırma yöntemleri ve geçmişin keşfi üzerine."),
        "parts": [
            {"text": T(
                "We had the opportunity to meet online with Prof. Dr. Feriştah Alanyalı of Anadolu University, who "
                "leads the excavations at the ancient city of Side, and to talk about archaeology, research methods "
                "and historical exploration: insight and inspiration for our own STEM and engineering journey.",
                "Anadolu Üniversitesi öğretim üyesi ve Side Antik Kenti Kazı Başkanı Prof. Dr. Feriştah Alanyalı ile "
                "çevrim içi bir araya gelerek arkeoloji, araştırma yöntemleri ve tarihin keşfi üzerine konuşma "
                "fırsatı bulduk: kendi STEM ve mühendislik yolculuğumuz için ufuk açıcı ve ilham verici bir buluşma.")},
        ],
    },
    {
        "id": "magnetalks", "cat": "learning", "legacy": (),
        "season": "2025–26", "photo": None,
        "title": T("MagneTalks", "MagneTalks"),
        "summary": T("Our talk series for STEM awareness, with scientists and industry professionals.",
                     "Bilim insanları ve sektör profesyonelleriyle STEM farkındalığı söyleşilerimiz."),
        "parts": [
            {"text": T(
                "MagneTalks is the event our club organises to raise awareness of STEM. Expert speakers shared "
                "their experience of science, careers and life with students: Assoc. Prof. Dr. Özgür Masalcı "
                "(Ege University, Department of Physics), Assoc. Prof. Dr. Ebru Kocadağ Kocazorbaz (Ege University, "
                "Department of Biochemistry) and Yiğid Acar (SunExpress Airlines, Head of HR Business Partnering "
                "& Talent Acquisition).",
                "MagneTalks, kulübümüzün STEM alanında farkındalık yaratmak için düzenlediği etkinliktir. Alanında "
                "uzman konuşmacılar bilim, kariyer ve yaşam deneyimlerini öğrencilerle paylaştı: Doç. Dr. Özgür "
                "Masalcı (Ege Üniversitesi Fen Fakültesi Fizik Bölümü), Doç. Dr. Ebru Kocadağ Kocazorbaz (Ege "
                "Üniversitesi Fen Fakültesi Biyokimya Bölümü) ve Yiğid Acar (SunExpress Havayolları, Head of HR "
                "Business Partnering & Talent Acquisition)."),
             "source": "https://www.ozelturkkoleji.com/frc-kulubumuzden-ilham-veren-magnetalks/"},
        ],
    },
]


# ── News ("transmissions") ────────────────────────────────────────────────────
# Newest first. "date" is optional (YYYY-MM-DD); "legacy" is the old /blogDetails/ number.
NEWS_INTRO = {
    "kicker": T("Transmissions", "İletiler"),
    "title": T("Latest signals from the team.", "Takımdan son sinyaller."),
    "intro": T(
        "Short dispatches about science, technology and what the team has been up to, written by our members.",
        "Bilim, teknoloji ve takımın gündemi üzerine, üyelerimizin kaleme aldığı kısa yazılar.",
    ),
}

NEWS = [
    {
        "id": "nov10-2026", "legacy": 39, "date": "2026-11-10", "photo": "n-nov10-2026",
        "title": T("His vision continues to light our way", "Vizyonu yolumuzu aydınlatmaya devam ediyor"),
        "text": T(
            "A great leader who shaped the future of a nation through the power of science, who believed in "
            "reason, knowledge and education as the foundations of progress: Mustafa Kemal Atatürk, the founder "
            "of the Republic of Türkiye.\n\n"
            "As MAGNETAR 10205 we proudly follow the path he illuminated, continuing to explore through science, "
            "innovate through technology, question the world around us and design the future.\n\n"
            "We believe that honouring Atatürk means more than remembering him. It means embracing his vision, "
            "turning knowledge into action, creating meaningful solutions and working towards a brighter future "
            "for our country and the world.\n\n"
            "**\"The truest guide in life is science.\"** Mustafa Kemal Atatürk\n\n"
            "On the 88th anniversary of his passing we remember the founder of our Republic, Gazi Mustafa Kemal "
            "Atatürk, with profound respect, gratitude and longing. His vision will remain our path. Science will "
            "remain our guiding light.",
            "Bir ulusun geleceğini bilimin gücüyle şekillendiren; aklı, bilgiyi ve eğitimi ilerlemenin temeli "
            "sayan büyük bir lider: Türkiye Cumhuriyeti'nin kurucusu Mustafa Kemal Atatürk.\n\n"
            "MAGNETAR 10205 olarak onun aydınlattığı yolda gururla yürüyor; bilimle keşfetmeye, teknolojiyle "
            "yenilik üretmeye, çevremizdeki dünyayı sorgulamaya ve geleceği tasarlamaya devam ediyoruz.\n\n"
            "Atatürk'ü anmanın, onu yalnızca hatırlamaktan ibaret olmadığına inanıyoruz. Bu; onun vizyonunu "
            "benimsemek, bilgiyi eyleme dönüştürmek, anlamlı çözümler üretmek ve ülkemiz ile dünya için daha "
            "aydınlık bir gelecek uğruna çalışmak demektir.\n\n"
            "**\"Hayatta en hakiki mürşit ilimdir.\"** Mustafa Kemal Atatürk\n\n"
            "Aramızdan ayrılışının 88. yılında Cumhuriyetimizin kurucusu Gazi Mustafa Kemal Atatürk'ü derin bir "
            "saygı, minnet ve özlemle anıyoruz. Vizyonu yolumuz, bilim rehberimiz olmaya devam edecek.",
        ),
    },
    {
        "id": "republic-103", "legacy": 38, "date": "2026-10-29", "photo": "n-republic-2026",
        "title": T("Republic of Türkiye: 103 years", "Türkiye Cumhuriyeti 103 yaşında"),
        "text": T(
            "Today we proudly celebrate the 103rd anniversary of the founding of the Republic of Türkiye.\n\n"
            "On 29 October 1923 Mustafa Kemal Atatürk founded the Republic, opening a new chapter built upon "
            "independence, freedom, science, education and progress. As MAGNETAR #10205, a FIRST Robotics "
            "Competition team, we are inspired by Atatürk's vision of a nation guided by science, innovation and "
            "the power of young generations.\n\n"
            "We believe that the future belongs to young minds who question, explore, design and create. Through "
            "robotics, engineering, technology and teamwork we strive to contribute to a brighter future while "
            "honouring the values of our Republic.\n\n"
            "**\"My greatest achievement is the Republic of Türkiye.\"** Mustafa Kemal Atatürk\n\n"
            "On this meaningful day we commemorate Mustafa Kemal Atatürk, his comrades-in-arms and all the heroes "
            "who contributed to the foundation of our Republic, with deep respect and gratitude.\n\n"
            "Inspired by science. Driven by innovation. United by the Republic.",
            "Bugün Türkiye Cumhuriyeti'nin kuruluşunun 103. yıl dönümünü gururla kutluyoruz.\n\n"
            "29 Ekim 1923'te Mustafa Kemal Atatürk; bağımsızlık, özgürlük, bilim, eğitim ve ilerleme üzerine "
            "kurulu yeni bir sayfa açarak Cumhuriyet'i kurdu. Bir FIRST Robotics Competition takımı olan "
            "MAGNETAR #10205 olarak, Atatürk'ün bilimin, yeniliğin ve genç kuşakların gücünün yol gösterdiği "
            "ulus vizyonundan ilham alıyoruz.\n\n"
            "Geleceğin; sorgulayan, keşfeden, tasarlayan ve üreten genç zihinlere ait olduğuna inanıyoruz. "
            "Robotik, mühendislik, teknoloji ve takım çalışmasıyla, Cumhuriyetimizin değerlerine sahip çıkarak "
            "daha aydınlık bir geleceğe katkı sunmak için çalışıyoruz.\n\n"
            "**\"Benim en büyük eserim Türkiye Cumhuriyeti'dir.\"** Mustafa Kemal Atatürk\n\n"
            "Bu anlamlı günde Mustafa Kemal Atatürk'ü, silah arkadaşlarını ve Cumhuriyetimizin kuruluşunda emeği "
            "geçen tüm kahramanları derin bir saygı ve minnetle anıyoruz.\n\n"
            "Bilimden ilham alan, yenilikle ilerleyen, Cumhuriyet'le birleşen bir takımız.",
        ),
    },
    {
        "id": "kickoff-2027", "legacy": 37, "date": None, "photo": "n-kickoff-2027",
        "date_label": T("Event · 9 January 2027", "Etkinlik · 9 Ocak 2027"),
        "title": T("FRC Kickoff 2027", "FRC Kickoff 2027"),
        "text": T(
            "FRC Kickoff marks the official start of the new FIRST Robotics Competition season: the moment FRC "
            "teams around the world see the new game for the first time and begin developing their strategies, "
            "ideas and robot designs.\n\n"
            "As İzmir Özel Türk Koleji #10205 MAGNETAR we are bringing the excitement of science and technology "
            "together with the spirit of a historic venue. We are delighted to invite you to FRC KICKOFF 2027 at "
            "Atatürk's House, Uşakizade Mansion.\n\n"
            "**9 January 2027** · Atatürk's House, Uşakizade Mansion, İzmir Özel Türk Koleji · Mithatpaşa Avenue "
            "No: 687–689, Köprü, Konak / İzmir\n\n"
            "Following the footsteps of history, we build the technology of the future.",
            "FRC Kickoff, yeni FIRST Robotics Competition sezonunun resmî başlangıcıdır: dünyanın dört bir "
            "yanındaki FRC takımlarının yeni oyunla ilk kez tanıştığı; stratejilerini, fikirlerini ve robot "
            "tasarımlarını geliştirmeye başladığı an.\n\n"
            "İzmir Özel Türk Koleji #10205 MAGNETAR olarak bilim ve teknolojinin heyecanını tarihî bir mekânın "
            "ruhuyla buluşturuyoruz. Sizi, Atatürk Evi Uşakizade Köşkü'nde gerçekleşecek FRC KICKOFF 2027'ye "
            "davet etmekten mutluluk duyuyoruz.\n\n"
            "**9 Ocak 2027** · Atatürk Evi Uşakizade Köşkü, İzmir Özel Türk Koleji · Mithatpaşa Cad. "
            "No: 687–689, Köprü, Konak / İzmir\n\n"
            "Tarihin izinde, geleceğin teknolojisini inşa ediyoruz.",
        ),
    },
    {
        "id": "journal", "legacy": 30, "date": None, "photo": "n-journal",
        "title": T("Magnetar Science and Tech Journal", "Magnetar Bilim ve Teknoloji Dergisi"),
        "text": T(
            "Our passion for STEAM goes beyond robotics. Take a look at our Science and Tech Journal, written by "
            "team members, and let it spark your own curiosity for these disciplines.",
            "STEAM tutkumuz robotikle sınırlı değil. Takım üyelerimizin hazırladığı Bilim ve Teknoloji "
            "Dergimize göz atın; bu alanlara dair merakınızı siz de ateşleyin.",
        ),
        "link": ("https://drive.google.com/file/d/1EOPEalaXze-kVMoxVOCYEogNpdMrWDMn/view?usp=sharing",
                 T("Read the journal (PDF)", "Dergiyi okuyun (PDF)")),
    },
    {
        "id": "nov10-2024", "legacy": 24, "date": "2024-11-10", "photo": "n-nov10-2024",
        "title": T("10 November, Atatürk Commemoration Day", "10 Kasım Atatürk'ü Anma Günü"),
        "text": T(
            "On 10 November we commemorate the passing of the great leader Mustafa Kemal Atatürk, and keep him "
            "alive in our hearts. At five past nine, all across Türkiye, we remember our leader with respect "
            "and longing.",
            "10 Kasım'da büyük önder Mustafa Kemal Atatürk'ü aramızdan ayrılışının yıl dönümünde anıyor, onu "
            "kalbimizde yaşatıyoruz. Saat dokuzu beş geçe, Türkiye'nin dört bir yanında önderimizi saygı ve "
            "özlemle anıyoruz.",
        ),
    },
    {
        "id": "republic-parade", "legacy": 21, "date": "2024-10-29", "photo": "n-republic-2024",
        "title": T("Celebrating 101 years of the Republic", "Cumhuriyet'in 101. yılını kutladık"),
        "text": T(
            "As the Magnetar team of students and mentors we proudly celebrated the Republic on 29 October by "
            "joining our school's Republic Day parade. We walked together with pride, honouring the founding "
            "values of our nation and paying tribute to the sacrifices that brought us freedom.\n\n"
            "We remember and celebrate the great legacy of Mustafa Kemal Atatürk and the countless heroes who "
            "secured our independence and established our Republic. Happy Republic Day to all!",
            "Öğrencileri ve mentörleriyle Magnetar takımı olarak 29 Ekim'de okulumuzun Cumhuriyet Bayramı "
            "yürüyüşüne katıldık ve Cumhuriyet'i gururla kutladık. Ulusumuzun kurucu değerlerini onurlandırarak, "
            "bize özgürlüğü kazandıran fedakârlıklara duyduğumuz minnetle hep birlikte yürüdük.\n\n"
            "Mustafa Kemal Atatürk'ün büyük mirasını ve bağımsızlığımızı kazanıp Cumhuriyetimizi kuran sayısız "
            "kahramanı anıyor, kutluyoruz. Cumhuriyet Bayramımız kutlu olsun!",
        ),
    },
    {
        "id": "republic-101", "legacy": 20, "date": "2024-10-29", "photo": "n-republic-2024-poster",
        "title": T("The 101st year of the Republic", "Cumhuriyetimizin 101. yılı"),
        "text": T(
            "29 October is one of the most meaningful days in the history of the Turkish nation. In 1923, under "
            "the leadership of Mustafa Kemal Atatürk, the Republic was proclaimed: a turning point crowned with "
            "the victory of independence and freedom.\n\n"
            "This day symbolises not only the birth of a form of government but also the foundations of universal "
            "values such as democracy, law and human rights. The Republic is one of the most valuable legacies "
            "entrusted to us, and we bear the responsibility to protect, preserve and develop it.",
            "29 Ekim, Türk ulusunun tarihindeki en anlamlı günlerden biridir. 1923'te Mustafa Kemal Atatürk'ün "
            "önderliğinde Cumhuriyet ilan edildi: bağımsızlık ve özgürlük zaferiyle taçlanan bir dönüm noktası.\n\n"
            "Bu gün yalnızca bir yönetim biçiminin doğuşunu değil; demokrasi, hukuk ve insan hakları gibi "
            "evrensel değerlerin temelini de simgeler. Cumhuriyet bize emanet edilen en değerli miraslardan "
            "biridir; onu korumak, yaşatmak ve geliştirmek hepimizin sorumluluğudur.",
        ),
    },
    {
        "id": "safety-training", "legacy": 18, "date": None, "photo": "n-safety",
        "title": T("Occupational safety and first aid training", "İş güvenliği ve ilk yardım eğitimi"),
        "text": T(
            "Our PR and mechanical teams received comprehensive theoretical training in occupational safety and "
            "first aid from professional experts.\n\n"
            "In the first aid session we learned how to intervene correctly and consciously until emergency "
            "medical teams arrive. In the occupational safety session we examined the measures that protect first "
            "ourselves and then those around us: how to apply them, how to act in case of danger and which steps "
            "to avoid.\n\n"
            "Thanks to this training we will continue our work in a more conscious, safe and careful way. We "
            "thank Mr Umut, occupational safety specialist and mechanical engineer, for sharing his knowledge.",
            "Halkla ilişkiler ve mekanik ekiplerimiz, alanında uzman isimlerden kapsamlı bir teorik iş güvenliği "
            "ve ilk yardım eğitimi aldı.\n\n"
            "İlk yardım eğitiminde, sağlık ekipleri gelene kadar doğru ve bilinçli müdahalenin nasıl yapılacağını "
            "öğrendik. İş güvenliği eğitiminde ise önce kendimizi, sonra çevremizdekileri koruyan önlemleri "
            "inceledik: bu önlemler nasıl uygulanır, tehlike anında nasıl davranılır, hangi adımlardan kaçınılır.\n\n"
            "Bu eğitimler sayesinde çalışmalarımızı daha bilinçli, güvenli ve dikkatli sürdüreceğiz. Değerli "
            "bilgilerini bizimle paylaşan İş Güvenliği Uzmanı ve Makine Mühendisi Umut Bey'e teşekkür ederiz.",
        ),
    },
]

# ── Sponsors ──────────────────────────────────────────────────────────────────
# "logo" is a file in magnetar_assets/img. "bg" is the colour behind the logo so
# that the tile blends with the artwork. "url" is optional.
SPONSORS_INTRO = {
    "kicker": T("Sponsors & supporters", "Sponsorlar ve destekçiler"),
    "title": T("Held in orbit by.", "Bizi yörüngede tutanlar."),
    "intro": T(
        "During the season Magnetar needs funding for both the robot and our projects, so we are always "
        "looking for companies willing to support us and our work. These are the organisations that keep "
        "us in orbit.",
        "Sezon boyunca hem robotumuz hem de projelerimiz için kaynağa ihtiyaç duyuyoruz; bu yüzden bizi ve "
        "çalışmalarımızı desteklemek isteyen kurumları her zaman arıyoruz. Bizi yörüngede tutan kurumlar:",
    ),
    "cta_title": T("Become a sponsor", "Sponsor olun"),
    "cta": T(
        "If you are interested in supporting us, please do not hesitate to get in touch.",
        "Bize destek olmak isterseniz lütfen iletişime geçmekten çekinmeyin.",
    ),
}

# Each link was checked against the sponsor's own logo. Two sponsors have no working website at
# the moment (Lider İnşaat, RZG Dijital), so their tiles are not linked: add a "url" when they do.
# "plain": True keeps a tile completely still (FIRST asks that its logo is never altered or animated).
SPONSORS = [
    {"name": "İzmir Özel Türk Koleji", "logo": "s-itk.webp", "bg": "#ffffff", "url": "https://www.ozelturkkoleji.com/"},
    {"name": "İTK Mezunları Derneği", "logo": "s-itk-mezunlar.webp", "bg": "#ffffff", "url": "https://itkmezun.org/"},
    {"name": "Evnia · Powered by Philips", "logo": "s-evnia.webp", "bg": "#ffffff", "url": "https://www.evnia.philips/tr"},
    {"name": "Lider İnşaat", "logo": "s-lider.webp", "bg": "#ffffff", "url": ""},
    {"name": "Volkan İtfaiye", "logo": "s-volkan.webp", "bg": "#000000", "url": "https://volkan.com.tr/"},
    {"name": "FIRST", "logo": "s-first.webp", "bg": "#ffffff", "url": "https://www.firstinspires.org/", "plain": True},
    {"name": "İzmir Ticaret Odası", "logo": "s-izto.webp", "bg": "#ffffff", "url": "https://www.izto.org.tr/"},
    {"name": "Fikret Yüksel Foundation", "logo": "s-fyf.webp", "bg": "#ffffff", "url": "https://www.fikretyukselfoundation.org/"},
    {"name": "TURYAPI Grup İnşaat", "logo": "s-turyapi.webp", "bg": "linear-gradient(#c1c1c1, #ffffff 50%, #c3c3c3)", "url": "https://turyapigrup.com/"},
    {"name": "MESATEK", "logo": "s-mesatek.webp", "bg": "#ffffff", "url": "https://www.mesatek.com.tr/"},
    {"name": "interGO", "logo": "s-intergo.webp", "bg": "#ffffff", "url": "https://intergo.com.tr/"},
    {"name": "Pimech", "logo": "s-pimech.webp", "bg": "#ffffff", "url": "https://pimech.net/"},
    {"name": "SF Dijital", "logo": "s-sfdijital.webp", "bg": "#ffffff", "url": "https://sfdijital.com/"},
    {"name": "RZG Dijital", "logo": "s-rzg.webp", "bg": "#ffffff", "url": ""},
    {"name": "Magmaweld", "logo": "s-magmaweld.webp", "bg": "#ffffff", "url": "https://www.magmaweld.com.tr/"},
    {"name": "Okyanus Ecza", "logo": "s-okyanus.webp", "bg": "#ffffff", "url": "https://www.okyanusveterinereczadeposu.com/"},
    {"name": "Beşer Balata", "logo": "s-beser.webp", "bg": "#ffffff", "url": "https://www.beser.com.tr/"},
]

# ── Gallery ───────────────────────────────────────────────────────────────────
GALLERY_INTRO = {
    "kicker": T("Gallery", "Galeri"),
    "title": T("Observations.", "Gözlemler."),
}

GALLERY = [
    ("stands-halic-2025", T("10205 in the stands at the Haliç Regional, 2025", "Haliç Regional tribünlerinde 10205, 2025")),
    ("team-halic-2025", T("The rookie team at the Haliç Regional", "Haliç Regional'da çaylak takımımız")),
    ("team-2026", T("Team Magnetar on the steps of Uşakizade Mansion, 2026 season", "Magnetar takımı Uşakizade Köşkü'nün merdivenlerinde, 2026 sezonu")),
    ("team-istanbul-2025", T("In front of Hagia Sophia, İstanbul", "İstanbul'da, Ayasofya'nın önünde")),
    ("team-2024", T("Students and mentors at Uşakizade Mansion, autumn 2024", "Öğrenciler ve mentörler Uşakizade Köşkü'nde, 2024 sonbaharı")),
    ("beach-1", T("Beach clean-up at Sahilevleri", "Sahilevleri kıyı temizliği")),
    ("beach-4", T("Sorting what the sea brought in", "Denizin getirdiklerini ayıklarken")),
    ("beach-3", T("Clean-up day at Sahilevleri", "Sahilevleri'nde temizlik günü")),
    ("p-archaeologist", T("An online conversation with Prof. Dr. Feriştah Alanyalı", "Prof. Dr. Feriştah Alanyalı ile çevrim içi söyleşi")),
    ("n-safety", T("Occupational safety and first aid training", "İş güvenliği ve ilk yardım eğitimi")),
    ("n-republic-2024", T("Republic Day parade, 29 October 2024", "Cumhuriyet Bayramı yürüyüşü, 29 Ekim 2024")),
    ("p-namik-kemal", T("Mini archaeology kits at Namık Kemal Primary School", "Namık Kemal İlkokulu'nda mini arkeoloji kitleri")),
]

# ── Resources ─────────────────────────────────────────────────────────────────
RESOURCES = {
    "kicker": T("Resources", "Kaynaklar"),
    "title": T("New to all this?", "Bu dünyaya yeni mi adım atıyorsunuz?"),
    "items": [
        {"tag": "FIRST®", "url": "https://www.firstinspires.org/",
         "title": T("For Inspiration and Recognition of Science and Technology", "For Inspiration and Recognition of Science and Technology"),
         "text": T("A non-profit robotics community, founded in 1989, that prepares young people for the future "
                   "through team-based robotics programmes for ages 5 to 18.",
                   "1989'da kurulan, 5-18 yaş arası gençleri takım temelli robotik programlarıyla geleceğe "
                   "hazırlayan, kâr amacı gütmeyen bir robotik topluluğu.")},
        {"tag": "FRC", "url": "https://www.firstinspires.org/programs/frc/",
         "title": T("FIRST Robotics Competition", "FIRST Robotics Competition"),
         "text": T("Starting with a kit of parts, teams of high-school students design, program and build "
                   "industrial-size robots to play a new game, revealed each January, in three-team alliances.",
                   "Lise öğrencilerinden oluşan takımlar, bir parça kitinden yola çıkarak her ocak ayında açıklanan "
                   "yeni oyun için endüstriyel boyutta robotlar tasarlar, programlar ve üretir; üç takımlı "
                   "ittifaklar hâlinde yarışır.")},
        {"tag": "Open source", "url": "https://magnetar10205.github.io/MagnetarScoutingFront-end/",
         "title": T("Magnetar Scouting", "Magnetar Scouting"),
         "text": T("Our match-scouting web app, in Turkish and English. The code is on our GitHub account.",
                   "Türkçe ve İngilizce maç gözlem uygulamamız. Kodu GitHub hesabımızda.")},
        {"tag": "PDF", "url": "https://drive.google.com/file/d/1EOPEalaXze-kVMoxVOCYEogNpdMrWDMn/view?usp=sharing",
         "title": T("Magnetar Science and Tech Journal", "Magnetar Bilim ve Teknoloji Dergisi"),
         "text": T("Articles on science and technology written by our team members.",
                   "Takım üyelerimizin kaleme aldığı bilim ve teknoloji yazıları.")},
        {"tag": "YouTube", "url": "https://www.youtube.com/@Magnetar10205",
         "title": T("Magnetar on YouTube", "YouTube'da Magnetar"),
         "text": T("Turkish versions of the official game animations and field tours for REEFSCAPE and REBUILT.",
                   "REEFSCAPE ve REBUILT'in resmî oyun animasyonlarının ve saha turlarının Türkçe versiyonları.")},
    ],
}


# ── The journey gauge ─────────────────────────────────────────────────────────
# Notes shown next to the distance read-out as the visitor recedes from the star.
WAYPOINTS = [
    {"km": 1.0e3, "text": T("1,000 km. A thought experiment from the physicists who proposed magnetars: any closer, and the magnetic field alone would be lethal.",
                            "1.000 km. Magnetar kuramını öneren fizikçilerin düşünce deneyi: daha yakında manyetik alan tek başına öldürücü olurdu.")},
    {"km": 1.9e5, "text": T("Halfway to the Moon. NASA's favourite comparison: from here a magnetar would still wipe every credit card on Earth.",
                            "Ay yolunun yarısı. NASA'nın sevdiği benzetme: bir magnetar buradan bile Dünya'daki bütün kredi kartlarını silerdi.")},
    {"km": 1.496e8, "text": T("One astronomical unit: the distance from the Earth to the Sun.",
                              "Bir astronomik birim: Dünya ile Güneş arasındaki uzaklık.")},
    {"km": 9.461e12, "text": T("One light-year. The star's light now needs a year to reach you.",
                               "Bir ışık yılı. Yıldızın ışığı artık size bir yılda ulaşıyor.")},
    {"km": 2.6e17, "text": T("About 28,000 light-years: the distance of SGR 1806-20. From this far, its 2004 flare still measurably changed Earth's upper atmosphere.",
                             "Yaklaşık 28.000 ışık yılı: SGR 1806-20'nin uzaklığı. 2004'teki parlaması bu uzaklıktan bile Dünya'nın üst atmosferinde ölçülebilir değişikliklere yol açtı.")},
]

CLOSING = {
    "quote": T("The truest guide in life is science.", "Hayatta en hakiki mürşit ilimdir."),
    "by": "Mustafa Kemal Atatürk",
    "line": T("Every 7.56 seconds the signal returns. So do we, season after season.",
              "Sinyal her 7,56 saniyede bir geri döner. Biz de öyle: her sezon, yeniden."),
}

# ── Small interface texts ─────────────────────────────────────────────────────
UI = {
    "nav": [
        ("about", T("About", "Hakkımızda")),
        ("structure", T("Team", "Takım")),
        ("seasons", T("Seasons", "Sezonlar")),
        ("impact", T("Projects", "Projeler")),
        ("sponsors", T("Sponsors", "Sponsorlar")),
        ("gallery", T("Gallery", "Galeri")),
        ("news", T("News", "Haberler")),
        ("contact", T("Contact", "İletişim")),
    ],
    "skip": T("Skip to content", "İçeriğe geç"),
    "skip_intro": T("Skip intro", "Girişi geç"),
    "boot": T("Acquiring signal", "Sinyal aranıyor"),
    "eyebrow": T("FIRST® Robotics Competition · Team 10205", "FIRST® Robotics Competition · Takım 10205"),
    "cta_explore": T("Meet the team", "Takımla tanışın"),
    "cta_support": T("Support us", "Bize destek olun"),
    "scroll": T("Scroll to pull away", "Uzaklaşmak için kaydırın"),
    "hud_period": T("Spin period", "Dönme periyodu"),
    "hud_field": T("Surface field", "Yüzey alanı"),
    "hud_home": T("Home", "Merkez"),
    "hud_rookie": T("Rookie year", "Çaylak yılı"),
    "alt_label": T("Altitude", "Yükseklik"),
    "field_label": T("Field", "Alan"),
    "gauge_dist": T("Distance from star", "Yıldıza uzaklık"),
    "gauge_field": T("Local field", "Yerel alan"),
    "gauge_light": T("Light-time", "Işık süresi"),
    "burst": T("Starquake detected", "Yıldız depremi algılandı"),
    "menu": T("Menu", "Menü"),
    "close": T("Close", "Kapat"),
    "lang": T("Türkçe", "English"),
    "lang_label": T("Sayfayı Türkçe görüntüle", "View this page in English"),
    "sound_on": T("Sound on", "Ses açık"),
    "sound_off": T("Sound off", "Ses kapalı"),
    "sound_label": T("Toggle ambient sound", "Ortam sesini aç/kapat"),
    "read_more": T("Read more", "Devamını oku"),
    "source": T("Source", "Kaynak"),
    "official_results": T("Official FIRST event page", "Resmî FIRST etkinlik sayfası"),
    "record": T("Record (W–L–T)", "Skor (G–M–B)"),
    "rank": T("Qualification rank", "Sıralama"),
    "of": T("of", "/"),
    "event": T("Event", "Etkinlik"),
    "dates": T("Dates", "Tarih"),
    "place": T("Place", "Yer"),
    "award": T("Award", "Ödül"),
    "game": T("Game", "Oyun"),
    "matches_title": T("Qualification matches · our alliance's score", "Sıralama maçları · ittifakımızın skoru"),
    "win": T("Win", "Galibiyet"),
    "loss": T("Loss", "Mağlubiyet"),
    "tie": T("Tie", "Beraberlik"),
    "match": T("Qualification", "Sıralama maçı"),
    "with": T("with", "ittifak:"),
    "vs": T("vs", "rakip:"),
    "upcoming": T("Upcoming", "Yaklaşan"),
    "days": T("days", "gün"), "hours": T("hours", "saat"), "minutes": T("min", "dk"), "seconds": T("s", "sn"),
    "season": T("season", "sezonu"),
    "prev": T("Previous", "Önceki"), "next": T("Next", "Sonraki"),
    "photo_missing": T("Photo coming soon", "Fotoğraf yakında"),
    "contact_kicker": T("Contact", "İletişim"),
    "contact_title": T("Open a channel.", "Bir kanal açın."),
    "contact_intro": T(
        "Sponsorship, a visit, a question about FRC, or just hello: we would love to hear from you.",
        "Sponsorluk, bir ziyaret, FRC hakkında bir soru ya da yalnızca bir merhaba: sizden haber almak isteriz.",
    ),
    "f_first": T("First name", "Ad"), "f_last": T("Last name", "Soyad"),
    "f_email": T("E-mail", "E-posta"), "f_phone": T("Phone (optional)", "Telefon (isteğe bağlı)"),
    "f_message": T("Message", "Mesaj"), "f_send": T("Send message", "Mesajı gönder"),
    "f_sending": T("Transmitting…", "İletiliyor…"),
    "f_ok": T("Message received. Thank you, we will get back to you.", "Mesajınız ulaştı. Teşekkürler, size dönüş yapacağız."),
    "f_err": T("The message could not be sent. Please try again in a moment.", "Mesaj gönderilemedi. Lütfen biraz sonra yeniden deneyin."),
    "f_invalid": T("Please fill in your name, a valid e-mail address and a message.", "Lütfen adınızı, geçerli bir e-posta adresini ve mesajınızı yazın."),
    "f_static": T("This copy of the site has no message service. Please reach us through the channels listed here.",
                  "Sitenin bu kopyasında mesaj servisi bulunmuyor. Lütfen burada listelenen kanallardan bize ulaşın."),
    "f_privacy": T("Your message is sent only to the Magnetar team and is used only to reply to you.",
                   "Mesajınız yalnızca Magnetar takımına iletilir ve yalnızca size yanıt vermek için kullanılır."),
    "find_us": T("Find us", "Bize ulaşın"),
    "map": T("Open in Maps", "Haritada aç"),
    "coords": T("Coordinates", "Koordinatlar"),
    "follow": T("Follow", "Takip edin"),
    "back_top": T("Return to the surface", "Yüzeye dön"),
    "footer_note": T(
        "Magnetar #10205 is the FIRST Robotics Competition team of İzmir Özel Türk Koleji.",
        "Magnetar #10205, İzmir Özel Türk Koleji'nin FIRST Robotics Competition takımıdır.",
    ),
    "footer_first": T(
        "FIRST®, the FIRST® logo, FIRST® Robotics Competition, REEFSCAPE℠, REBUILT™ and BIOCORE™ are trademarks "
        "of For Inspiration and Recognition of Science and Technology (FIRST).",
        "FIRST®, FIRST® logosu, FIRST® Robotics Competition, REEFSCAPE℠, REBUILT™ ve BIOCORE™; For Inspiration and "
        "Recognition of Science and Technology (FIRST) kuruluşunun markalarıdır.",
    ),
    "footer_rights": T("All rights reserved.", "Tüm hakları saklıdır."),
    "noscript": T("This site uses JavaScript for its animated star. All the content below is still readable without it.",
                  "Bu site, hareketli yıldız için JavaScript kullanır. Aşağıdaki tüm içerik JavaScript olmadan da okunabilir."),
}


# ══════════════════════════════════════════════════════════════════════════════
#  3. RENDERING  —  turns the content above into one HTML page.
#     (You normally do not need to change anything below this line.)
# ══════════════════════════════════════════════════════════════════════════════

LANGS = ("en", "tr")
ASSETS = "assets"          # URL prefix of the asset folder, relative to the page

# Where the star sits while each section is on screen:
#   dist = camera distance in star radii, az/el = orbit angles (radians),
#   x/y  = position on screen (-1..1, 0 = centre), dim = brightness of the star.
# "m" is the variant used on narrow (phone) screens.
CAMERA = {
    "top":       {"dist": 6.6, "az": 0.45, "el": 0.25, "x": 0.40, "y": 0.02, "dim": 1.0,
                  "m": {"dist": 10.5, "x": 0.0, "y": 0.44}},
    "about":     {"dist": 13, "az": 1.55, "el": 0.30, "x": 0.82, "y": 0.62, "dim": 0.55},
    "structure": {"dist": 24, "az": 2.05, "el": 0.14, "x": -0.86, "y": -0.30, "dim": 0.55},
    "seasons":   {"dist": 46, "az": 2.55, "el": 0.22, "x": 0.84, "y": 0.55, "dim": 0.6},
    "impact":    {"dist": 90, "az": 3.05, "el": 0.15, "x": -0.86, "y": 0.62, "dim": 0.7},
    "sponsors":  {"dist": 160, "az": 3.50, "el": 0.20, "x": 0.82, "y": 0.70, "dim": 0.8},
    "gallery":   {"dist": 250, "az": 3.95, "el": 0.12, "x": -0.74, "y": 0.74, "dim": 0.85},
    "news":      {"dist": 380, "az": 4.35, "el": 0.20, "x": 0.80, "y": 0.72, "dim": 0.85},
    "closing":   {"dist": 520, "az": 4.75, "el": 0.16, "x": 0.0, "y": 0.50, "dim": 1.0},
    "contact":   {"dist": 620, "az": 5.15, "el": 0.20, "x": -0.80, "y": 0.66, "dim": 0.9},
}

# Pixel sizes of the optimised photos shipped in magnetar_assets/img: name -> (w, h, small_w, small_h)
PHOTOS = {
    "team-2026": (1500, 844, 760, 428),
    "team-halic-2025": (1500, 1125, 760, 570),
    "stands-halic-2025": (1500, 1125, 760, 570),
    "team-istanbul-2025": (1500, 1125, 760, 570),
    "team-2024": (1500, 1125, 760, 570),
    "beach-1": (1500, 1125, 760, 570),
    "beach-2": (1500, 1125, 760, 570),
    "beach-3": (1500, 1125, 760, 570),
    "beach-4": (1500, 1125, 760, 570),
    "beach-5": (1500, 1125, 760, 570),
    "p-nar-1": (1118, 880, 760, 598),
    "p-nar-2": (1125, 1500, 570, 760),
    "p-nar-3": (1500, 1000, 760, 507),
    "p-losev-stem": (1500, 1125, 760, 570),
    "p-chess": (1500, 1125, 760, 570),
    "p-namik-kemal": (1500, 1125, 760, 570),
    "p-tangerine": (736, 1048, 534, 760),
    "p-losev-play": (1170, 1313, 677, 760),
    "p-lego": (1500, 1125, 760, 570),
    "p-nursing": (1500, 1125, 760, 570),
    "p-archaeologist": (1500, 1125, 760, 570),
    "n-safety": (1500, 1125, 760, 570),
    "n-republic-2024": (1125, 1500, 570, 760),
    "n-republic-2024-poster": (685, 654, 685, 654),
    "n-nov10-2024": (1080, 1080, 760, 760),
    "n-kickoff-2027": (1000, 1500, 507, 760),
    "n-republic-2026": (1254, 1254, 760, 760),
    "n-nov10-2026": (1060, 1500, 537, 760),
    "n-journal": (442, 298, 442, 298),
}

_LINK_RE = re.compile(r"\[([^\]]+)\]\(((?:https?://|mailto:|#)[^\s)]+)\)")


def esc(value):
    return html.escape(str(value), quote=True)


def fmt(text):
    """Escape a piece of content and apply the tiny mark-up described in the CONTENT section."""
    s = esc(text)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\^(.+?)\^", r"<sup>\1</sup>", s)

    def link(m):
        url = m.group(2)
        ext = "" if url.startswith("#") else ' target="_blank" rel="noopener"'
        return '<a href="%s"%s>%s</a>' % (url, ext, m.group(1))

    return _LINK_RE.sub(link, s)


def t(x, tag="span", cls=""):
    """Both language versions of a text; the style sheet shows the active one."""
    if isinstance(x, str):
        return fmt(x)
    c = ("i18n " + cls).strip()
    return "".join('<%s class="%s" lang="%s">%s</%s>' % (tag, c, lang, fmt(x[lang]), tag) for lang in LANGS)


def plain(x, lang="en"):
    """Text without mark-up, for attributes such as alt and aria-label."""
    s = x if isinstance(x, str) else x[lang]
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\^(.+?)\^", r"\1", s)
    return _LINK_RE.sub(r"\1", s)


def paras(x, cls="prose"):
    out = []
    for lang in LANGS:
        ps = "".join("<p>%s</p>" % fmt(p.strip()) for p in x[lang].split("\n\n") if p.strip())
        out.append('<div class="i18n %s" lang="%s">%s</div>' % (cls, lang, ps))
    return "".join(out)


def attrs(**kw):
    """Translated attributes: written in English, with both versions attached for the language switch."""
    data = {k.replace("_", "-"): {"en": plain(v, "en"), "tr": plain(v, "tr")} for k, v in kw.items()}
    first = " ".join('%s="%s"' % (k, esc(v["en"])) for k, v in data.items())
    return "%s data-i18n='%s'" % (first, esc(json.dumps(data, ensure_ascii=False)).replace("&#x27;", "&#39;"))


def ico(name, cls=""):
    return '<svg class="ico %s" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#i-%s"/></svg>' % (cls, name)


def photo(key, alt, sizes="(min-width: 900px) 50vw, 100vw", eager=False, small_only=False):
    """An <img> for a photo in the asset folder, with a small and a large version when available."""
    if key in PHOTOS:
        w, h, sw, sh = PHOTOS[key]
        small = "%s/img/%s-sm.webp" % (ASSETS, key)
        large = "%s/img/%s.webp" % (ASSETS, key)
        if small_only:
            src = 'src="%s" width="%d" height="%d"' % (small, sw, sh)
        else:
            src = 'src="%s" srcset="%s %dw, %s %dw" sizes="%s" width="%d" height="%d"' % (small, small, sw, large, w, sizes, w, h)
    else:                                   # any other file dropped into the folder
        src = 'src="%s/img/%s"' % (ASSETS, esc(key))
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return '<img %s %s decoding="async" %s>' % (src, attrs(alt=alt), load)


def frame(key, alt, caption=None, sizes="(min-width: 900px) 50vw, 100vw", cls="", reveal="wipe"):
    cap = "<figcaption>%s</figcaption>" % t(caption) if caption else "<figcaption></figcaption>"
    rv = ' data-reveal="%s"' % reveal if reveal else ""
    return ('<figure class="frame %s"%s><div class="frame__img" data-img data-missing="%s">%s</div>%s</figure>'
            % (cls, rv, esc(UI["photo_missing"]["en"]), photo(key, alt, sizes), cap))


def head(no, kicker, title, intro=None, tag="h2"):
    out = ['<header class="sec__head">',
           '<p class="kicker" data-reveal><span class="kicker__no">%s</span>%s</p>' % (no, t(kicker)),
           '<%s class="sec__title display" data-reveal data-d="1">%s</%s>' % (tag, t(title), tag)]
    if intro:
        out.append('<p class="sec__intro" data-reveal data-d="2">%s</p>' % t(intro))
    out.append("</header>")
    return "".join(out)


def cam(section):
    return " data-cam='%s'" % json.dumps(CAMERA[section], separators=(",", ":"))


SPRITE = """<svg class="sprite" aria-hidden="true" focusable="false"><defs>
<symbol id="i-arrow" viewBox="0 0 24 24"><path d="M4 12h16M14 6l6 6-6 6"/></symbol>
<symbol id="i-out" viewBox="0 0 24 24"><path d="M7 17L17 7M8 7h9v9"/></symbol>
<symbol id="i-down" viewBox="0 0 24 24"><path d="M12 4v16M6 14l6 6 6-6"/></symbol>
<symbol id="i-up" viewBox="0 0 24 24"><path d="M12 20V4M6 10l6-6 6 6"/></symbol>
<symbol id="i-close" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></symbol>
<symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 8h16M4 16h16"/></symbol>
<symbol id="i-prev" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></symbol>
<symbol id="i-next" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></symbol>
<symbol id="i-sound" viewBox="0 0 24 24"><path d="M4 10v4h3l5 4V6l-5 4H4zM16 9a4 4 0 010 6M18.6 6.4a8 8 0 010 11.2"/></symbol>
<symbol id="i-mute" viewBox="0 0 24 24"><path d="M4 10v4h3l5 4V6l-5 4H4zM16.5 9.5l5 5M21.5 9.5l-5 5"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s7-6.2 7-11.5a7 7 0 00-14 0C5 14.8 12 21 12 21zM12 12a2.5 2.5 0 100-5 2.5 2.5 0 000 5z"/></symbol>
<symbol id="i-mail" viewBox="0 0 24 24"><path d="M3.5 6h17v12h-17zM4 7l8 6 8-6"/></symbol>
<symbol id="i-youtube" viewBox="0 0 24 24"><path d="M3.5 8.2a2.7 2.7 0 012.7-2.7h11.6a2.7 2.7 0 012.7 2.7v7.6a2.7 2.7 0 01-2.7 2.7H6.200a2.7 2.7 0 01-2.7-2.7V8.2zM10.200 9.2l4.6 2.8-4.6 2.8V9.2z"/></symbol>
<symbol id="i-instagram" viewBox="0 0 24 24"><path d="M7 3.5h10A3.5 3.5 0 0120.5 7v10a3.5 3.5 0 01-3.5 3.5H7A3.5 3.5 0 013.5 17V7A3.5 3.5 0 017 3.5zM12 8.3a3.7 3.7 0 100 7.4 3.7 3.7 0 000-7.4zM17.2 6.8h.01"/></symbol>
<symbol id="i-linkedin" viewBox="0 0 24 24"><path d="M5 9.500v10M5 5.200v.01M10 19.5v-5.800a3.200 3.200 0 016.4 0v5.800M10 9.500v10M4 3.500h16.500v17H4z" stroke-width="1.5"/></symbol>
<symbol id="i-github" viewBox="0 0 24 24"><path d="M8.500 7l-5 5 5 5M15.500 7l5 5-5 5M13.300 4.500l-2.600 15"/></symbol>
<symbol id="i-tiktok" viewBox="0 0 24 24"><path d="M14 4v10.500a3.500 3.500 0 11-3.500-3.500M14 4c.400 2.600 2 4.300 4.500 4.600"/></symbol>
<symbol id="i-x" viewBox="0 0 24 24"><path d="M4.500 4.500l15 15M19.500 4.500l-15 15"/></symbol>
<symbol id="i-file" viewBox="0 0 24 24"><path d="M7 3.500h7l4 4v13H7zM14 3.500v4h4M9.500 13h5M9.500 16.500h5"/></symbol>
<symbol id="g-waves" viewBox="0 0 120 120"><g fill="none" stroke="#22d3ff" stroke-width="1"><circle cx="60" cy="60" r="8" fill="#c9f4ff" stroke="none"/><circle cx="60" cy="60" r="20" opacity=".9"/><circle cx="60" cy="60" r="33" opacity=".6"/><circle cx="60" cy="60" r="46" opacity=".35" stroke="#8f6bff"/><circle cx="60" cy="60" r="58" opacity=".18" stroke="#8f6bff"/></g></symbol>
</defs></svg>"""


# ── chrome: navigation, gauge, boot screen ────────────────────────────────────

def render_nav():
    links = "".join('<a href="#%s" data-nav="%s">%s</a>' % (sid, sid, t(label)) for sid, label in UI["nav"])
    menu = "".join('<a href="#%s" style="--i:%d"><small>%02d</small>%s</a>' % (sid, i, i + 1, t(label))
                   for i, (sid, label) in enumerate(UI["nav"]))
    dots = "".join('<a class="gauge__dot" href="#%s" data-nav="%s"><span>%s</span></a>' % (sid, sid, t(label))
                   for sid, label in [("top", T("Start", "Başlangıç"))] + UI["nav"])
    return f"""
<header class="nav" id="nav">
  <a class="nav__brand" href="#top" {attrs(aria_label=T("Magnetar #10205, back to the top", "Magnetar #10205, sayfa başına dön"))}>
    <img src="{ASSETS}/img/logo-sm.webp" width="420" height="359" alt="" decoding="async">
    <span>MAGNETAR <em>#10205</em></span>
  </a>
  <nav class="nav__links" {attrs(aria_label=T("Sections", "Bölümler"))}>{links}</nav>
  <div class="nav__tools">
    <button class="tool tool--sound" id="sound" type="button" aria-pressed="false" {attrs(aria_label=UI["sound_label"], title=UI["sound_label"])}>{ico("sound", "on")}{ico("mute", "off")}</button>
    <button class="tool tool--lang" id="lang" type="button" {attrs(aria_label=UI["lang_label"], title=UI["lang_label"])}><span class="i18n" lang="en">TR</span><span class="i18n" lang="tr">EN</span></button>
    <button class="tool tool--menu" id="menu-btn" type="button" aria-expanded="false" aria-controls="menu" {attrs(aria_label=UI["menu"])}>{ico("menu")}</button>
  </div>
</header>
<nav class="menu" id="menu" {attrs(aria_label=UI["menu"])}>{menu}</nav>
<nav class="gauge" id="gauge" {attrs(aria_label=T("Jump to a section", "Bir bölüme git"))}><div class="gauge__track">{dots}</div></nav>
<aside class="odo" id="odo" aria-hidden="true">
  <p class="odo__note" id="g-note"></p>
  <div class="odo__box"><span>{t(UI["gauge_dist"])}</span><b id="g-dist">66 km</b><span id="g-k2">{t(UI["gauge_field"])}</span><b id="g-v2">3.5 × 10¹² G</b></div>
</aside>
<div class="toast" id="toast" role="status" aria-live="polite"></div>"""


def render_boot():
    return f"""
<div class="boot" id="boot" aria-hidden="true"><div class="boot__core"><div class="boot__rings"><i></i><i></i><i></i></div><p class="boot__txt">{t(UI["boot"])}</p></div></div>
<div class="intro-hud" id="intro-hud">
  <div class="intro-hud__read" aria-hidden="true">
    <span><b>{t(UI["alt_label"])}</b><i id="ih-alt">0.12 km</i></span>
    <span><b>{t(UI["field_label"])}</b><i id="ih-b">1.0 × 10¹⁵ G</i></span>
  </div>
  <button class="intro-hud__skip" id="skip-intro" type="button">{t(UI["skip_intro"])}</button>
</div>"""


# ── sections ──────────────────────────────────────────────────────────────────

def render_hero():
    w, h = 1072, 916
    gloss = '<p class="hero__gloss i18n" lang="tr">%s</p>' % esc(TEAM["slogan_gloss"]["tr"]) if TEAM["slogan_gloss"]["tr"] else ""
    return f"""
<section class="hero" id="top"{cam("top")} {attrs(aria_label=T("Magnetar #10205", "Magnetar #10205"))}>
  <div class="hero__inner"><div class="hero__col">
    <p class="eyebrow"><i class="beat"></i>{t(UI["eyebrow"])}</p>
    <h1 class="hero__brand"><img class="hero__logo" src="{ASSETS}/img/logo.webp" width="{w}" height="{h}" alt="Magnetar #10205" decoding="async" fetchpriority="high"></h1>
    <p class="hero__slogan"><span>{esc(TEAM["slogan"][0])}</span><span class="grad">{esc(TEAM["slogan"][1])}</span></p>
    {gloss}
    <p class="hero__lead lead">{t(TEAM["lead"])}</p>
    <div class="hero__cta">
      <a class="btn btn--primary" href="#about" data-magnetic>{t(UI["cta_explore"])}{ico("down")}</a>
      <a class="btn btn--ghost" href="#sponsors" data-magnetic>{t(UI["cta_support"])}</a>
    </div>
  </div></div>
  <dl class="hud">
    <div class="hud__item"><dt>{t(UI["hud_period"])}</dt><dd><i class="beat"></i><span class="i18n" lang="en">7.56 s</span><span class="i18n" lang="tr">7,56 sn</span></dd></div>
    <div class="hud__item"><dt>{t(UI["hud_field"])}</dt><dd>~10<sup>15</sup> G</dd></div>
    <div class="hud__item"><dt>{t(UI["hud_home"])}</dt><dd>{t(TEAM["city"])} · 38.40°N</dd></div>
    <div class="hud__item"><dt>{t(UI["hud_rookie"])}</dt><dd>{TEAM["rookie_year"]}</dd></div>
    <a class="scrollcue" href="#stats">{t(UI["scroll"])}<i></i></a>
  </dl>
</section>"""


def render_stats():
    items = []
    for i, s in enumerate(STATS):
        suffix = "<small>%s</small>" % esc(s["suffix"]) if s.get("suffix") else ""
        plain_attr = ' data-plain="1"' if s.get("plain") else ""
        items.append('<li data-reveal data-d="%d"><span class="stat__v"><span data-count="%d"%s>%d</span>%s</span><span class="stat__l">%s</span></li>'
                     % (i, s["value"], plain_attr, s["value"], suffix, t(s["label"])))
    return '<section class="stats" id="stats" %s><ul>%s</ul></section>' % (
        attrs(aria_label=T("The team in numbers", "Rakamlarla takım")), "".join(items))


def render_about():
    a = ABOUT
    return f"""
<section class="sec about" id="about"{cam("about")}>
  <div class="wrap">
    <div class="about__grid">
      <div class="about__text">
        {head("01", a["kicker"], a["title"])}
        <div data-reveal data-d="2">{paras(a["body"])}</div>
      </div>
      {frame(a["photo"], a["photo_caption"], a["photo_caption"], cls="about__photo")}
    </div>
    <div class="vm">
      <article class="vm__card" data-reveal><p class="vm__no">A · {t(T("Where we are going", "Nereye gidiyoruz"))}</p><h3 class="display">{t(a["vision_title"])}</h3>{paras(a["vision"])}</article>
      <article class="vm__card" data-reveal data-d="1"><p class="vm__no">B · {t(T("Why we exist", "Neden varız"))}</p><h3 class="display">{t(a["mission_title"])}</h3>{paras(a["mission"])}</article>
    </div>
  </div>
</section>"""


DIPOLE_SVG = """<svg viewBox="0 0 220 440" aria-hidden="true" focusable="false">
<defs><linearGradient id="flg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22d3ff"/><stop offset="1" stop-color="#8f6bff"/></linearGradient>
<radialGradient id="coreg" cx=".42" cy=".4" r=".7"><stop offset="0" stop-color="#f3fbff"/><stop offset=".3" stop-color="#8fe6ff"/><stop offset=".62" stop-color="#2f6bff"/><stop offset="1" stop-color="#0a1a66"/></radialGradient></defs>
<path class="fl fl--b" d="M110 196V14M110 244v182"/>
<path class="fl" d="M104 197C52 150 52 290 104 243M116 197c52-47 52 93 0 46"/>
<path class="fl fl--b" d="M100 196C12 110 12 330 100 244M120 196c88-86 88 134 0 48"/>
<path class="fl" d="M97 195C-34 60-34 380 97 245M123 195c131-135 131 185 0 50"/>
<circle cx="110" cy="220" r="27" fill="url(#coreg)"/><circle cx="110" cy="220" r="34" fill="none" stroke="#22d3ff" stroke-opacity=".35"/>
<text x="110" y="10" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="11" letter-spacing="2" fill="#22d3ff">N</text>
<text x="110" y="440" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="11" letter-spacing="2" fill="#8f6bff">S</text>
</svg>"""


def render_structure():
    s = STRUCTURE
    poles = []
    for pi, pole in enumerate(s["poles"]):
        teams = "".join('<li class="subteam" data-reveal data-d="%d"><h4>%s</h4><p>%s</p></li>' % (i + 1, t(tm["name"]), t(tm["text"]))
                        for i, tm in enumerate(pole["teams"]))
        poles.append('<div class="pole pole--%s"><div class="pole__head" data-reveal><p class="pole__tag">%s</p><h3 class="display">%s</h3></div><ul class="pole__teams">%s</ul></div>'
                     % ("n" if pi == 0 else "s", t(pole["tag"]), t(pole["name"]), teams))
    return f"""
<section class="sec structure" id="structure"{cam("structure")}>
  <div class="wrap">
    {head("02", s["kicker"], s["title"], s["intro"])}
    <div class="dipole">{poles[0]}<div class="dipole__core" data-reveal="fade">{DIPOLE_SVG}</div>{poles[1]}</div>
  </div>
</section>"""


def _result(us, them):
    return "w" if us > them else ("l" if us < them else "t")


def render_curve(season):
    """The qualification matches of one season as a pulse chart (plain SVG, works without JavaScript)."""
    ms = season["matches"]
    W, H, base, top = 900, 236, 196, 30
    slot = (W - 20) / len(ms)
    bw = min(40.0, slot * 0.42)
    peak = max(m[2] for m in ms)
    bars, trace, rows = [], ["M10 %d" % base], []
    words = {"w": UI["win"], "l": UI["loss"], "t": UI["tie"]}
    for i, (n, colour, us, them, partners, opponents) in enumerate(ms):
        res = _result(us, them)
        h = max(6.0, us / peak * (base - top))
        x = 10 + slot * i + (slot - bw) / 2
        y = base - h
        trace.append("H%.1f L%.1f %.1f H%.1f L%.1f %d" % (x - 7, x, y, x + bw, x + bw + 7, base))
        label = {lang: "%s %d: %s %d–%d" % (UI["match"][lang], n, words[res][lang], us, them) for lang in LANGS}
        bars.append(
            '<g class="bar %s" tabindex="0" role="img" %s data-n="%d" data-us="%d" data-them="%d" data-res="%s" data-with="%s" data-vs="%s" style="--d:%d">'
            '<rect class="hit" x="%.1f" y="0" width="%.1f" height="%d"/><rect class="col" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2"/>'
            '<text class="val" x="%.1f" y="%.1f">%d</text><text x="%.1f" y="%d">Q%d</text></g>'
            % (res, attrs(aria_label=label), n, us, them, res, ", ".join(map(str, partners)), ", ".join(map(str, opponents)), i,
               10 + slot * i, slot, H, x, y, bw, h, x + bw / 2, y - 8, us, x + bw / 2, base + 22, n))
        rows.append("<tr><td>Q%d</td><td>%s</td><td>%d–%d</td><td>%s</td><td>%s</td></tr>"
                    % (n, t(words[res]), us, them, ", ".join(map(str, partners)), ", ".join(map(str, opponents))))
    trace.append("H%d" % (W - 10))
    grid = "".join('<line class="grid" x1="10" x2="%d" y1="%.1f" y2="%.1f"/>' % (W - 10, base - f * (base - top), base - f * (base - top)) for f in (0.5, 1.0))
    w_, l_, t_ = season["record"]
    default = {lang: "%s %d–%d–%d · %s %d %s %d" % (UI["record"][lang], w_, l_, t_, UI["rank"][lang], season["rank"], UI["of"][lang], season["field"]) for lang in LANGS}
    return f"""
<div class="curve" data-reveal="fade" data-curve>
  <div class="curve__head"><p class="curve__title">{t(UI["matches_title"])}</p>
    <p class="curve__legend"><span class="w"><i></i>{t(UI["win"])}</span><span class="l"><i></i>{t(UI["loss"])}</span></p></div>
  <svg viewBox="0 0 {W} {H}" role="group" {attrs(aria_label=UI["matches_title"])}>{grid}<line class="axis" x1="10" x2="{W - 10}" y1="{base}" y2="{base}"/>
    <path class="trace" d="{' '.join(trace)}"/>{"".join(bars)}</svg>
  <p class="curve__read" aria-live="polite" data-default-en="{esc(default['en'])}" data-default-tr="{esc(default['tr'])}">{t(default)}</p>
  <details><summary>{t(T("Show as a table", "Tablo olarak göster"))}</summary>
    <table><thead><tr><th>{t(UI["match"])}</th><th>{t(T("Result", "Sonuç"))}</th><th>{t(T("Score", "Skor"))}</th><th>{t(T("Alliance partners", "İttifak ortakları"))}</th><th>{t(T("Opponents", "Rakipler"))}</th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></details>
</div>"""


def render_programme(items):
    rows = "".join('<li><b>%s</b><span>%s</span></li>' % (esc(when), t(what)) for when, what in items)
    return '<ol class="programme">%s</ol>' % rows


def render_countdowns(season):
    items = []
    for c in season.get("countdowns", []):
        units = "".join('<div><b data-u="%s">--</b><span>%s</span></div>' % (u, t(UI[k]))
                        for u, k in (("d", "days"), ("h", "hours"), ("m", "minutes"), ("s", "seconds")))
        items.append('<div class="count__item" data-countdown="%s"><p class="count__label">%s</p><div class="count__clock" aria-hidden="true">%s</div><p class="count__done" hidden>%s</p></div>'
                     % (esc(c["when"]), t(c["label"]), units, t(c["done"])))
    return '<div class="count" data-reveal="fade" data-d="2">%s</div>' % "".join(items) if items else ""


def render_seasons():
    blocks = []
    for s in SEASONS:
        ev = s["event"]
        facts = ['<div><dt>%s</dt><dd>%s</dd></div>' % (t(UI["event"]), esc(ev["name"])),
                 '<div><dt>%s</dt><dd>%s</dd></div>' % (t(UI["dates"]), t(ev["dates"])),
                 '<div><dt>%s</dt><dd>%s</dd></div>' % (t(UI["place"]), t(ev["place"]))]
        if s["record"]:
            facts.append('<div><dt>%s</dt><dd>%d–%d–%d</dd></div>' % ((t(UI["record"]),) + tuple(s["record"])))
            facts.append('<div><dt>%s</dt><dd>%d %s %d</dd></div>' % (t(UI["rank"]), s["rank"], t(UI["of"]), s["field"]))
        for a in s["awards"]:
            facts.append('<div><dt>%s</dt><dd class="is-award">%s</dd></div>' % (t(UI["award"]), t(a)))
        extra, inline = "", ""
        if s["matches"] and SHOW_MATCH_LOG:
            extra = render_curve(s)
        elif s.get("countdowns"):
            inline = render_countdowns(s)
        game = '<div><dt>%s</dt><dd>%s</dd></div>' % (t(UI["game"]), fmt(s["game_full"]))
        facts.insert(0, game)
        note = '<div class="season__note" data-reveal data-d="3">%s</div>' % paras(s["note"]) if s.get("note") else ""
        if s.get("programme"):
            inline += ('<div class="season__prog" data-reveal data-d="3"><p class="count__label">%s</p>%s<p class="season__prognote prose">%s</p></div>'
                       % (t(s["programme_title"]), render_programme(s["programme"]), t(s["programme_note"])))
        up = " is-upcoming" if s["status"] == "upcoming" else ""
        tagline = t(UI["upcoming"]) if s["status"] == "upcoming" else t(UI["game"])
        blocks.append(f"""
<article class="season{up}" id="season-{s["year"]}">
  <div class="season__year" data-reveal><b>{s["year"]}</b><span>{tagline} · {esc(s["game"])}</span></div>
  <div class="season__body">
    <div class="season__main">
      <h3 class="season__headline display" data-reveal>{t(s["headline"])}</h3>
      <div class="season__summary" data-reveal data-d="1">{paras(s["summary"])}</div>
      <dl class="season__facts" data-reveal data-d="2">{"".join(facts)}</dl>
      {inline}{note}
      <p class="season__links" data-reveal data-d="3"><a class="link" href="{esc(ev["url"])}" target="_blank" rel="noopener">{t(UI["official_results"])}{ico("out")}</a></p>
    </div>
    {frame(s["photo"], s["photo_caption"], s["photo_caption"], sizes="(min-width: 900px) 30vw, 100vw", cls="season__photo")}
    {extra}
  </div>
</article>""")
    a = AWARD
    return f"""
<section class="sec seasons" id="seasons"{cam("seasons")}>
  <div class="wrap">
    {head("03", SEASONS_INTRO["kicker"], SEASONS_INTRO["title"], SEASONS_INTRO["intro"])}
    {"".join(blocks)}
    <article class="award" id="award" data-reveal="fade">
      <div class="award__rays" aria-hidden="true"></div>
      <div class="award__text">
        <p class="kicker">{t(a["kicker"])}</p>
        <h3 class="award__title display grad">{t(a["title"])}</h3>
        <p class="award__body">{t(a["body"])}</p>
        <figure class="citation"><blockquote>{t(a["citation"])}</blockquote><figcaption>{t(a["citation_by"])}</figcaption></figure>
        <p class="award__links"><a class="link" href="{esc(a["citation_url"])}" target="_blank" rel="noopener">{t(T("Awards page on FIRST", "FIRST ödül sayfası"))}{ico("out")}</a>
        <a class="link" href="{esc(a["source"])}" target="_blank" rel="noopener">{t(T("The school's announcement", "Okulumuzun duyurusu"))}{ico("out")}</a></p>
      </div>
      {frame(a["photo"], a["photo_caption"], a["photo_caption"], cls="award__photo", reveal="")}
    </article>
  </div>
</section>"""


def _cat_label(cat):
    return dict(IMPACT["categories"])[cat]


def render_impact():
    figs = "".join('<li data-reveal data-d="%d"><b data-count="%d">%d</b><span>%s</span></li>' % (i, f["value"], f["value"], t(f["label"]))
                   for i, f in enumerate(IMPACT["figures"]))
    chips = "".join('<button class="chip" type="button" data-filter="%s" aria-pressed="%s">%s</button>' % (cid, "true" if cid == "all" else "false", t(label))
                    for cid, label in IMPACT["categories"])
    cards = []
    for i, p in enumerate(PROJECTS):
        if p["photo"]:
            media = '<div class="card__media" data-img>%s</div>' % photo(p["photo"], p["title"], small_only=True)
        else:
            media = '<div class="card__media card__media--none"><svg viewBox="0 0 120 120" aria-hidden="true"><use href="#g-waves"/></svg></div>'
        parts = []
        lead = p["photo"] if p["photo"] and not any(part.get("photo") for part in p["parts"]) else None
        for n_part, part in enumerate(p["parts"]):
            pic = part.get("photo") or (lead if n_part == 0 else None)
            ph = '<div data-img>%s</div>' % photo(pic, part.get("title", p["title"]), sizes="(min-width: 900px) 800px, 100vw") if pic else ""
            ttl = "<h4>%s</h4>" % t(part["title"]) if part.get("title") else ""
            src = '<a class="link" href="%s" target="_blank" rel="noopener">%s%s</a>' % (esc(part["source"]), t(UI["source"]), ico("out")) if part.get("source") else ""
            parts.append('<div class="part">%s%s%s%s</div>' % (ttl, ph, paras(part["text"]), src))
        tag = '<p class="tag">%s <b>· %s</b></p>' % (t(_cat_label(p["cat"])), esc(p["season"]))
        cards.append(f"""
<li class="card" id="p-{p["id"]}" data-cat="{p["cat"]}" data-reveal data-d="{i % 3}">
  <button class="card__open" type="button" aria-haspopup="dialog" data-open="p-{p["id"]}">
    {media}
    <span class="card__body">{tag}<h3>{t(p["title"])}</h3><span class="card__sum">{t(p["summary"])}</span><span class="card__more">{t(UI["read_more"])}{ico("arrow")}</span></span>
  </button>
  <div class="card__full" data-full data-tag="{esc(plain(_cat_label(p['cat'])))} · {esc(p['season'])}"><h3 class="display">{t(p["title"])}</h3>{"".join(parts)}</div>
</li>""")
    return f"""
<section class="sec impact" id="impact"{cam("impact")}>
  <div class="wrap">
    {head("04", IMPACT["kicker"], IMPACT["title"], IMPACT["intro"])}
    <ul class="figures">{figs}</ul>
    <div class="chips" role="group" {attrs(aria_label=T("Filter projects", "Projeleri filtrele"))}>{chips}</div>
    <ul class="cards" id="cards">{"".join(cards)}</ul>
  </div>
</section>"""


def render_sponsors():
    tiles = []
    for i, s in enumerate(SPONSORS):
        link = '<a href="%s" target="_blank" rel="noopener" aria-label="%s"></a>' % (esc(s["url"]), esc(s["name"])) if s.get("url") else ""
        tiles.append('<li class="sp%s" data-img style="--bg:%s" data-reveal="%s" data-d="%d"><img src="%s/img/%s" alt="%s" loading="lazy" decoding="async"><span class="sp__name">%s</span>%s</li>'
                     % (" sp--plain" if s.get("plain") else "", esc(s["bg"]), "fade" if s.get("plain") else "scale", i % 6, ASSETS, esc(s["logo"]), esc(s["name"]), esc(s["name"]), link))
    si = SPONSORS_INTRO
    return f"""
<section class="sec sponsors" id="sponsors"{cam("sponsors")}>
  <div class="wrap">
    {head("05", si["kicker"], si["title"], si["intro"])}
    <ul class="wall">{"".join(tiles)}</ul>
    <div class="support" data-reveal>
      <div><h3 class="display">{t(si["cta_title"])}</h3><p>{t(si["cta"])}</p></div>
      <a class="btn btn--primary" href="#contact" data-magnetic>{t(UI["contact_title"])}{ico("arrow")}</a>
    </div>
  </div>
</section>"""


def render_gallery():
    shots = []
    for i, (key, cap) in enumerate(GALLERY):
        full = "%s/img/%s.webp" % (ASSETS, key) if key in PHOTOS else "%s/img/%s" % (ASSETS, esc(key))
        shots.append('<button class="shot" type="button" data-img data-full="%s" data-i="%d" %s>%s<span class="shot__cap">%s</span></button>'
                     % (full, i, attrs(aria_label=cap), photo(key, cap, small_only=True), t(cap)))
    return f"""
<section class="sec gallery" id="gallery"{cam("gallery")}>
  <div class="wrap">
    <header class="sec__head">
      <div><p class="kicker" data-reveal><span class="kicker__no">06</span>{t(GALLERY_INTRO["kicker"])}</p><h2 class="sec__title display" data-reveal data-d="1">{t(GALLERY_INTRO["title"])}</h2></div>
      <div class="strip-nav" data-reveal data-d="2">
        <button class="tool" type="button" id="strip-prev" {attrs(aria_label=UI["prev"])}>{ico("prev")}</button>
        <button class="tool" type="button" id="strip-next" {attrs(aria_label=UI["next"])}>{ico("next")}</button>
      </div>
    </header>
    <div class="strip" id="strip" tabindex="0" {attrs(aria_label=GALLERY_INTRO["kicker"])}>{"".join(shots)}</div>
  </div>
</section>"""


_MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
           "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]}


def date_label(iso):
    y, m, d = (int(v) for v in iso.split("-"))
    return T("%d %s %d" % (d, _MONTHS["en"][m - 1], y), "%d %s %d" % (d, _MONTHS["tr"][m - 1], y))


def render_news():
    rows = []
    for n in NEWS:
        when = date_label(n["date"]) if n.get("date") else n.get("date_label", T("Team journal", "Takım günlüğü"))
        first = {lang: plain(n["text"][lang].split("\n\n")[0], lang) for lang in LANGS}
        thumb = '<span class="tx__thumb" data-img>%s</span>' % photo(n["photo"], n["title"], small_only=True) if n.get("photo") else '<span class="tx__thumb"></span>'
        pic = '<div data-img>%s</div>' % photo(n["photo"], n["title"], sizes="(min-width: 900px) 800px, 100vw") if n.get("photo") else ""
        link = ""
        if n.get("link"):
            link = '<a class="link" href="%s" target="_blank" rel="noopener">%s%s</a>' % (esc(n["link"][0]), t(n["link"][1]), ico("out"))
        rows.append(f"""
<li class="tx" id="n-{n["id"]}" data-reveal>
  <button class="tx__open" type="button" aria-haspopup="dialog" data-open="n-{n["id"]}">
    <span class="tx__date">{t(when)}</span>
    <span><span class="tx__title">{t(n["title"])}</span><span class="tx__sum">{t(first)}</span></span>
    {thumb}{ico("arrow")}
  </button>
  <div class="tx__full" data-full data-tag="{esc(plain(when))}"><h3 class="display">{t(n["title"])}</h3><div class="part">{pic}{paras(n["text"])}{link}</div></div>
</li>""")
    res = "".join('<a class="res__item" href="%s" target="_blank" rel="noopener" data-reveal data-d="%d"><span class="res__tag">%s</span><h4>%s</h4><p>%s</p>%s</a>'
                  % (esc(r["url"]), i, esc(r["tag"]), t(r["title"]), t(r["text"]), ico("out")) for i, r in enumerate(RESOURCES["items"]))
    return f"""
<section class="sec news" id="news"{cam("news")}>
  <div class="wrap">
    {head("07", NEWS_INTRO["kicker"], NEWS_INTRO["title"], NEWS_INTRO["intro"])}
    <ul class="tx-list">{"".join(rows)}</ul>
    <div class="res" id="resources">
      <p class="kicker" data-reveal>{t(RESOURCES["kicker"])}</p>
      <h3 class="sec__title display" data-reveal data-d="1">{t(RESOURCES["title"])}</h3>
      <div class="res__grid">{res}</div>
    </div>
  </div>
</section>"""


def render_closing():
    c = CLOSING
    return f"""
<section class="closing" id="closing"{cam("closing")}>
  <blockquote data-reveal="fade">
    <p class="closing__q display">{t(c["quote"])}</p>
    <footer class="closing__by">{esc(c["by"])}</footer>
    <p class="closing__line">{t(c["line"])}</p>
  </blockquote>
</section>"""


def render_contact():
    c = CONTACT
    socials = []
    for key, label, icon in (("instagram", "Instagram", "instagram"), ("youtube", "YouTube", "youtube"), ("tiktok", "TikTok", "tiktok"),
                             ("linkedin", "LinkedIn", "linkedin"), ("github", "GitHub", "github"), ("x", "X", "x")):
        if c.get(key):
            socials.append('<a href="%s" target="_blank" rel="noopener me">%s%s</a>' % (esc(c[key]), ico(icon), label))
    if c.get("email"):
        socials.append('<a href="mailto:%s">%s%s</a>' % (esc(c["email"]), ico("mail"), esc(c["email"])))
    lat, lon = c["lat"], c["lon"]
    return f"""
<section class="sec contact" id="contact"{cam("contact")}>
  <div class="wrap">
    {head("08", UI["contact_kicker"], UI["contact_title"], UI["contact_intro"])}
    <div class="contact__grid">
      <div class="info" data-reveal>
        <div><p class="info__k">{t(UI["find_us"])}</p><p class="info__v"><strong>{t(c["campus"])}</strong><br>{t(c["address"])}</p></div>
        <div><p class="info__k">{t(UI["coords"])}</p><p class="info__v mono">{lat:.4f}° N · {lon:.4f}° E</p>
          <p class="info__v"><a class="link" href="{esc(c["maps_url"])}" target="_blank" rel="noopener">{ico("pin")}{t(UI["map"])}</a></p></div>
        <div><p class="info__k">{t(UI["follow"])}</p><div class="socials">{"".join(socials)}
          <a href="{esc(c["tba_url"])}" target="_blank" rel="noopener">{ico("out")}The Blue Alliance</a>
          <a href="{esc(c["first_url"])}" target="_blank" rel="noopener">{ico("out")}FIRST</a></div></div>
      </div>
      <form class="form" id="contact-form" method="post" action="api/contact" novalidate data-reveal data-d="1">
        <div class="field"><label for="f-first">{t(UI["f_first"])}</label><input id="f-first" name="first_name" type="text" autocomplete="given-name" maxlength="80" required></div>
        <div class="field"><label for="f-last">{t(UI["f_last"])}</label><input id="f-last" name="last_name" type="text" autocomplete="family-name" maxlength="80" required></div>
        <div class="field"><label for="f-email">{t(UI["f_email"])}</label><input id="f-email" name="email" type="email" autocomplete="email" maxlength="160" required></div>
        <div class="field"><label for="f-phone">{t(UI["f_phone"])}</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" maxlength="40"></div>
        <div class="field field--full"><label for="f-msg">{t(UI["f_message"])}</label><textarea id="f-msg" name="message" maxlength="4000" required></textarea></div>
        <div class="hp" aria-hidden="true"><label for="f-web">Website</label><input id="f-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
        <div class="form__foot"><p class="form__privacy">{t(UI["f_privacy"])}</p>
          <button class="btn btn--primary" type="submit" data-magnetic>{t(UI["f_send"])}{ico("arrow")}</button></div>
        <p class="form__status" id="form-status" role="status" aria-live="polite"></p>
      </form>
    </div>
  </div>
</section>"""


def render_footer():
    year = datetime.date.today().year
    nav = UI["nav"]
    col = lambda items: "".join('<li><a href="#%s">%s</a></li>' % (sid, t(label)) for sid, label in items)
    return f"""
<footer class="footer">
  <p class="footer__mark" aria-hidden="true">MAGNETAR</p>
  <div class="footer__grid wrap">
    <div class="footer__about"><img class="footer__logo" src="{ASSETS}/img/logo-sm.webp" width="420" height="359" alt="Magnetar #10205" loading="lazy" decoding="async">
      <p>{t(UI["footer_note"])}</p></div>
    <nav {attrs(aria_label=T("Footer", "Alt menü"))}><h4>{t(T("Explore", "Keşfet"))}</h4><ul>{col(nav[:5])}</ul></nav>
    <nav {attrs(aria_label=T("Footer, continued", "Alt menü, devam"))}><h4>{t(T("More", "Daha fazlası"))}</h4><ul>{col(nav[5:])}<li><a href="#resources">{t(RESOURCES["kicker"])}</a></li></ul></nav>
    <div><h4>{t(UI["find_us"])}</h4><p>{t(CONTACT["campus"])}<br>{t(CONTACT["address"])}</p>
      <p style="margin-top:1rem"><a class="link" href="#top" id="back-top">{ico("up")}{t(UI["back_top"])}</a></p></div>
  </div>
  <div class="footer__base wrap">
    <p>© {year} Magnetar #10205 · {t(UI["footer_rights"])}</p>
    <p class="footer__legal">{t(UI["footer_first"])}</p>
  </div>
</footer>"""


def render_dialogs():
    return f"""
<dialog class="modal" id="modal" aria-labelledby="modal-tag">
  <div class="modal__bar"><p class="tag" id="modal-tag"></p><button class="tool" type="button" data-close {attrs(aria_label=UI["close"])}>{ico("close")}</button></div>
  <div class="modal__body" id="modal-body"></div>
</dialog>
<dialog class="lightbox" id="lightbox" {attrs(aria_label=GALLERY_INTRO["kicker"])}>
  <div class="lightbox__stage"><img id="lb-img" alt="">
    <button class="tool lightbox__close" type="button" data-close {attrs(aria_label=UI["close"])}>{ico("close")}</button>
    <button class="tool lightbox__prev" type="button" id="lb-prev" {attrs(aria_label=UI["prev"])}>{ico("prev")}</button>
    <button class="tool lightbox__next" type="button" id="lb-next" {attrs(aria_label=UI["next"])}>{ico("next")}</button></div>
  <p class="lightbox__cap" id="lb-cap"></p>
</dialog>"""


# ── the whole page ────────────────────────────────────────────────────────────

PAGE_TITLE = T("Magnetar #10205 · FIRST Robotics Competition Team · İzmir Özel Türk Koleji",
               "Magnetar #10205 · FIRST Robotics Competition Takımı · İzmir Özel Türk Koleji")

# Runs before anything is drawn: picks the language and switches the intro on.
HEAD_JS = (
    "(function(){var d=document.documentElement,l=null;d.classList.remove('no-js');d.classList.add('js');"
    "try{l=new URLSearchParams(location.search).get('lang')||localStorage.getItem('mag-lang')}catch(e){}"
    "if(l!=='tr'&&l!=='en'){l=((navigator.language||'en').toLowerCase().indexOf('tr')===0)?'tr':'en'}"
    "d.setAttribute('data-lang',l);d.lang=l;"
    "try{if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&!(location.hash.length>1&&location.hash!=='#top'))d.classList.add('intro-on')}catch(e){}"
    "})();"
)

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%23040618'/%3E"
           "%3Ccircle cx='32' cy='32' r='16' fill='none' stroke='%238f6bff' stroke-width='2' opacity='.75'/%3E"
           "%3Cpath d='M32 5l4.4 22.6L59 32l-22.600 4.400L32 59l-4.400-22.600L5 32l22.600-4.400z' fill='%23f3fbff'/%3E"
           "%3Ccircle cx='32' cy='32' r='5' fill='%2322d3ff'/%3E%3C/svg%3E")


def page_config(static):
    """Values the script needs, embedded in the page as JSON."""
    keys = ("burst", "win", "loss", "tie", "with", "vs", "gauge_field", "gauge_light",
            "f_sending", "f_ok", "f_err", "f_invalid", "f_static")
    return {
        "ui": {k: UI[k] for k in keys},
        "waypoints": WAYPOINTS,
        "title": PAGE_TITLE,
        "description": TEAM["description"],
        "static": bool(static),
    }


def structured_data():
    same = [u for u in (CONTACT.get("instagram"), CONTACT.get("youtube"), CONTACT.get("tiktok"), CONTACT.get("linkedin"),
                        CONTACT.get("github"), CONTACT.get("tba_url")) if u]
    return {
        "@context": "https://schema.org", "@type": "SportsTeam",
        "name": "Magnetar #10205", "alternateName": "FRC Team 10205 MAGNETAR", "sport": "Robotics",
        "url": SITE_URL, "logo": SITE_URL + "/assets/img/icon-512.png",
        "description": TEAM["description"]["en"], "foundingDate": "2024", "sameAs": same,
        "memberOf": {"@type": "SportsOrganization", "name": "FIRST Robotics Competition", "url": "https://www.firstinspires.org/robotics/frc"},
        "parentOrganization": {"@type": "School", "name": "İzmir Özel Türk Koleji", "url": CONTACT["school_url"]},
        "location": {"@type": "Place", "name": plain(CONTACT["campus"]), "address": plain(CONTACT["address"]),
                     "geo": {"@type": "GeoCoordinates", "latitude": CONTACT["lat"], "longitude": CONTACT["lon"]}},
    }


def _script_json(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def build_page(static=False):
    """Return the complete HTML document."""
    desc = TEAM["description"]
    # fonts are fetched early when the page comes from a server (browsers refuse this for files opened from disk)
    preload = "" if static else "".join(
        '<link rel="preload" href="%s/fonts/%s" as="font" type="font/woff2" crossorigin>' % (ASSETS, f)
        for f in ("michroma-latin.woff2", "plex-sans-latin.woff2"))
    og_image = SITE_URL + "/assets/img/og.jpg"
    body = "".join([
        '<a class="skip" href="#main">%s</a>' % t(UI["skip"]),
        '<canvas id="sky" aria-hidden="true"></canvas><div class="sky-fallback" aria-hidden="true"></div>',
        render_boot(), render_nav(),
        '<noscript><p class="noscript">%s</p></noscript>' % t(UI["noscript"]),
        '<main id="main">', render_hero(), render_stats(), render_about(), render_structure(),
        render_seasons(), render_impact(), render_sponsors(), render_gallery(), render_news(), render_closing(),
        render_contact(), "</main>", render_footer(), render_dialogs(), SPRITE,
    ])
    return f"""<!doctype html>
<html lang="en" data-lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(PAGE_TITLE["en"])}</title>
<meta name="description" content="{esc(desc["en"])}">
<meta name="theme-color" content="#02030a">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="{esc(SITE_URL)}/">
<link rel="icon" type="image/svg+xml" href="{FAVICON}">
<link rel="apple-touch-icon" href="{ASSETS}/img/icon-180.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Magnetar #10205">
<meta property="og:title" content="{esc(PAGE_TITLE["en"])}">
<meta property="og:description" content="{esc(desc["en"])}">
<meta property="og:url" content="{esc(SITE_URL)}/">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:locale" content="en_US">
<meta property="og:locale:alternate" content="tr_TR">
<meta name="twitter:card" content="summary_large_image">
{preload}
<script>{HEAD_JS}</script>
<style>{CSS}</style>
<script type="application/ld+json">{_script_json(structured_data())}</script>
</head>
<body>
{body}
<script type="application/json" id="cfg">{_script_json(page_config(static))}</script>
<script>{JS}</script>
</body>
</html>
"""


# ══════════════════════════════════════════════════════════════════════════════
#  4. STYLES
#     Plain CSS, inserted into the page as it is.
# ══════════════════════════════════════════════════════════════════════════════

CSS = r"""
/* ==========================================================================
   MAGNETAR #10205 — stylesheet
   Palette sampled from the team logo: deep navy, electric cyan, ice, violet.
   ========================================================================== */

@font-face { font-family: 'Michroma'; font-style: normal; font-weight: 400; font-display: swap;
  src: url('assets/fonts/michroma-latin.woff2') format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: 'Michroma'; font-style: normal; font-weight: 400; font-display: swap;
  src: url('assets/fonts/michroma-latin-ext.woff2') format('woff2');
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
@font-face { font-family: 'IBM Plex Sans'; font-style: normal; font-weight: 100 700; font-display: swap;
  src: url('assets/fonts/plex-sans-latin.woff2') format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: 'IBM Plex Sans'; font-style: normal; font-weight: 100 700; font-display: swap;
  src: url('assets/fonts/plex-sans-latin-ext.woff2') format('woff2');
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
@font-face { font-family: 'IBM Plex Mono'; font-style: normal; font-weight: 400; font-display: swap;
  src: url('assets/fonts/plex-mono-400-latin.woff2') format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: 'IBM Plex Mono'; font-style: normal; font-weight: 400; font-display: swap;
  src: url('assets/fonts/plex-mono-400-latin-ext.woff2') format('woff2');
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
@font-face { font-family: 'IBM Plex Mono'; font-style: normal; font-weight: 500; font-display: swap;
  src: url('assets/fonts/plex-mono-500-latin.woff2') format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: 'IBM Plex Mono'; font-style: normal; font-weight: 500; font-display: swap;
  src: url('assets/fonts/plex-mono-500-latin-ext.woff2') format('woff2');
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }

:root {
  --void: #02030a;
  --abyss: #050817;
  --deep: #0a1030;
  --navy: #091e73;
  --blue: #2f6bff;
  --cyan: #22d3ff;
  --ice: #c9f4ff;
  --white: #f3fbff;
  --violet: #8f6bff;
  --plum: #6441a0;
  --text: #cfdcf7;
  --muted: #8c9cc4;
  --line: rgba(130, 190, 255, .16);
  --line-strong: rgba(130, 200, 255, .38);
  --panel: rgba(6, 11, 34, .62);
  --grad: linear-gradient(92deg, #ffffff 0%, #c9f4ff 30%, #22d3ff 62%, #8f6bff 100%);
  --font-display: 'Michroma', 'Eurostile', 'Bank Gothic', 'Segoe UI', system-ui, sans-serif;
  --font-body: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'IBM Plex Mono', ui-monospace, 'Cascadia Mono', 'SF Mono', Consolas, 'Liberation Mono', monospace;
  --gutter: clamp(20px, 5vw, 76px);
  --max: 1240px;
  --nav-h: 68px;
  --ease: cubic-bezier(.2, .7, .1, 1);
  --pulse: 0;
  color-scheme: dark;
}

*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; scroll-behavior: smooth; scroll-padding-top: calc(var(--nav-h) + 12px); background: var(--void); }
body { margin: 0; min-height: 100vh; background: var(--void); color: var(--text); font: 400 1.0625rem/1.66 var(--font-body);
  -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; text-rendering: optimizeLegibility; overflow-x: hidden; }
img, svg, canvas { display: block; max-width: 100%; }
img { height: auto; }
h1, h2, h3, h4, p, figure, dl, dd, ul, ol { margin: 0; }
ul, ol { padding: 0; list-style: none; }
a { color: inherit; text-decoration: none; }
button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
input, textarea { font: inherit; color: inherit; }
sup { font-size: .62em; line-height: 0; vertical-align: super; }
strong { font-weight: 600; color: var(--white); }
::selection { background: var(--cyan); color: #021030; }
:focus { outline: none; }
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 3px; border-radius: 2px; }
html { scrollbar-color: #1c2f7a var(--void); scrollbar-width: thin; }
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: var(--void); }
::-webkit-scrollbar-thumb { background: #16276a; border: 2px solid var(--void); border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: #2443b4; }

/* --- two languages live in the page; the inactive one is hidden --- */
html[data-lang="en"] .i18n[lang="tr"], html[data-lang="tr"] .i18n[lang="en"] { display: none !important; }

.vh { position: absolute !important; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap; border: 0; }
.skip { position: fixed; left: 12px; top: -80px; z-index: 200; padding: .7rem 1rem; background: var(--cyan); color: #021030; font: 500 .8rem var(--font-mono); letter-spacing: .08em; text-transform: uppercase; transition: top .2s; }
.skip:focus { top: 12px; }
.sprite { position: absolute; width: 0; height: 0; overflow: hidden; }
.ico { width: 1em; height: 1em; flex: none; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.ico--fill { fill: currentColor; stroke: none; }

/* --- the sky --- */
#sky { position: fixed; inset: 0; width: 100%; height: 100%; z-index: 0; pointer-events: none; }
.sky-fallback { position: fixed; inset: 0; z-index: 0; pointer-events: none; display: none;
  background:
    radial-gradient(60vmax 60vmax at 72% 38%, rgba(47, 107, 255, .30), transparent 60%),
    radial-gradient(40vmax 40vmax at 78% 42%, rgba(143, 107, 255, .26), transparent 62%),
    radial-gradient(1.2px 1.2px at 12% 22%, #fff, transparent 60%), radial-gradient(1px 1px at 28% 71%, #cfe6ff, transparent 60%),
    radial-gradient(1.4px 1.4px at 44% 14%, #fff, transparent 60%), radial-gradient(1px 1px at 58% 83%, #cfe6ff, transparent 60%),
    radial-gradient(1.2px 1.2px at 67% 9%, #fff, transparent 60%), radial-gradient(1px 1px at 83% 64%, #fff, transparent 60%),
    radial-gradient(1px 1px at 91% 28%, #cfe6ff, transparent 60%), radial-gradient(1.3px 1.3px at 6% 88%, #fff, transparent 60%),
    radial-gradient(1px 1px at 36% 44%, #fff, transparent 60%), radial-gradient(1px 1px at 76% 91%, #cfe6ff, transparent 60%),
    linear-gradient(180deg, #03051a, #02030a 70%); }
.sky-fallback::after { content: ''; position: absolute; left: 72%; top: 38%; width: 22vmin; height: 22vmin; margin: -11vmin 0 0 -11vmin; border-radius: 50%;
  background: radial-gradient(circle at 42% 40%, #f3fbff 0%, #8fe6ff 22%, #2f6bff 52%, #0b1a66 78%, #060b2c 100%);
  box-shadow: 0 0 4vmin 1vmin rgba(120, 220, 255, .55), 0 0 18vmin 6vmin rgba(47, 107, 255, .35), 0 0 40vmin 14vmin rgba(143, 107, 255, .18); }
html.no-webgl .sky-fallback { display: block; }
html.no-webgl #sky { display: none; }

main, .footer { position: relative; z-index: 1; }

/* --- shared type --- */
.display { font-family: var(--font-display); font-weight: 400; letter-spacing: .01em; line-height: 1.16; color: var(--white); text-wrap: balance; }
.grad { background: var(--grad); -webkit-background-clip: text; background-clip: text; color: transparent; }
.mono { font-family: var(--font-mono); }
.kicker { display: flex; align-items: center; gap: .9rem; font: 500 .72rem/1 var(--font-mono); letter-spacing: .24em; text-transform: uppercase; color: var(--cyan); }
.kicker__no { color: var(--muted); letter-spacing: .1em; }
.kicker::after { content: ''; flex: 0 1 72px; height: 1px; background: linear-gradient(90deg, var(--cyan), transparent); }
.lead { font-size: clamp(1.06rem, .5vw + 1rem, 1.28rem); line-height: 1.6; color: #dfe9ff; }
.prose p + p { margin-top: 1.05em; }
.link { display: inline-flex; align-items: center; gap: .55em; font: 500 .74rem/1.2 var(--font-mono); letter-spacing: .14em; text-transform: uppercase; color: var(--cyan);
  padding-bottom: .35em; background: linear-gradient(currentColor, currentColor) 0 100% / 100% 1px no-repeat; transition: color .25s, background-size .35s var(--ease); }
.link:hover { color: var(--white); background-size: 0 1px; background-position: 100% 100%; }
.link .ico { width: 1.05em; height: 1.05em; transition: transform .3s var(--ease); }
.link:hover .ico { transform: translate(2px, -2px); }
.prose a { color: var(--cyan); text-decoration: underline; text-decoration-color: rgba(34, 211, 255, .45); text-underline-offset: .22em; }
.prose a:hover { color: var(--white); text-decoration-color: currentColor; }

/* --- buttons --- */
.btn { --cut: 11px; position: relative; display: inline-flex; align-items: center; justify-content: center; gap: .7em; min-height: 50px; padding: .95rem 1.6rem;
  font: 500 .76rem/1 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; white-space: nowrap; cursor: pointer;
  clip-path: polygon(var(--cut) 0, 100% 0, 100% calc(100% - var(--cut)), calc(100% - var(--cut)) 100%, 0 100%, 0 var(--cut));
  transition: transform .35s var(--ease), filter .3s, background-color .3s, color .3s; will-change: transform; }
.btn .ico { width: 1.15em; height: 1.15em; }
.btn--primary { color: #021236; background: linear-gradient(92deg, #c9f4ff, #22d3ff 45%, #7f8dff); }
.btn--primary:hover { filter: brightness(1.12) drop-shadow(0 0 14px rgba(34, 211, 255, .55)); }
.btn--ghost { color: var(--ice); background: rgba(34, 211, 255, .09); }
.btn--ghost::before { content: ''; position: absolute; inset: 0; padding: 1px; background: linear-gradient(120deg, rgba(34, 211, 255, .9), rgba(143, 107, 255, .7));
  clip-path: polygon(var(--cut) 0, 100% 0, 100% calc(100% - var(--cut)), calc(100% - var(--cut)) 100%, 0 100%, 0 var(--cut), var(--cut) 0,
    calc(var(--cut) + .5px) 1px, 1px calc(var(--cut) + .5px), 1px calc(100% - 1px), calc(100% - var(--cut) - .5px) calc(100% - 1px), calc(100% - 1px) calc(100% - var(--cut) - .5px), calc(100% - 1px) 1px, calc(var(--cut) + .5px) 1px);
  pointer-events: none; }
.btn--ghost:hover { background: rgba(34, 211, 255, .2); color: var(--white); }
.btn:active { transform: scale(.98); }
.btn[disabled] { opacity: .55; cursor: progress; }

/* --- a framed image, like a plate from an observing log --- */
.frame { position: relative; margin: 0; }
.frame__img { position: relative; overflow: hidden; background: linear-gradient(135deg, #0a1340, #050817); border: 1px solid var(--line); }
.frame__img img { width: 100%; height: 100%; object-fit: cover; transition: transform 1.2s var(--ease), filter .6s; filter: saturate(.94) contrast(1.03); }
.frame:hover .frame__img img { transform: scale(1.025); filter: none; }
.frame::before, .frame::after { content: ''; position: absolute; z-index: 2; width: 22px; height: 22px; pointer-events: none; border: 1px solid var(--cyan); opacity: .9; }
.frame::before { left: -7px; top: -7px; border-right: 0; border-bottom: 0; }
.frame::after { right: -7px; bottom: 1.9rem; border-left: 0; border-top: 0; }
.frame figcaption { display: flex; align-items: center; gap: .7rem; height: 1.9rem; padding-top: .55rem; font: 400 .7rem/1.3 var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.frame figcaption::before { content: ''; width: 6px; height: 6px; background: var(--cyan); border-radius: 50%; box-shadow: 0 0 8px var(--cyan); flex: none; }
.img-missing .frame__img img, .img-missing > img { visibility: hidden; }
.img-missing .frame__img::after { content: attr(data-missing); position: absolute; inset: 0; display: grid; place-items: center; font: 400 .7rem var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--muted); }

/* --- reveal on scroll (only when JavaScript is running) --- */
.js [data-reveal] { opacity: 0; transform: translate3d(0, 26px, 0); transition: opacity .9s var(--ease), transform 1s var(--ease); transition-delay: calc(var(--d, 0) * 85ms); }
.js [data-reveal="fade"] { transform: none; }
.js [data-reveal="scale"] { transform: scale(.94); }
.js [data-reveal].in { opacity: 1; transform: none; }
/* "wipe": the picture is unveiled from left to right. The clip sits on the inner box, because an
   element that clips itself away entirely is never reported as visible by the browser. */
.js [data-reveal="wipe"] { transform: none; }
.js [data-reveal="wipe"] .frame__img { clip-path: inset(0 100% 0 0); transition: clip-path 1.25s var(--ease) .1s; }
.js [data-reveal="wipe"].in .frame__img { clip-path: inset(0 0 0 0); }
[data-d="1"] { --d: 1; } [data-d="2"] { --d: 2; } [data-d="3"] { --d: 3; } [data-d="4"] { --d: 4; } [data-d="5"] { --d: 5; }
[data-d="6"] { --d: 6; } [data-d="7"] { --d: 7; } [data-d="8"] { --d: 8; }

/* --- section scaffolding --- */
.sec { position: relative; padding: clamp(84px, 13vh, 168px) var(--gutter); }
.sec::before { content: ''; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: linear-gradient(180deg, rgba(2, 3, 10, 0) 0, rgba(2, 3, 10, .60) 150px, rgba(2, 3, 10, .60) calc(100% - 150px), rgba(2, 3, 10, 0) 100%); }
.wrap { width: 100%; max-width: var(--max); margin: 0 auto; }
.sec__head { max-width: 760px; margin-bottom: clamp(36px, 6vh, 72px); }
.sec__title { margin-top: 1.25rem; font-size: clamp(1.45rem, 2.5vw + .55rem, 2.9rem); }
.sec__intro { margin-top: 1.4rem; max-width: 62ch; color: #c2d0ee; }

/* ------------------------------ boot screen ------------------------------ */
.boot { position: fixed; inset: 0; z-index: 120; display: none; place-items: center; background: #010208; transition: opacity .7s ease, visibility .7s; }
.js .boot { display: grid; }
.boot.is-done { opacity: 0; visibility: hidden; pointer-events: none; }
/* fail-safe: should the script be blocked or crash, these lift the curtain after 15 s without it */
.js .boot { animation: failsafeHide .01s linear 15s forwards; }
html.intro-on .nav { animation: failsafeShow .01s linear 15s forwards; }
html.intro-on .hero__inner, html.intro-on .hud { animation: failsafeUnmask .01s linear 15s forwards; }
@keyframes failsafeHide { to { opacity: 0; visibility: hidden; pointer-events: none; } }
@keyframes failsafeShow { to { opacity: 1; transform: none; pointer-events: auto; } }
@keyframes failsafeUnmask { to { -webkit-mask-image: none; mask-image: none; } }
.boot__core { display: grid; justify-items: center; gap: 26px; }
.boot__rings { position: relative; width: 74px; height: 74px; }
.boot__rings i { position: absolute; inset: 0; border: 1px solid rgba(34, 211, 255, .75); border-radius: 50%; animation: bootRing 2.1s cubic-bezier(.2, .6, .2, 1) infinite; }
.boot__rings i:nth-child(2) { animation-delay: .7s; }
.boot__rings i:nth-child(3) { animation-delay: 1.4s; }
.boot__rings::after { content: ''; position: absolute; left: 50%; top: 50%; width: 8px; height: 8px; margin: -4px; border-radius: 50%; background: var(--white); box-shadow: 0 0 14px 4px rgba(34, 211, 255, .9); }
@keyframes bootRing { from { transform: scale(.12); opacity: 1; } to { transform: scale(1.5); opacity: 0; } }
.boot__txt { font: 500 .68rem/1 var(--font-mono); letter-spacing: .34em; text-transform: uppercase; color: var(--muted); }
.boot__txt::after { content: ''; display: inline-block; width: 1.2em; text-align: left; animation: bootDots 1.4s steps(4, end) infinite; }
@keyframes bootDots { 0% { content: ''; } 25% { content: '.'; } 50% { content: '..'; } 75%, 100% { content: '...'; } }

/* --------------------------- intro read-outs ----------------------------- */
.intro-hud { position: fixed; inset: 0; z-index: 60; pointer-events: none; opacity: 0; transition: opacity .6s; }
html.intro-on .intro-hud { opacity: 1; }
html.intro-late .intro-hud { opacity: 0; pointer-events: none; }
html.intro-late .intro-hud__skip { pointer-events: none; }
.intro-hud__read { position: absolute; left: var(--gutter); bottom: clamp(24px, 6vh, 56px); display: grid; gap: .5rem; font: 500 .72rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: #021236; mix-blend-mode: difference; color: #fff; }
.intro-hud__read b { display: inline-block; min-width: 9.5em; font-weight: 500; opacity: .7; }
.intro-hud__skip { position: absolute; right: var(--gutter); bottom: clamp(24px, 6vh, 56px); pointer-events: auto; padding: .8rem 1.1rem; font: 500 .68rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: #fff;
  background: rgba(2, 4, 16, .45); border: 1px solid rgba(255, 255, 255, .35); backdrop-filter: blur(6px); transition: background .25s, border-color .25s; }
.intro-hud__skip:hover { background: rgba(2, 4, 16, .75); border-color: #fff; }
html:not(.intro-on) .intro-hud__skip { pointer-events: none; }

/* -------------------------------- nav ------------------------------------ */
.nav { position: fixed; left: 0; right: 0; top: 0; z-index: 80; height: var(--nav-h); display: flex; align-items: center; gap: 1.5rem; padding: 0 var(--gutter);
  transition: background-color .4s, border-color .4s, transform .5s var(--ease), opacity .6s; border-bottom: 1px solid transparent; }
.nav.is-solid { background: rgba(3, 5, 18, .74); border-bottom-color: var(--line); -webkit-backdrop-filter: blur(14px) saturate(150%); backdrop-filter: blur(14px) saturate(150%); }
html.intro-on .nav { opacity: 0; transform: translateY(-14px); pointer-events: none; }
.nav__brand { display: flex; align-items: center; gap: .7rem; flex: none; margin-right: auto; }
.nav__brand img { width: 62px; height: auto; filter: drop-shadow(0 0 10px rgba(34, 211, 255, calc(.25 + var(--pulse) * .5))); }
.nav__brand span { font: 400 .72rem/1 var(--font-display); letter-spacing: .14em; color: var(--white); }
.nav__brand em { font-style: normal; color: var(--cyan); }
.nav__links { display: flex; align-items: center; gap: clamp(.9rem, 1.5vw, 1.7rem); }
.nav__links a { position: relative; padding: .6rem 0; font: 500 .68rem/1 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--muted); transition: color .25s; }
.nav__links a::after { content: ''; position: absolute; left: 0; right: 0; bottom: .1rem; height: 1px; background: var(--cyan); transform: scaleX(0); transform-origin: left; transition: transform .35s var(--ease); }
.nav__links a:hover, .nav__links a.is-active { color: var(--white); }
.nav__links a:hover::after, .nav__links a.is-active::after { transform: scaleX(1); }
.nav__tools { display: flex; align-items: center; gap: .5rem; flex: none; }
.tool { display: inline-grid; place-items: center; min-width: 40px; height: 40px; padding: 0 .7rem; font: 500 .68rem/1 var(--font-mono); letter-spacing: .14em; text-transform: uppercase; color: var(--ice);
  border: 1px solid var(--line); background: rgba(8, 14, 44, .35); transition: border-color .25s, background-color .25s, color .25s; }
.tool:hover { border-color: var(--line-strong); background: rgba(34, 211, 255, .12); color: var(--white); }
.tool .ico { width: 18px; height: 18px; }
.tool[aria-pressed="true"] { border-color: var(--cyan); color: var(--cyan); }
.tool--sound .on { display: none; }
.tool--sound[aria-pressed="true"] .on { display: block; }
.tool--sound[aria-pressed="true"] .off { display: none; }
.tool--menu { display: none; }

/* full-screen menu for small screens */
.menu { position: fixed; inset: 0; z-index: 75; display: grid; align-content: center; padding: calc(var(--nav-h) + 16px) var(--gutter) 40px; background: rgba(2, 3, 12, .93);
  -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px); opacity: 0; visibility: hidden; transition: opacity .35s, visibility .35s; }
.menu.is-open { opacity: 1; visibility: visible; }
.menu a { display: flex; align-items: baseline; gap: 1rem; padding: .62rem 0; font: 400 clamp(1.15rem, 5.4vw, 1.7rem)/1.2 var(--font-display); color: var(--white); border-bottom: 1px solid var(--line);
  opacity: 0; transform: translateX(-18px); transition: opacity .5s var(--ease), transform .5s var(--ease), color .2s; transition-delay: calc(var(--i) * 40ms); }
.menu a small { font: 500 .66rem var(--font-mono); letter-spacing: .14em; color: var(--cyan); }
.menu.is-open a { opacity: 1; transform: none; }
.menu a:hover { color: var(--cyan); }

/* ------------------------------ the gauge -------------------------------- */
/* section dots on the right edge */
.gauge { position: fixed; right: 6px; top: 50%; z-index: 40; transform: translateY(-50%); display: none; transition: opacity .6s; }
html.intro-on .gauge, html.intro-on .odo { opacity: 0; pointer-events: none; }
.gauge__track { position: relative; display: flex; flex-direction: column; justify-content: space-between; height: min(44vh, 360px); padding: 2px 0; }
/* the odometer: how far the visitor has receded from the star */
.odo { position: fixed; right: 34px; bottom: 18px; z-index: 39; display: none; flex-direction: column; align-items: flex-end; gap: 8px; pointer-events: none; opacity: 0; transform: translateY(8px); transition: opacity .5s, transform .5s var(--ease); }
.odo.is-on { opacity: 1; transform: none; }
.odo__box { display: grid; grid-template-columns: auto auto; gap: .28rem .9rem; align-items: baseline; padding: .6rem .8rem; background: rgba(3, 6, 22, .8); border: 1px solid var(--line); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
.odo__box span { font: 500 .56rem/1.2 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--muted); }
.odo__box b { font: 500 .74rem/1.2 var(--font-mono); letter-spacing: .03em; color: var(--white); text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.odo__note { max-width: 300px; padding: .6rem .8rem; font: 400 .74rem/1.5 var(--font-body); color: var(--ice); text-align: right; background: rgba(3, 6, 22, .8); border: 1px solid var(--line); border-right: 2px solid var(--cyan);
  opacity: 0; transform: translateX(10px); transition: opacity .5s, transform .5s var(--ease); }
.odo__note.is-on { opacity: 1; transform: none; }
.odo__note:empty { display: none; }
.gauge__track::before { content: ''; position: absolute; left: 50%; top: 0; bottom: 0; width: 1px; background: var(--line-strong); opacity: .6; }
.gauge__dot { position: relative; display: block; width: 18px; height: 18px; }
.gauge__dot::before { content: ''; position: absolute; left: 50%; top: 50%; width: 5px; height: 5px; margin: -2.5px; border-radius: 50%; background: #5b6da3; transition: transform .3s var(--ease), background-color .3s, box-shadow .3s; }
.gauge__dot.is-active::before { background: var(--cyan); transform: scale(1.9); box-shadow: 0 0 10px 2px rgba(34, 211, 255, .7); }
.gauge__dot span { position: absolute; right: 24px; top: 50%; transform: translate(6px, -50%); white-space: nowrap; font: 500 .62rem/1 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--white);
  padding: .4rem .55rem; background: rgba(3, 6, 22, .85); border: 1px solid var(--line); opacity: 0; pointer-events: none; transition: opacity .25s, transform .25s var(--ease); }
.gauge__dot:hover span, .gauge__dot:focus-visible span { opacity: 1; transform: translate(0, -50%); }
.gauge__dot:hover::before { background: var(--white); }
@media (min-width: 1180px) and (min-height: 600px) { .gauge { display: block; } .odo { display: flex; } }

/* ------------------------------- toast ----------------------------------- */
.toast { position: fixed; left: var(--gutter); bottom: 22px; z-index: 70; display: flex; align-items: center; gap: .7rem; padding: .7rem .95rem; font: 500 .66rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--white);
  background: rgba(3, 6, 22, .82); border: 1px solid var(--line-strong); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); opacity: 0; transform: translateY(12px); pointer-events: none; transition: opacity .35s, transform .35s var(--ease); }
.toast::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 10px 2px var(--cyan); }
.toast.is-on { opacity: 1; transform: none; }

/* -------------------------------- hero ----------------------------------- */
.hero { position: relative; min-height: 100vh; min-height: 100svh; display: grid; align-items: center; padding: calc(var(--nav-h) + 16px) var(--gutter) clamp(104px, 16vh, 160px); }
.hero::before { content: ''; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: linear-gradient(90deg, rgba(2, 3, 10, .72) 0, rgba(2, 3, 10, .38) 34%, rgba(2, 3, 10, 0) 58%), linear-gradient(0deg, rgba(2, 3, 10, .7) 0, rgba(2, 3, 10, 0) 26%); }
.hero__inner { width: 100%; max-width: var(--max); margin: 0 auto; }
.hero__col { max-width: min(720px, 100%); }
.eyebrow { display: inline-flex; align-items: center; gap: .8rem; font: 500 .7rem/1.4 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--ice); }
.beat { position: relative; width: 8px; height: 8px; flex: none; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 calc(6px + var(--pulse) * 16px) calc(1px + var(--pulse) * 4px) rgba(34, 211, 255, .85); }
.hero__brand { margin: clamp(8px, 1.6vh, 20px) 0 clamp(6px, 1.4vh, 16px) -2.4%; line-height: 0; }
.hero__logo { width: clamp(200px, min(25vw, 38vh), 400px); height: auto; filter: drop-shadow(0 12px 40px rgba(20, 60, 200, .55)) drop-shadow(0 0 calc(var(--pulse) * 26px) rgba(34, 211, 255, .55)); }
.hero__slogan { font: 400 clamp(1.1rem, 1.9vw + .34rem, 2.2rem)/1.22 var(--font-display); letter-spacing: .03em; color: var(--white); text-shadow: 0 0 30px rgba(34, 130, 255, .45); }
.hero__slogan span { display: block; }
.hero__gloss { margin-top: .7rem; font: 500 .74rem/1.4 var(--font-mono); letter-spacing: .24em; text-transform: uppercase; color: var(--cyan); }
.hero__lead { margin-top: clamp(12px, 2vh, 24px); max-width: 52ch; }
.hero__cta { display: flex; flex-wrap: wrap; gap: 14px; margin-top: clamp(16px, 3vh, 34px); }

.hud { position: absolute; left: var(--gutter); right: var(--gutter); bottom: clamp(22px, 4.4vh, 44px); display: grid; grid-template-columns: repeat(4, auto) 1fr; align-items: end; gap: clamp(18px, 3vw, 52px); max-width: var(--max); margin: 0 auto; }
.hud__item { padding-left: 14px; border-left: 1px solid var(--line-strong); }
.hud dt { font: 500 .6rem/1 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--muted); }
.hud dd { margin-top: .55rem; display: flex; align-items: center; gap: .6rem; font: 500 .86rem/1.2 var(--font-mono); letter-spacing: .04em; color: var(--white); white-space: nowrap; }
.scrollcue { justify-self: end; display: inline-flex; align-items: center; gap: .9rem; font: 500 .64rem/1 var(--font-mono); letter-spacing: .24em; text-transform: uppercase; color: var(--ice); }
.scrollcue i { position: relative; width: 1px; height: 46px; background: var(--line-strong); overflow: hidden; }
.scrollcue i::after { content: ''; position: absolute; left: 0; top: -50%; width: 1px; height: 50%; background: var(--cyan); animation: cue 2.2s cubic-bezier(.6, 0, .3, 1) infinite; }
@keyframes cue { to { top: 110%; } }

/* The opening shock wave wipes the hero text into view (radius set from JavaScript). */
html.intro-on .hero__inner, html.intro-on .hud {
  -webkit-mask-image: radial-gradient(circle at var(--wx, 70%) var(--wy, 45%), #000 calc(var(--wr, 0px) - 110px), rgba(0, 0, 0, 0) var(--wr, 0px));
  mask-image: radial-gradient(circle at var(--wx, 70%) var(--wy, 45%), #000 calc(var(--wr, 0px) - 110px), rgba(0, 0, 0, 0) var(--wr, 0px)); }

/* -------------------------------- stats ---------------------------------- */
.stats { position: relative; padding: clamp(30px, 6vh, 64px) var(--gutter); }
.stats::before { content: ''; position: absolute; inset: 0; z-index: -1; background: linear-gradient(180deg, rgba(2, 3, 10, .7), rgba(2, 3, 10, .35)); border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.stats ul { display: grid; grid-template-columns: repeat(5, 1fr); max-width: var(--max); margin: 0 auto; }
.stats li { padding: 6px clamp(12px, 2vw, 30px); border-left: 1px solid var(--line); }
.stats li:first-child { border-left: 0; padding-left: 0; }
.stat__v { display: block; font: 400 clamp(1.7rem, 3.4vw, 3.2rem)/1.1 var(--font-display); color: var(--white); font-variant-numeric: tabular-nums; }
.stat__v small { font-size: .55em; color: var(--cyan); margin-left: .08em; }
.stat__l { display: block; margin-top: .7rem; font: 500 .64rem/1.5 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--muted); }

/* -------------------------------- about ---------------------------------- */
.about__grid { display: grid; grid-template-columns: minmax(0, 1.02fr) minmax(0, .98fr); gap: clamp(30px, 6vw, 92px); align-items: center; }
.about__text .prose { margin-top: 1.5rem; color: #c8d5f1; }
.about__photo .frame__img { aspect-ratio: 16 / 10; }
.vm { display: grid; grid-template-columns: 1fr 1fr; gap: clamp(16px, 2.4vw, 30px); margin-top: clamp(48px, 9vh, 104px); }
.vm__card { position: relative; padding: clamp(24px, 3.2vw, 44px); background: var(--panel); border: 1px solid var(--line); overflow: hidden; }
.vm__card::before { content: ''; position: absolute; right: -90px; top: -90px; width: 260px; height: 260px; border-radius: 50%; border: 1px solid rgba(34, 211, 255, .22);
  box-shadow: 0 0 0 34px rgba(34, 211, 255, .035), 0 0 0 78px rgba(143, 107, 255, .03), 0 0 0 130px rgba(34, 211, 255, .018); pointer-events: none; }
.vm__card:nth-child(2)::before { right: auto; left: -90px; top: auto; bottom: -90px; border-color: rgba(143, 107, 255, .3); }
.vm__no { font: 500 .66rem/1 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--cyan); }
.vm__card h3 { margin-top: .9rem; font-size: clamp(1.1rem, 1.6vw, 1.5rem); }
.vm__card .prose { position: relative; margin-top: 1.1rem; font-size: .98rem; color: #c2d0ee; }
.vm__card .prose p:first-child { font-size: 1.08rem; color: #e4edff; }

/* ------------------------------ structure -------------------------------- */
.dipole { display: grid; grid-template-columns: minmax(0, 1fr) clamp(150px, 17vw, 230px) minmax(0, 1fr); gap: clamp(16px, 2.4vw, 34px); align-items: stretch; }
.pole { display: flex; flex-direction: column; }
.pole__head { padding-bottom: 1.1rem; margin-bottom: 1.1rem; border-bottom: 1px solid var(--line-strong); }
.pole--s .pole__head { text-align: right; }
.pole__tag { font: 500 .62rem/1 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--cyan); }
.pole--s .pole__tag { color: var(--violet); }
.pole h3 { margin-top: .7rem; font-size: clamp(1.15rem, 1.9vw, 1.7rem); }
.pole__teams { display: grid; gap: 12px; flex: 1; }
.subteam { position: relative; padding: clamp(16px, 1.8vw, 24px); background: var(--panel); border: 1px solid var(--line); transition: border-color .35s, background-color .35s, transform .5s var(--ease); }
.subteam::before { content: ''; position: absolute; left: -1px; top: 18px; bottom: 18px; width: 2px; background: var(--cyan); transform: scaleY(.25); transform-origin: top; transition: transform .45s var(--ease); }
.pole--s .subteam::before { left: auto; right: -1px; background: var(--violet); }
.subteam:hover { border-color: var(--line-strong); background: rgba(10, 20, 62, .7); }
.subteam:hover::before { transform: scaleY(1); }
.subteam h4 { font: 400 .92rem/1.3 var(--font-display); color: var(--white); }
.subteam p { margin-top: .6rem; font-size: .93rem; line-height: 1.6; color: #b9c8e8; }
.dipole__core { position: relative; display: grid; place-items: center; }
.dipole__core svg { width: 100%; height: auto; overflow: visible; }
.dipole__core .fl { fill: none; stroke: url(#flg); stroke-width: 1.2; stroke-dasharray: 5 9; animation: flow 5s linear infinite; }
.dipole__core .fl--b { animation-duration: 7.5s; opacity: .7; }
@keyframes flow { to { stroke-dashoffset: -140; } }

/* -------------------------------- seasons -------------------------------- */
.season { position: relative; display: grid; grid-template-columns: clamp(92px, 12vw, 180px) minmax(0, 1fr); gap: clamp(18px, 3vw, 48px); padding: clamp(30px, 5vh, 56px) 0; border-top: 1px solid var(--line); }
.season__year { position: sticky; top: calc(var(--nav-h) + 26px); align-self: start; }
.season__year b { display: block; font: 400 clamp(1.5rem, 3vw, 2.9rem)/1 var(--font-display); color: transparent; -webkit-text-stroke: 1px rgba(201, 244, 255, .75); }
.season.is-upcoming .season__year b { -webkit-text-stroke: 0; background: var(--grad); -webkit-background-clip: text; background-clip: text; }
.season__year span { display: block; margin-top: .8rem; font: 500 .64rem/1.3 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--cyan); }
.season__body { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, .75fr); gap: clamp(20px, 3.4vw, 54px); align-items: start; }
.season__headline { font-size: clamp(1.1rem, 1.8vw, 1.65rem); }
.season__summary { margin-top: 1rem; color: #c5d3f0; }
.season__facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1px; margin-top: 1.5rem; background: var(--line); border: 1px solid var(--line); }
.season__facts div { padding: .85rem 1rem; background: rgba(4, 8, 28, .8); }
.season__facts dt { font: 500 .58rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.season__facts dd { margin-top: .5rem; font: 500 .9rem/1.35 var(--font-mono); color: var(--white); }
.season__facts dd.is-award { color: var(--cyan); }
.season__links { margin-top: 1.3rem; }
.season__photo .frame__img { aspect-ratio: 4 / 3; }
.season.is-upcoming .season__photo .frame__img { aspect-ratio: 2 / 3; max-height: 520px; }

.curve { grid-column: 1 / -1; margin-top: .4rem; padding: clamp(16px, 2.2vw, 26px); background: rgba(4, 8, 28, .72); border: 1px solid var(--line); }
.curve__head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .6rem 1.4rem; }
.curve__title { font: 500 .62rem/1.4 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.curve__legend { display: flex; gap: 1.1rem; font: 500 .62rem/1 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--muted); }
.curve__legend i { display: inline-block; width: 9px; height: 9px; margin-right: .45rem; vertical-align: -1px; background: var(--cyan); box-shadow: 0 0 8px var(--cyan); }
.curve__legend .l i { background: transparent; box-shadow: none; border: 1px solid #7d8fc4; }
.curve svg { width: 100%; height: auto; margin-top: .9rem; overflow: visible; }
.curve .axis { stroke: var(--line-strong); stroke-width: 1; }
.curve .grid { stroke: var(--line); stroke-width: 1; stroke-dasharray: 2 6; }
.curve .trace { fill: none; stroke: rgba(201, 244, 255, .55); stroke-width: 1.2; stroke-linejoin: round; }
.js .curve .trace { stroke-dasharray: var(--len, 2400); stroke-dashoffset: var(--len, 2400); transition: stroke-dashoffset 2.2s var(--ease) .2s; }
.js .curve.in .trace { stroke-dashoffset: 0; }
.curve .bar { cursor: pointer; outline: none; }
.curve .bar rect.hit { fill: transparent; }
.curve .bar .col { fill: rgba(125, 143, 196, .16); stroke: #7d8fc4; stroke-width: 1; transition: fill .25s, stroke .25s; transform-box: fill-box; transform-origin: 50% 100%; }
.curve .bar.w .col { fill: rgba(34, 211, 255, .78); stroke: #c9f4ff; filter: drop-shadow(0 0 7px rgba(34, 211, 255, .65)); }
.js .curve .bar .col { transform: scaleY(0); transition: transform 1s var(--ease), fill .25s, stroke .25s; transition-delay: calc(var(--d, 0) * 70ms + 250ms); }
.js .curve.in .bar .col { transform: none; }
.curve .bar:hover .col, .curve .bar:focus-visible .col, .curve .bar.is-sel .col { fill: rgba(143, 107, 255, .55); stroke: #fff; }
.curve .bar.w:hover .col, .curve .bar.w:focus-visible .col, .curve .bar.w.is-sel .col { fill: #c9f4ff; }
.curve .bar text { font: 500 10px var(--font-mono); fill: var(--muted); text-anchor: middle; letter-spacing: .06em; }
.curve .bar .val { fill: var(--white); font-size: 11px; }
.curve__read { min-height: 1.5em; margin-top: .7rem; font: 500 .74rem/1.5 var(--font-mono); letter-spacing: .05em; color: var(--ice); }
.curve__read b { color: var(--cyan); font-weight: 500; }
.curve details { margin-top: .5rem; font-size: .84rem; color: var(--muted); }
.curve summary { cursor: pointer; font: 500 .62rem/1.6 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; }
.curve table { width: 100%; margin-top: .7rem; border-collapse: collapse; font: 400 .76rem/1.5 var(--font-mono); }
.curve th, .curve td { padding: .35rem .6rem; text-align: left; border-bottom: 1px solid var(--line); }
.curve th { color: var(--muted); font-weight: 500; }

.count { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
.count__item { padding: clamp(16px, 2vw, 24px); background: rgba(4, 8, 28, .74); border: 1px solid var(--line); }
.count__label { font: 500 .62rem/1.5 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--cyan); }
.count__clock { display: flex; gap: clamp(12px, 2vw, 26px); margin-top: .9rem; }
.count__clock div { min-width: 3.2ch; }
.count__clock b { display: block; font: 400 clamp(1.4rem, 2.6vw, 2.3rem)/1 var(--font-display); color: var(--white); font-variant-numeric: tabular-nums; }
.count__clock span { display: block; margin-top: .5rem; font: 500 .58rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.count__done { margin-top: .8rem; color: #c5d3f0; }

.award { position: relative; display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr); gap: clamp(24px, 5vw, 76px); align-items: center; margin-top: clamp(40px, 7vh, 84px); padding: clamp(24px, 4vw, 60px);
  background: radial-gradient(120% 140% at 0% 0%, rgba(34, 211, 255, .14), rgba(4, 8, 28, .82) 55%); border: 1px solid var(--line-strong); overflow: hidden; }
.award__rays { position: absolute; left: -120px; top: -120px; width: 420px; height: 420px; pointer-events: none; opacity: .5; background: repeating-conic-gradient(from 0deg, rgba(201, 244, 255, .16) 0 2deg, transparent 2deg 12deg);
  -webkit-mask-image: radial-gradient(circle, #000 0, transparent 68%); mask-image: radial-gradient(circle, #000 0, transparent 68%); animation: spin 90s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.award__title { margin-top: 1.1rem; font-size: clamp(1.7rem, 4vw, 3.5rem); line-height: 1.05; }
.award__body { margin-top: 1.2rem; color: #c8d5f1; max-width: 54ch; }
.award .link { margin-top: 1.4rem; }
.award__photo .frame__img { aspect-ratio: 4 / 3; }

/* ------------------------- season extras, award quote -------------------- */
.season .count { margin-top: 1.5rem; grid-template-columns: 1fr; }
.season .count__clock { gap: clamp(18px, 2.6vw, 40px); }
.season .count__clock div { min-width: 2.7em; }
.season .count__clock b { font-size: clamp(1.25rem, 2vw, 1.9rem); }
.season__note { margin-top: 1.5rem; padding: 1rem 1.2rem; border-left: 2px solid var(--violet); background: rgba(143, 107, 255, .08); font-size: .93rem; color: #c5d3f0; }
.season__prog { margin-top: 1.5rem; }
.programme { margin-top: .8rem; border-top: 1px solid var(--line); }
.programme li { display: grid; grid-template-columns: 4.4rem 1fr; gap: 1rem; padding: .55rem 0; border-bottom: 1px solid var(--line); font-size: .92rem; line-height: 1.5; color: #cdd9f3; }
.programme b { font: 500 .8rem/1.75 var(--font-mono); color: var(--cyan); }
.season__prognote { margin-top: .7rem; font-size: .78rem; color: var(--muted); }
.citation { margin: 1.5rem 0 0; padding: 1.1rem 1.3rem; border-left: 2px solid var(--cyan); background: rgba(34, 211, 255, .06); }
.citation blockquote { margin: 0; font-size: .98rem; line-height: 1.65; color: #e1ebff; }
.citation blockquote::before { content: '\201C'; }
.citation blockquote::after { content: '\201D'; }
.citation figcaption { margin-top: .8rem; font: 500 .62rem/1.5 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--cyan); }
.award__links { display: flex; flex-wrap: wrap; gap: .9rem 1.8rem; margin-top: 1.4rem; }
.award .award__links .link { margin-top: 0; }

/* ------------------------------ star extras ------------------------------ */
html.on-star, html.on-star body, html.on-star main, html.on-star section, html.on-star p, html.on-star h2, html.on-star div { cursor: pointer; }
html.no-webgl .odo { display: none; }

/* -------------------------------- impact --------------------------------- */
.figures { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1px; background: var(--line); border: 1px solid var(--line); margin-bottom: clamp(26px, 4vh, 44px); }
.figures li { padding: clamp(16px, 2.4vw, 30px); background: rgba(4, 8, 28, .78); }
.figures b { display: block; font: 400 clamp(1.7rem, 3.6vw, 3.3rem)/1 var(--font-display); color: var(--white); font-variant-numeric: tabular-nums; }
.figures span { display: block; margin-top: .8rem; font: 500 .64rem/1.5 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--muted); }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: clamp(20px, 3vh, 32px); }
.chip { padding: .62rem .95rem; font: 500 .66rem/1 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--muted); border: 1px solid var(--line); background: rgba(6, 11, 34, .5); transition: color .25s, border-color .25s, background-color .25s; }
.chip:hover { color: var(--white); border-color: var(--line-strong); }
.chip[aria-pressed="true"] { color: #021236; background: var(--cyan); border-color: var(--cyan); }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: clamp(12px, 1.6vw, 22px); }
.card { position: relative; display: flex; flex-direction: column; background: var(--panel); border: 1px solid var(--line); overflow: hidden; transition: border-color .4s, transform .6s var(--ease), background-color .4s; }
.card[hidden] { display: none; }
.card::after { content: ''; position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity .4s;
  background: radial-gradient(340px circle at var(--mx, 50%) var(--my, 0%), rgba(34, 211, 255, .16), transparent 62%); }
.card:hover { border-color: var(--line-strong); transform: translateY(-4px); }
.card:hover::after { opacity: 1; }
.card__open { display: flex; flex-direction: column; flex: 1; width: 100%; text-align: left; cursor: pointer; }
.card__media { position: relative; aspect-ratio: 16 / 10; overflow: hidden; background: linear-gradient(135deg, #0c1750, #050817); }
.card__media img { width: 100%; height: 100%; object-fit: cover; filter: saturate(.9); transition: transform 1.1s var(--ease), filter .5s; }
.card:hover .card__media img { transform: scale(1.05); filter: none; }
.card__media::after { content: ''; position: absolute; inset: 0; background: linear-gradient(0deg, rgba(4, 8, 28, .85) 0, rgba(4, 8, 28, 0) 55%); }
.card__media--none { display: grid; place-items: center; }
.card__media--none svg { width: 46%; height: auto; opacity: .85; }
.card__body { display: flex; flex-direction: column; flex: 1; padding: clamp(16px, 1.8vw, 22px); }
.tag { font: 500 .6rem/1.4 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--cyan); }
.tag b { font-weight: 500; color: var(--muted); }
.card h3 { margin-top: .7rem; font: 400 .98rem/1.35 var(--font-display); color: var(--white); }
.card__sum { margin-top: .7rem; font-size: .92rem; line-height: 1.55; color: #b9c8e8; }
.card__more { margin-top: auto; padding-top: 1.1rem; display: inline-flex; align-items: center; gap: .5rem; font: 500 .64rem/1 var(--font-mono); letter-spacing: .18em; text-transform: uppercase; color: var(--ice); }
.card__more .ico { transition: transform .35s var(--ease); }
.card:hover .card__more .ico { transform: translateX(4px); }
.js .card__full, .js .tx__full { display: none; }
.card__full, .tx__full { padding: 0 clamp(16px, 1.8vw, 22px) clamp(16px, 1.8vw, 22px); }

/* ------------------------------- sponsors -------------------------------- */
.wall { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(46%, 190px), 1fr)); gap: clamp(10px, 1.4vw, 18px); }
.sp { position: relative; aspect-ratio: 16 / 10; background: var(--bg, #fff); border: 1px solid rgba(255, 255, 255, .12); overflow: hidden;
  filter: saturate(.95) brightness(.93); transition: filter .35s, transform .55s var(--ease), box-shadow .45s; }
.sp:hover { filter: none; transform: translateY(-4px); box-shadow: 0 16px 44px -14px rgba(34, 211, 255, .6), 0 0 0 1px rgba(34, 211, 255, .65); }
.sp img { position: absolute; left: 9%; top: 11%; width: 82%; height: 78%; object-fit: contain; }
/* FIRST asks that its logo is never altered or animated: this tile stays exactly as it is */
.sp--plain, .sp--plain:hover { filter: none; transform: none; box-shadow: none; }
.sp__name { position: absolute; inset: 0; display: none; place-items: center; padding: 10px; text-align: center; font: 400 .8rem/1.3 var(--font-display); color: var(--white); background: linear-gradient(135deg, #0c1750, #050817); }
.sp.img-missing .sp__name { display: grid; }
.sp.img-missing img { display: none; }
.sp a { position: absolute; inset: 0; }
.support { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1.4rem 3rem; margin-top: clamp(28px, 5vh, 56px); padding: clamp(22px, 3vw, 40px); border: 1px solid var(--line-strong);
  background: linear-gradient(100deg, rgba(34, 211, 255, .12), rgba(143, 107, 255, .1) 60%, rgba(4, 8, 28, .6)); }
.support h3 { font-size: clamp(1.05rem, 1.7vw, 1.5rem); }
.support p { margin-top: .6rem; color: #c8d5f1; max-width: 56ch; }

/* -------------------------------- gallery -------------------------------- */
.gallery .sec__head { display: flex; align-items: flex-end; justify-content: space-between; gap: 1.5rem; max-width: none; }
.strip-nav { display: flex; gap: 8px; }
.strip { display: flex; gap: clamp(10px, 1.4vw, 18px); margin: 0 calc(var(--gutter) * -1); padding: 6px var(--gutter) 22px; overflow-x: auto; scroll-snap-type: x proximity; scrollbar-width: thin; -webkit-overflow-scrolling: touch; }
.shot { position: relative; flex: none; height: clamp(230px, 46vh, 430px); overflow: hidden; scroll-snap-align: center; border: 1px solid var(--line); background: linear-gradient(135deg, #0c1750, #050817); cursor: zoom-in; transition: border-color .35s; }
.shot img { height: 100%; width: auto; max-width: none; filter: saturate(.92); transition: transform 1.1s var(--ease), filter .5s; }
.shot:hover { border-color: var(--line-strong); }
.shot:hover img { transform: scale(1.04); filter: none; }
.shot__cap { position: absolute; left: 0; right: 0; bottom: 0; padding: 2.2rem .9rem .8rem; text-align: left; font: 400 .66rem/1.45 var(--font-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--white);
  background: linear-gradient(0deg, rgba(2, 4, 16, .9), rgba(2, 4, 16, 0)); opacity: 0; transform: translateY(8px); transition: opacity .35s, transform .35s var(--ease); }
.shot:hover .shot__cap, .shot:focus-visible .shot__cap { opacity: 1; transform: none; }
.shot.img-missing { display: none; }

/* ------------------------------ news + resources ------------------------- */
.tx-list { border-top: 1px solid var(--line); }
.tx { border-bottom: 1px solid var(--line); }
.tx__open { display: grid; grid-template-columns: 150px minmax(0, 1fr) 84px 28px; align-items: center; gap: clamp(14px, 2.4vw, 36px); width: 100%; padding: clamp(14px, 2vh, 22px) 0; text-align: left; cursor: pointer; transition: background-color .3s, padding .4s var(--ease); }
.tx__open:hover { background: rgba(34, 211, 255, .06); padding-left: 14px; padding-right: 14px; }
.tx__date { font: 500 .64rem/1.4 var(--font-mono); letter-spacing: .16em; text-transform: uppercase; color: var(--cyan); }
.tx__title { font: 400 clamp(.92rem, 1.25vw, 1.12rem)/1.35 var(--font-display); color: var(--white); }
.tx__sum { display: block; margin-top: .45rem; font: 400 .9rem/1.5 var(--font-body); color: var(--muted); display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
.tx__thumb { width: 84px; height: 56px; overflow: hidden; border: 1px solid var(--line); background: #0a1340; }
.tx__thumb img { width: 100%; height: 100%; object-fit: cover; }
.tx__open > .ico { width: 20px; height: 20px; color: var(--muted); transition: transform .35s var(--ease), color .25s; }
.tx__open:hover > .ico { transform: translateX(4px); color: var(--cyan); }
.res { margin-top: clamp(56px, 10vh, 120px); }
.res__grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: clamp(12px, 1.6vw, 20px); margin-top: clamp(22px, 4vh, 40px); }
.res__item { position: relative; display: flex; flex-direction: column; padding: clamp(18px, 2vw, 26px); background: var(--panel); border: 1px solid var(--line); transition: border-color .35s, transform .55s var(--ease), background-color .35s; }
.res__item:hover { border-color: var(--line-strong); transform: translateY(-4px); background: rgba(10, 20, 62, .7); }
.res__tag { font: 500 .6rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--cyan); }
.res__item h4 { margin-top: .9rem; font: 400 .95rem/1.35 var(--font-display); color: var(--white); }
.res__item p { margin: .7rem 0 1.2rem; font-size: .92rem; line-height: 1.55; color: #b9c8e8; }
.res__item .ico { margin-top: auto; width: 20px; height: 20px; color: var(--ice); transition: transform .35s var(--ease); }
.res__item:hover .ico { transform: translate(3px, -3px); color: var(--cyan); }

/* -------------------------------- closing -------------------------------- */
.closing { position: relative; min-height: 86vh; display: grid; place-items: center; padding: clamp(110px, 20vh, 220px) var(--gutter); text-align: center; }
.closing blockquote { margin: 0; max-width: 900px; }
.closing__q { font-size: clamp(1.25rem, 3vw, 2.7rem); line-height: 1.3; text-shadow: 0 0 40px rgba(34, 130, 255, .5); }
.closing__by { margin-top: 1.5rem; font: 500 .7rem/1 var(--font-mono); letter-spacing: .26em; text-transform: uppercase; color: var(--cyan); }
.closing__line { margin-top: clamp(30px, 6vh, 64px); color: var(--muted); max-width: 46ch; margin-left: auto; margin-right: auto; }

/* -------------------------------- contact -------------------------------- */
.contact__grid { display: grid; grid-template-columns: minmax(0, .85fr) minmax(0, 1.15fr); gap: clamp(28px, 6vw, 96px); align-items: start; }
.info { display: grid; gap: 1.6rem; }
.info__k { font: 500 .6rem/1 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--muted); }
.info__v { margin-top: .6rem; color: #dde8ff; }
.info__v.mono { font: 500 .88rem/1.5 var(--font-mono); }
.socials { display: flex; flex-wrap: wrap; gap: 8px; margin-top: .7rem; }
.socials a { display: inline-flex; align-items: center; gap: .6rem; height: 42px; padding: 0 .9rem; font: 500 .66rem/1 var(--font-mono); letter-spacing: .14em; text-transform: uppercase; color: var(--ice); border: 1px solid var(--line); background: rgba(8, 14, 44, .4); transition: border-color .25s, background-color .25s, color .25s; }
.socials a:hover { border-color: var(--cyan); background: rgba(34, 211, 255, .14); color: var(--white); }
.socials .ico { width: 17px; height: 17px; }
.form { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; padding: clamp(20px, 3vw, 40px); background: var(--panel); border: 1px solid var(--line); }
.field { display: grid; gap: .5rem; }
.field--full { grid-column: 1 / -1; }
.field label { font: 500 .6rem/1 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.field input, .field textarea { width: 100%; padding: .85rem .95rem; background: rgba(2, 4, 16, .6); border: 1px solid var(--line); color: var(--white); border-radius: 0; transition: border-color .25s, box-shadow .25s, background-color .25s; }
.field textarea { min-height: 150px; resize: vertical; }
.field input:hover, .field textarea:hover { border-color: var(--line-strong); }
.field input:focus, .field textarea:focus { outline: none; border-color: var(--cyan); box-shadow: 0 0 0 3px rgba(34, 211, 255, .16); background: rgba(4, 10, 36, .8); }
.field input:user-invalid, .field textarea:user-invalid { border-color: #ff7ab0; }
.hp { position: absolute !important; left: -9999px; width: 1px; height: 1px; overflow: hidden; }
.form__foot { grid-column: 1 / -1; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem 1.6rem; margin-top: .4rem; }
.form__privacy { flex: 1 1 240px; font-size: .78rem; line-height: 1.5; color: var(--muted); }
.form__status { grid-column: 1 / -1; min-height: 1.4em; font: 500 .76rem/1.5 var(--font-mono); letter-spacing: .03em; color: var(--cyan); }
.form__status.is-err { color: #ff9bc2; }

/* -------------------------------- footer --------------------------------- */
.footer { padding: clamp(50px, 9vh, 110px) var(--gutter) 34px; background: linear-gradient(180deg, rgba(2, 3, 10, 0), rgba(2, 3, 10, .86) 28%); }
.footer .footer__mark { font: 400 clamp(2rem, 11.2vw, 10.4rem)/.95 var(--font-display); letter-spacing: .01em; text-align: center; white-space: nowrap; color: transparent; -webkit-text-stroke: 1px rgba(143, 190, 255, .34); user-select: none; overflow: hidden; }
.footer__grid { display: grid; grid-template-columns: minmax(0, 1.5fr) repeat(2, minmax(0, .8fr)) minmax(0, 1.2fr); gap: clamp(24px, 4vw, 56px); margin-top: clamp(30px, 6vh, 70px); padding-top: clamp(26px, 4vh, 44px); border-top: 1px solid var(--line); }
.footer__logo { width: 150px; }
.footer p { font-size: .86rem; line-height: 1.6; color: var(--muted); }
.footer__about p { margin-top: 1rem; max-width: 40ch; }
.footer h4 { font: 500 .6rem/1 var(--font-mono); letter-spacing: .22em; text-transform: uppercase; color: var(--cyan); margin-bottom: 1rem; }
.footer li + li { margin-top: .55rem; }
.footer li a { font-size: .9rem; color: #c8d5f1; transition: color .2s; }
.footer li a:hover { color: var(--cyan); }
.footer__base { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem 2rem; margin-top: clamp(30px, 5vh, 56px); padding-top: 22px; border-top: 1px solid var(--line); font: 400 .68rem/1.6 var(--font-mono); letter-spacing: .06em; color: var(--muted); }
.footer__legal { max-width: 78ch; font-size: .72rem !important; }

/* --------------------------- modal + lightbox ---------------------------- */
dialog { color: var(--text); }
dialog::backdrop { background: rgba(1, 2, 10, .82); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); }
.modal { width: min(880px, calc(100vw - 28px)); max-height: min(88vh, 900px); padding: 0; background: #050a22; border: 1px solid var(--line-strong); box-shadow: 0 30px 120px rgba(0, 0, 0, .7), 0 0 80px rgba(34, 130, 255, .22); overflow: hidden; }
.modal[open] { display: flex; flex-direction: column; animation: modalIn .45s var(--ease); }
@keyframes modalIn { from { opacity: 0; transform: translateY(18px) scale(.985); } }
.modal__bar { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .8rem .8rem .8rem clamp(16px, 2.4vw, 30px); border-bottom: 1px solid var(--line); background: rgba(8, 16, 52, .6); }
.modal__bar .tag { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.modal__body { overflow-y: auto; padding: clamp(18px, 3vw, 38px); overscroll-behavior: contain; }
.modal__body h3 { font-size: clamp(1.15rem, 2.2vw, 1.8rem); }
.modal__body .part { margin-top: clamp(20px, 3vh, 34px); }
.modal__body .part h4 { font: 500 .66rem/1.4 var(--font-mono); letter-spacing: .2em; text-transform: uppercase; color: var(--cyan); margin-bottom: .8rem; }
.modal__body .part img { width: 100%; max-height: 62vh; object-fit: contain; background: #030614; border: 1px solid var(--line); margin-bottom: 1rem; }
.modal__body .prose { color: #cdd9f3; }
.modal__body .link { margin-top: 1rem; }
.lightbox { width: 100vw; max-width: 100vw; height: 100vh; max-height: 100vh; margin: 0; padding: 0; background: transparent; border: 0; }
.lightbox[open] { display: grid; grid-template-rows: 1fr auto; animation: modalIn .35s var(--ease); }
.lightbox__stage { position: relative; display: grid; place-items: center; min-height: 0; padding: 56px clamp(14px, 6vw, 90px) 8px; }
.lightbox__stage img { max-width: 100%; max-height: 100%; object-fit: contain; border: 1px solid var(--line-strong); box-shadow: 0 30px 120px rgba(0, 0, 0, .7); }
.lightbox__cap { padding: 12px var(--gutter) 22px; text-align: center; font: 400 .72rem/1.5 var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--ice); }
.lightbox .tool { position: absolute; background: rgba(3, 6, 22, .8); }
.lightbox__close { right: 16px; top: 12px; }
.lightbox__prev { left: 12px; top: 50%; transform: translateY(-50%); }
.lightbox__next { right: 12px; top: 50%; transform: translateY(-50%); }

.noscript { position: relative; z-index: 2; margin: calc(var(--nav-h) + 10px) var(--gutter) 0; padding: .8rem 1rem; font-size: .86rem; color: var(--ice); background: rgba(8, 16, 52, .8); border: 1px solid var(--line); }

/* ------------------------------ responsive ------------------------------- */
@media (max-width: 1120px) {
  .nav__links { display: none; }
  .tool--menu { display: inline-grid; }
  .footer__grid { grid-template-columns: 1fr 1fr; }
}

@media (max-width: 900px) {
  :root { --nav-h: 60px; }
  body { font-size: 1rem; }
  /* the star rides at the top of the screen on phones, text sits below it */
  .hero { align-items: end; padding-top: 41vh; padding-bottom: 132px; }
  .hero::before { background: linear-gradient(0deg, rgba(2, 3, 10, .88) 0, rgba(2, 3, 10, .62) 46%, rgba(2, 3, 10, 0) 68%); }
  .hero__col { max-width: 100%; }
  .hero__brand { margin-left: -2%; }
  .hero__logo { width: clamp(180px, 52vw, 300px); }
  .hud { grid-template-columns: 1fr 1fr; gap: 14px 18px; bottom: 22px; }
  .hud__item:nth-child(n+3) { display: none; }
  .scrollcue { display: none; }
  .stats ul { grid-template-columns: repeat(2, 1fr); gap: 22px 0; }
  .stats li:nth-child(odd) { border-left: 0; padding-left: 0; }
  .stats li:last-child { grid-column: 1 / -1; }
  .about__grid, .contact__grid, .award { grid-template-columns: 1fr; }
  .vm { grid-template-columns: 1fr; }
  .dipole { grid-template-columns: 1fr; }
  .dipole__core { display: none; }
  .pole--s .pole__head { text-align: left; }
  .pole--s .subteam::before { left: -1px; right: auto; }
  .pole + .pole, .dipole__core + .pole { margin-top: 26px; }
  .season { grid-template-columns: 1fr; gap: 14px; }
  .season__year { position: static; display: flex; align-items: baseline; gap: 1rem; }
  .season__year span { margin-top: 0; }
  .season__body { grid-template-columns: 1fr; }
  .season.is-upcoming .season__photo .frame__img { aspect-ratio: 4 / 5; max-height: none; }
  .figures { grid-template-columns: 1fr; }
  .tx__open { grid-template-columns: minmax(0, 1fr) 64px; gap: 6px 14px; }
  .tx__date { grid-column: 1 / -1; }
  .tx__thumb { width: 64px; height: 46px; }
  .tx__open > .ico { display: none; }
  .form { grid-template-columns: 1fr; }
  .gallery .sec__head { flex-direction: column; align-items: flex-start; }
  .footer__grid { grid-template-columns: 1fr 1fr; }
  .footer__about { grid-column: 1 / -1; }
  .toast { left: 14px; right: 14px; bottom: 14px; }
}

@media (max-width: 520px) {
  .btn { width: 100%; }
  .hero__cta { gap: 10px; }
  .curve .bar text { font-size: 13px; }
  .curve .bar .val { font-size: 14px; }
  .footer__grid { grid-template-columns: 1fr; }
  .intro-hud__read b { min-width: 7.5em; }
}

@media (max-height: 560px) and (min-width: 901px) {
  .hero { padding-bottom: 96px; }
  .hero__logo { width: clamp(200px, 26vw, 360px); }
  .hud { display: none; }
}

/* -------------------- visitors who prefer less motion -------------------- */
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation-duration: .001ms !important; animation-iteration-count: 1 !important; transition-duration: .001ms !important; transition-delay: 0ms !important; }
  .js [data-reveal] { opacity: 1; transform: none; clip-path: none; }
  .js .curve .bar .col { transform: none; }
  .js .curve .trace { stroke-dashoffset: 0; }
}

@media print {
  #sky, .sky-fallback, .nav, .gauge, .boot, .intro-hud, .toast, .menu, .scrollcue, .hud { display: none !important; }
  body { background: #fff; color: #000; }
  .sec::before, .hero::before { display: none; }
  .js [data-reveal] { opacity: 1 !important; transform: none !important; clip-path: none !important; }
  .js .card__full, .js .tx__full { display: block; }
}
"""


# ══════════════════════════════════════════════════════════════════════════════
#  5. SCRIPT
#     Plain JavaScript, no libraries. The star is drawn with WebGL by the "Engine" below;
#     the "Director" moves the camera; the rest is ordinary page behaviour.
# ══════════════════════════════════════════════════════════════════════════════

JS = r"""
(function () {
'use strict';

/* ==========================================================================
   MAGNETAR ENGINE — a small hand-written WebGL renderer (no libraries).

   One scene, drawn in four passes every frame:
     1. SCENE    full-screen ray pass: nebula (gravitationally lensed), the
                 neutron star surface, corona, lighthouse beams, shock rings
     2. STARS    point sprites at infinity, bent around the star by gravity
     3. LINES    dipole magnetic field lines as soft additive ribbons
     4. SPARKS   plasma trapped on the field lines, flare ejecta, drifting dust

   Units: the star has radius 1. It spins around +Y. The magnetic axis is
   tilted away from the spin axis, so the beams sweep like a lighthouse.
   ========================================================================== */

var Engine = (function () {
  var gl = null, canvas = null;
  var ok = false, lost = false;
  var W = 1, H = 1, cssW = 1, cssH = 1, pxScale = 1;
  var tier = 'high';
  var progScene, progStars, progLines, progSparks, progNebula;
  var quad, starsBuf, linesBuf, linesIdx, plasmaBuf, ejectaBuf, dustBuf;
  var nStars = 0, nLineIdx = 0, nPlasma = 0, nEjecta = 0, nDust = 0;
  var nebulaTex = null;
  var highp = true;

  // ---- live state (written by the camera rig / director, read by draw) ----
  var S = {
    time: 0,            // seconds, drives all animation
    spin: 0,            // star rotation angle (rad)
    tilt: 1.12,         // magnetic axis tilt from the spin axis (rad) ~64 deg
    cam: [0, 0, 6.6],   // camera position
    right: [1, 0, 0], up: [0, 1, 0], fwd: [0, 0, -1],
    tanHalf: Math.tan(20 * Math.PI / 180),
    shift: [0, 0],      // lens shift in NDC: moves the star on screen without rotating the view
    exposure: 1, nebGain: 1, lens: 0.55, dim: 1, flash: 0, pulse: 0, haze: 0,
    beam: 1, crack: 0, reveal: 1, twist: 0.55, shake: 0, lineGain: 1,
    starGain: 1, sparkGain: 1, burstAge: -1, dustGain: 0.6,
    rings: [[0, 0, 1], [0, 0, 1], [0, 0, 1], [0, 0, 1]]   // radius, amplitude, width
  };

  /* ------------------------------ GLSL --------------------------------- */

  var GLSL_NOISE = [
    'float hash13(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }',
    'float vnoise(vec3 x){',
    '  vec3 i = floor(x); vec3 f = fract(x); f = f*f*(3.0 - 2.0*f);',
    '  return mix(mix(mix(hash13(i),               hash13(i + vec3(1,0,0)), f.x),',
    '                 mix(hash13(i + vec3(0,1,0)), hash13(i + vec3(1,1,0)), f.x), f.y),',
    '             mix(mix(hash13(i + vec3(0,0,1)), hash13(i + vec3(1,0,1)), f.x),',
    '                 mix(hash13(i + vec3(0,1,1)), hash13(i + vec3(1,1,1)), f.x), f.y), f.z);',
    '}'
  ].join('\n');

  var VS_QUAD = [
    'attribute vec2 aPos; varying vec2 vNdc;',
    'void main(){ vNdc = aPos; gl_Position = vec4(aPos, 0.0, 1.0); }'
  ].join('\n');

  /* --- the nebula is painted once into an equirectangular texture --- */
  var FS_NEBULA = [
    'precision highp float; varying vec2 vNdc;',
    GLSL_NOISE,
    'float fbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 6; i++){ s += a * vnoise(p); p = p * 2.03 + 11.7; a *= 0.5; } return s; }',
    'float fbm3(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 3; i++){ s += a * vnoise(p); p = p * 2.03 + 11.7; a *= 0.5; } return s / 0.875; }',
    'void main(){',
    '  vec2 uv = vNdc * 0.5 + 0.5;',
    '  float ph = (uv.x - 0.5) * 6.28318530718, th = uv.y * 3.14159265359;',
    '  vec3 d = vec3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph));',
    '  vec3 axis = normalize(vec3(0.38, 0.80, -0.46));',                          // pole of the "galactic" band
    '  float lat = dot(d, axis);',
    '  float band = exp(-lat * lat / 0.11);',
    '  vec3 p = d * 1.9;',
    '  vec3 w = vec3(fbm(p + 1.7), fbm(p + 9.2), fbm(p - 4.1)) - 0.5;',
    '  // large, soft clouds of colour',
    '  float big = fbm3(p * 0.85 + 0.8 * w + 3.0);',
    '  float spot = pow(max(dot(d, normalize(vec3(-0.42, -0.25, -0.87))), 0.0), 3.0);',   // a rich region behind the star in the opening view
    '  float glow = pow(smoothstep(0.25, 0.83, big), 1.5) * (0.22 + 0.78 * band + 0.85 * spot);',
    '  // fine wisps: warped ridged turbulence',
    '  float n2 = fbm(p * 2.2 + 2.6 * w + 5.0);',
    '  float wisp = pow(1.0 - abs(2.0 * n2 - 1.0), 5.0);',
    '  float n3 = fbm(p * 4.5 - 3.0 * w + 17.0);',
    '  float wisp2 = pow(1.0 - abs(2.0 * n3 - 1.0), 7.0);',
    '  float hue = fbm3(p * 0.6 + 20.0 + 0.5 * w);',
    '  vec3 tint = mix(vec3(0.015, 0.085, 0.520), vec3(0.200, 0.050, 0.520), smoothstep(0.38, 0.62, hue));',  // royal blue <-> violet
    '  tint = mix(tint, vec3(0.460, 0.050, 0.360), smoothstep(0.62, 0.80, hue) * 0.6);',                     // towards magenta
    '  vec3 col = vec3(0.0035, 0.0050, 0.0170);',
    '  col += vec3(0.004, 0.012, 0.050) * band;',
    '  col += tint * glow * (0.42 + 0.75 * wisp);',
    '  col += mix(vec3(0.030, 0.330, 0.700), tint * 1.6, 0.35) * wisp2 * glow * 0.85;',                      // cyan threads
    '  col += vec3(0.60, 0.80, 1.00) * pow(glow, 5.0) * 0.20;',                                              // bright cores
    '  col *= 1.0 - 0.45 * smoothstep(0.56, 0.84, fbm(p * 2.6 + 40.0 + w)) * band;',                         // dust lanes
    '  // faint background stars baked into the texture (denser along the band)',
    '  vec3 g = d * 170.0; vec3 c = floor(g);',
    '  float h = hash13(c);',
    '  float thr = 0.975 - 0.030 * band;',
    '  if (h > thr) {',
    '    vec3 j = vec3(hash13(c + 3.1), hash13(c + 7.7), hash13(c + 5.3)) - 0.5;',
    '    float dd = length(g - (c + 0.5 + 0.55 * j));',
    '    float b = (h - thr) / (1.0 - thr);',
    '    vec3 st = mix(vec3(0.70, 0.86, 1.0), vec3(1.0, 0.90, 0.80), hash13(c + 1.3));',
    '    col += st * smoothstep(0.42, 0.0, dd) * (0.14 + 0.75 * b * b * b);',
    '  }',
    '  gl_FragColor = vec4(col, 1.0);',
    '}'
  ].join('\n');

  /* --- main scene pass --- */
  var FS_SCENE = [
    'precision highp float; varying vec2 vNdc;',
    'uniform vec2 uRes; uniform vec3 uCam, uRight, uUp, uFwd; uniform float uTanHalf, uAspect; uniform vec2 uShift;',
    'uniform float uTime, uSpin, uExposure, uNebGain, uLens, uDim, uFlash, uPulse, uBeam, uCrack, uPx, uHaze;',
    'uniform vec3 uMag; uniform sampler2D uNeb; uniform vec4 uRing[4];',
    GLSL_NOISE,
    '',
    'vec3 ramp(float h){',
    '  vec3 c = mix(vec3(0.012, 0.030, 0.260), vec3(0.045, 0.170, 0.960), smoothstep(0.00, 0.42, h));',  // navy -> royal
    '  c = mix(c, vec3(0.110, 0.600, 1.000), smoothstep(0.34, 0.78, h));',                              // -> azure
    '  c = mix(c, vec3(0.800, 0.960, 1.000), smoothstep(0.70, 1.25, h));',                              // -> white-hot
    '  return c * (0.50 + 1.90 * h);',
    '}',
    '',
    '// Neutron-star crust: scale-free turbulence, so it holds detail from 100 m up to the whole globe.',
    'vec3 surface(vec3 P, vec3 rd, float tHit){',
    '  float cs = cos(uSpin), sn = sin(uSpin);',
    '  vec3 Po = vec3(cs * P.x - sn * P.z, P.y, sn * P.x + cs * P.z);',
    '  float mu = max(dot(P, -rd), 0.0);',
    '  // size of the patch of ground this pixel sees: fine detail underfoot, coarser towards the horizon',
    '  float viewScale = clamp(tHit * uTanHalf * 2.0 / max(mu, 0.16), 0.0035, 1.6);',
    '  float L = log2(1.15 / viewScale), L0 = floor(L), fr = L - L0;',
    '  vec3 wq = Po * 2.6;',
    '  Po += 0.07 * (vec3(vnoise(wq + vec3(0.0, uTime * 0.05, 3.1)), vnoise(wq + vec3(5.2, 1.3, -uTime * 0.04)), vnoise(wq - vec3(2.7, uTime * 0.045, 8.8))) - 0.5);',
    '  float sum = 0.0, rid = 0.0, norm = 0.0, fine = 0.0, fnorm = 0.0;',
    '  for (int k = 0; k < 8; k++){',
    '    float fk = float(k);',
    '    float f = exp2(L0 + fk);',
    '    float w = exp2(-0.62 * (fk - fr));',
    '    if (k == 0) w *= 1.0 - fr;',
    '    if (k == 7) w *= fr;',
    '    vec3 drift = vec3(sin(f * 1.3), cos(f * 0.7), sin(f * 2.1 + 1.0)) * (uTime * 0.085 * sqrt(f));',
    '    float n = vnoise(Po * f + drift);',
    '    float r = 1.0 - abs(2.0 * n - 1.0);',
    '    sum += w * n; rid += w * r; norm += w;',                                                 // plain + ridged turbulence
    '    float wf = w * smoothstep(3.0, 5.0, fk - fr);',                                          // small-scale granulation (weights stay continuous as the level of detail slides)
    '    fine += wf * n; fnorm += wf;',
    '  }',
    '  sum /= norm; rid /= norm;',
    '  float ml = abs(dot(P, uMag));',
    '  float pole = pow(ml, 9.0);',
    '  float cells = smoothstep(0.30, 0.70, sum);',
    '  // level sets of the turbulence make fractal filaments: bright veins, dark fractures',
    '  float dv = abs(rid - 0.47);',
    '  float veins = exp(-dv * mix(40.0, 18.0, uCrack)) + 0.30 * exp(-dv * 9.0) + 0.7 * exp(-abs(rid - 0.565) * 60.0);',
    '  veins *= 0.22 + 0.78 * cells + uCrack;',                                        // only the hot cells crackle
    '  float lanes = 1.0 - smoothstep(0.0, 0.028, abs(sum - 0.47));',
    '  float gran = (fine / max(fnorm, 1e-4) - 0.5) * 0.62;',
    '  float heat = 0.29 + 0.33 * cells + gran + veins * (0.66 + 1.5 * uCrack) + 0.55 * pole + 0.10 * ml * ml',
    '             + 0.42 * smoothstep(0.60, 0.76, sum);',                                    // white-hot cores of the brightest cells
    '  heat *= 1.0 - 0.50 * lanes * (1.0 - min(veins, 1.0)) * (1.0 - 0.8 * uCrack);',
    '  heat = max(heat, 0.04);',
    '  vec3 col = ramp(heat);',
    '  float lum = dot(col, vec3(0.30, 0.50, 0.20));',
    '  col = mix(col, vec3(0.50, 0.25, 1.00) * lum * 1.9, 0.36 * smoothstep(0.40, 0.72, vnoise(Po * 1.7 + 30.0)) * (1.0 - cells) * (1.0 - min(veins, 1.0)));', // violet provinces (the bright veins stay white)
    '  col *= 0.40 + 0.60 * pow(mu, 0.5);',
    '  col += vec3(0.30, 0.72, 1.00) * pow(1.0 - mu, 2.8) * 1.25;',     // glowing atmosphere at the limb
    '  return col;',
    '}',
    '',
    'void main(){',
    '  vec2 q = vNdc - uShift;',
    '  vec3 ro = uCam;',
    '  vec3 rd = normalize(uFwd + q.x * uAspect * uTanHalf * uRight + q.y * uTanHalf * uUp);',
    '  float dist = length(ro);',
    '  vec3 toS = -ro / dist;',
    '  float b = dot(ro, rd);',
    '  float bI = sqrt(max(dist * dist - b * b, 0.0));',                 // impact parameter of this ray
    '  float bEff = b < 0.0 ? bI : dist;',
    '  float e = max(bEff - 1.0, 0.0);',
    '',
    '  // ---- gravitational lensing of the background (point-mass lens, Rs ~ 0.35 R) ----',
    '  float cth = clamp(dot(rd, toS), -1.0, 1.0);',
    '  float th = acos(cth);',
    '  float thE2 = uLens * 0.70 / dist;',
    '  float beta = th - thE2 / max(th, 1e-4);',
    '  // shock rings also refract the starlight a little as they pass',
    '  float ripple = 0.0; vec3 rings = vec3(0.0);',
    '  for (int i = 0; i < 4; i++){',
    '    float rho = uRing[i].x, amp = uRing[i].y, wid = uRing[i].z;',
    '    if (amp > 0.001){',
    '      float x = (bEff - rho) / wid;',
    '      float g = x > 0.0 ? exp(-x * x * 5.0) : 0.55 * exp(-x * x * 5.0) + 0.45 * exp(x * 0.55) * (0.5 + 0.5 * cos(x * 4.2));',   // sharp front, then a train of ripples
    '      float shell = g + 0.045 * rho / sqrt(max(rho * rho - bEff * bEff, wid * wid)) * step(bEff, rho);',
    '      rings += mix(vec3(0.35, 0.80, 1.0), vec3(0.62, 0.45, 1.0), clamp(rho * 0.05, 0.0, 1.0)) * shell * amp;',
    '      ripple += amp * x * g;',
    '    }',
    '  }',
    '  beta += ripple * 0.035 * step(b, 0.0);',
    '  vec3 perp = normalize(rd - toS * cth + vec3(1e-6));',
    '  vec3 dB = toS * cos(beta) + perp * sin(beta);',
    '  vec2 nuv = vec2(atan(dB.z, dB.x) * 0.15915494309 + 0.5, acos(clamp(dB.y, -1.0, 1.0)) * 0.31830988618);',
    '  vec3 col = texture2D(uNeb, nuv).rgb * uNebGain;',
    '',
    '  // ---- corona: hot atmosphere + magnetospheric glow ----',
    '  vec3 sdir = normalize(rd * b - ro + vec3(1e-6));',                  // from the ray's closest point towards the star
    '  float ang = atan(dot(sdir, uUp), dot(sdir, uRight));',
    '  float streak = 0.72 + 0.56 * vnoise(vec3(cos(ang) * 2.6, sin(ang) * 2.6, uTime * 0.11 + e * 0.45));',
    '  float wide = 0.04 + 0.96 * smoothstep(0.02, 1.3, dist - 1.0);',   // seen from just above the surface the sky stays dark
    '  float kThin = max(15.0, 3.6 / max(dist - 1.0, 1e-3));',           // ...and the glowing atmosphere hugs the horizon
    '  vec3 glow = vec3(0.62, 0.88, 1.00) * 1.10 * exp(-e * kThin)',
    '            + vec3(0.13, 0.42, 1.00) * 0.52 * exp(-e * 2.3) * streak * wide',
    '            + vec3(0.34, 0.22, 0.96) * 0.16 / (1.0 + e * e * 1.0) * streak * wide;',
    '  glow *= 1.0 + 0.50 * uPulse + 2.2 * uFlash;',
    '',
    '  // ---- far away the star becomes a point of light with compass spikes (the team emblem) ----',
    '  float z0 = max(dot(-ro, uFwd), 1e-3);',
    '  vec2 sN = vec2(dot(-ro, uRight) / (uAspect * uTanHalf * z0), dot(-ro, uUp) / (uTanHalf * z0)) + uShift;',
    '  vec2 dp = (vNdc - sN) * vec2(uAspect, 1.0) * 0.5 * uRes.y / uPx;',   // offset from the star centre in CSS px
    '  float far = smoothstep(14.0, 90.0, dist) * step(0.002, z0);',
    '  float r2 = dot(dp, dp);',
    '  float psf = 2.2 / pow(1.0 + r2 / 7.0, 1.2);',
    '  vec2 ad = abs(dp); vec2 dg = abs(vec2(dp.x + dp.y, dp.x - dp.y)) * 0.70710678;',
    '  float spikes = exp(-ad.y * 0.85) / (1.0 + ad.x * 0.035) + exp(-ad.x * 0.85) / (1.0 + ad.y * 0.035);',
    '  spikes += 0.35 * (exp(-dg.y * 1.1) / (1.0 + dg.x * 0.09) + exp(-dg.x * 1.1) / (1.0 + dg.y * 0.09));',
    '  spikes *= exp(-sqrt(r2) * 0.016);',
    '  vec3 point = (vec3(0.70, 0.90, 1.0) * psf + vec3(0.45, 0.70, 1.0) * spikes * 0.70) * far * (0.80 + 1.1 * uPulse + 2.0 * uFlash);',
    '',
    '  // ---- lighthouse beams along the magnetic axis (closest approach of ray and axis) ----',
    '  float a = dot(rd, uMag), em = dot(ro, uMag);',
    '  float den = max(1.0 - a * a, 2e-3);',
    '  float tb = (em * a - b) / den;',
    '  float sb = em + tb * a;',
    '  vec3 dv = ro + rd * tb - uMag * sb;',
    '  float d2 = dot(dv, dv);',
    '  float asb = abs(sb);',
    '  float bw = 0.085 + max(asb - 1.0, 0.0) * 0.105;',                  // soft envelope
    '  float bc = 0.022 + max(asb - 1.0, 0.0) * 0.026;',                  // bright core
    '  float beamI = (0.50 * exp(-d2 / (bw * bw)) * (0.085 / bw) + 0.95 * exp(-d2 / (bc * bc)) * (0.022 / bc)) * exp(-max(asb - 1.0, 0.0) * 0.095);',
    '  beamI *= smoothstep(0.88, 1.12, asb) * step(0.0, tb) * min(1.0 / sqrt(den), 5.0);',
    '  beamI *= 0.80 + 0.20 * sin(asb * 5.5 - uTime * 6.0);',             // waves travelling outward
    '  vec3 beam = mix(vec3(0.55, 0.85, 1.0), vec3(0.50, 0.40, 1.0), smoothstep(1.0, 9.0, asb)) * beamI * 1.25 * uBeam;',
    '',
    '  // ---- the star itself ----',
    '  float disc = b * b - (dist * dist - 1.0);',
    '  float tHit = -b - sqrt(max(disc, 0.0));',
    '  float px = dist * uTanHalf * 2.0 / uRes.y;',                       // world size of one pixel at the star
    '  float cover = (b < 0.0) ? smoothstep(-1.0, 1.0, (1.0 - bI) / max(px, 1e-5)) : 0.0;',
    '  float behind = step(tHit, tb) * step(0.0, disc) * step(b, 0.0);',  // beam point hidden by the star
    '  col += glow * uDim;',
    '  col += point * uDim;',
    '  col += beam * uDim * (1.0 - behind * cover);',
    '  if (cover > 0.0 && disc > -0.2){',
    '    vec3 P = normalize(ro + rd * tHit);',
    '    vec3 sc = surface(P, rd, max(tHit, 0.0)) * (1.0 + 0.16 * uPulse + 1.1 * uFlash);',
    '    vec3 front = beam * (1.0 - behind) * 0.8;',
    '    col = mix(col, sc * (0.35 + 0.65 * uDim) + front, cover);',
    '  }',
    '  col += rings * uDim;',
    '  col += vec3(0.55, 0.80, 1.0) * uFlash * 0.22;',

    '',
    '  // ---- film response, soft vignette, dither against banding ----',
    '  col = 1.0 - exp(-col * uExposure);',
    '  col = mix(col, vec3(0.80, 0.93, 1.00), uHaze);',                     // glare of the atmosphere seen from inside it
    '  vec2 vg = vNdc * vec2(0.82, 0.92);',
    '  col *= 1.0 - 0.34 * dot(vg, vg) * dot(vg, vg);',
    '  col += (hash13(vec3(gl_FragCoord.xy, fract(uTime) * 61.0)) - 0.5) / 160.0;',
    '  gl_FragColor = vec4(max(col, 0.0), 1.0);',
    '}'
  ].join('\n');

  /* shared projection (must match the ray set-up in FS_SCENE) */
  var GLSL_PROJ = [
    'uniform vec3 uCam, uRight, uUp, uFwd; uniform float uTanHalf, uAspect; uniform vec2 uShift;',
    'vec4 projDir(vec3 v){',
    '  float z = dot(v, uFwd);',
    '  return vec4(dot(v, uRight) / (uAspect * uTanHalf) + uShift.x * z, dot(v, uUp) / uTanHalf + uShift.y * z, z - 0.06, z);',
    '}',
    'vec4 proj(vec3 P){ return projDir(P - uCam); }'
  ].join('\n');

  var VS_STARS = [
    'attribute vec3 aDir; attribute vec3 aStar;',   // aStar: brightness, tint, phase
    GLSL_PROJ,
    'uniform float uLens, uTime, uGain, uPx;',
    'varying float vI; varying vec3 vCol;',
    'void main(){',
    '  float dist = length(uCam); vec3 toS = -uCam / dist;',
    '  float cth = clamp(dot(aDir, toS), -1.0, 1.0); float th = acos(cth);',
    '  float thE2 = uLens * 0.70 / dist;',
    '  float th2 = 0.5 * (th + sqrt(th * th + 4.0 * thE2));',              // primary lensed image
    '  vec3 perp = normalize(aDir - toS * cth + vec3(1e-6));',
    '  vec3 d = toS * cos(th2) + perp * sin(th2);',
    '  float u = thE2 / max(th2 * th2, 1e-6);',
    '  float magn = min(1.0 / max(1.0 - u * u, 0.28), 3.5);',              // lensing magnification
    '  float thS = asin(min(1.0 / dist, 1.0));',
    '  float hide = smoothstep(thS, thS * 1.12 + 0.003, th2);',
    '  float glare = 1.0 - exp(-max(th2 - thS, 0.0) * dist * 1.1);',
    '  float tw = 0.78 + 0.22 * sin(uTime * (0.7 + aStar.z * 2.3) + aStar.z * 40.0);',
    '  float br = aStar.x * tw * hide * glare * magn * uGain;',
    '  float size = (1.5 + 2.4 * aStar.x) * sqrt(magn) * uPx;',
    '  vI = br * min(size, 1.0 + size * 0.5);',
    '  vCol = mix(vec3(0.62, 0.82, 1.0), vec3(1.0, 0.93, 0.84), aStar.y);',
    '  gl_Position = projDir(d);',
    '  gl_PointSize = max(size, 1.5);',
    '}'
  ].join('\n');

  var FS_STARS = [
    'precision mediump float; varying float vI; varying vec3 vCol;',
    'void main(){ vec2 c = gl_PointCoord - 0.5; float a = exp(-dot(c, c) * 16.0); gl_FragColor = vec4(vCol * vI * a, 1.0); }'
  ].join('\n');

  /* a dipole field line r = L sin^2(theta), twisted like a magnetar's strained magnetosphere */
  var GLSL_FIELD = [
    'uniform mat3 uMagM; uniform float uTwist;',
    'vec3 fieldPos(float L, float phi, float s){',
    '  float th0 = asin(sqrt(1.0 / L));',
    '  float th = mix(th0, 3.14159265359 - th0, s);',
    '  float st = sin(th);',
    '  float r = L * st * st;',
    '  float ph = phi + uTwist * cos(th) * (0.35 + 0.65 * smoothstep(1.0, 4.0, L));',
    '  return uMagM * (r * vec3(st * cos(ph), cos(th), st * sin(ph)));',
    '}'
  ].join('\n');

  var VS_LINES = [
    'attribute vec4 aLine; attribute vec3 aMeta;',   // aLine: L, phi, s, side   aMeta: seed, kind, width
    GLSL_PROJ, GLSL_FIELD,
    'uniform vec2 uRes; uniform float uTime, uShake, uWidth, uPx;',
    'varying float vSide, vS, vL, vSeed, vKind; varying vec3 vW;',
    'void main(){',
    '  float L = aLine.x, s = aLine.z;',
    '  vec3 P = fieldPos(L, aLine.y, s);',
    '  vec3 Q = fieldPos(L, aLine.y, s + 0.003);',
    '  float k = uShake * sin(s * 40.0 + uTime * 31.0 + aMeta.x * 17.0) * 0.05 * min(L * 0.5, 2.0);',
    '  vec3 jit = normalize(vec3(sin(aMeta.x * 91.0), cos(aMeta.x * 37.0), sin(aMeta.x * 53.0))) * k;',
    '  P += jit; Q += jit;',
    '  vec4 a = proj(P), b = proj(Q);',
    '  vec2 sa = a.xy / max(a.w, 1e-3), sb = b.xy / max(b.w, 1e-3);',
    '  vec2 dir = (sb - sa) * vec2(uAspect, 1.0);',
    '  float len = length(dir); dir = len > 1e-7 ? dir / len : vec2(1.0, 0.0);',
    '  vec2 nrm = vec2(-dir.y, dir.x);',
    '  float wpx = uWidth * aMeta.z * uPx;',
    '  vec2 off = nrm * aLine.w * wpx * 2.0 / uRes.y; off.x /= uAspect;',
    '  gl_Position = vec4(a.xy + off * a.w, a.z, a.w);',
    '  vSide = aLine.w; vS = s; vL = L; vSeed = aMeta.x; vKind = aMeta.y; vW = P;',
    '}'
  ].join('\n');

  var FS_LINES = [
    'precision highp float;',
    'uniform vec3 uCam; uniform float uTime, uReveal, uGain, uPulse, uFlash;',
    'varying float vSide, vS, vL, vSeed, vKind; varying vec3 vW;',
    'void main(){',
    '  vec3 d = vW - uCam; float tP = length(d); d /= tP;',
    '  float b = dot(uCam, d); float bI = sqrt(max(dot(uCam, uCam) - b * b, 0.0));',
    '  float occ = (b < 0.0 && tP > -b) ? smoothstep(0.995, 1.03, bI) : 1.0;',   // hidden behind the star?
    '  float across = 0.80 * exp(-vSide * vSide * 22.0) + 0.20 * exp(-vSide * vSide * 2.6);',   // crisp core + soft halo
    '  float m = min(vS, 1.0 - vS);',                                            // 0 at the footpoints, .5 at the apex
    '  float grow = smoothstep(uReveal * 0.5 + 0.02, uReveal * 0.5 - 0.05, m) * step(0.001, uReveal);',
    '  float p = fract(vS * (1.0 + floor(vL * 0.6)) - uTime * (0.10 + 0.05 * vSeed) + vSeed * 7.0);',
    '  float pk = exp(-pow((p - 0.5) * 9.0, 2.0));',                            // energy packet running along the line
    '  float foot = exp(-m * 14.0);',
    '  float shell = 1.0 / (1.0 + 0.16 * vL * vL);',
    '  float open = vKind > 0.5 ? 0.5 * smoothstep(0.0, 0.25, 1.0 - 2.0 * abs(vS - 0.5)) : 1.0;',
    '  float near = smoothstep(0.35, 1.6, tP);',
    '  float I = (0.50 + 1.25 * pk + 1.2 * foot) * (0.30 + 0.70 * shell) * across * occ * grow * near * open;',
    '  I *= uGain * (1.0 + 0.35 * uPulse + 1.6 * uFlash);',
    '  vec3 c = mix(vec3(0.16, 0.72, 1.00), vec3(0.52, 0.36, 1.00), smoothstep(1.5, 6.0, vL));',
    '  c = mix(c, vec3(0.85, 0.97, 1.0), clamp(pk * 0.75 + foot * 0.6, 0.0, 1.0));',
    '  gl_FragColor = vec4(c * I, 1.0);',
    '}'
  ].join('\n');

  var VS_SPARKS = [
    'attribute vec4 aA; attribute vec4 aB;',
    GLSL_PROJ, GLSL_FIELD,
    'uniform float uTime, uMode, uBurstAge, uGain, uPx, uResY;',
    'varying float vI; varying vec3 vCol;',
    'void main(){',
    '  vec3 P; float I = 1.0; vec3 c = vec3(0.45, 0.82, 1.0);',
    '  if (uMode < 0.5){',                                    // plasma riding the field lines
    '    float s = fract(aA.z + uTime * aA.w);',
    '    s = aB.z > 0.5 ? 1.0 - s : s;',
    '    P = fieldPos(aA.x, aA.y, s);',
    '    float m = min(s, 1.0 - s);',
    '    I = smoothstep(0.0, 0.06, m) * (0.5 + 0.5 * sin(aB.y * 50.0 + uTime * 3.0));',
    '    c = mix(vec3(0.30, 0.85, 1.0), vec3(0.62, 0.48, 1.0), smoothstep(1.5, 5.0, aA.x));',
    '  } else if (uMode < 1.5){',                             // flare ejecta
    '    float age = uBurstAge - aB.z;',
    '    float t = max(age, 0.0);',
    '    P = aA.xyz * (1.02 + aA.w * (1.0 - exp(-t * 0.9)) * 9.0);',
    '    I = step(0.0, age) * exp(-t * 0.85) * 1.6;',
    '    c = mix(vec3(0.85, 0.96, 1.0), vec3(0.45, 0.60, 1.0), clamp(t * 0.5, 0.0, 1.0));',
    '  } else {',                                             // slow dust, gives parallax during the pull-back
    '    P = aA.xyz;',
    '    I = 0.45 + 0.35 * sin(aB.y * 30.0 + uTime * 0.6);',
    '    c = mix(vec3(0.40, 0.70, 1.0), vec3(0.66, 0.52, 1.0), aB.y);',
    '  }',
    '  vec3 v = P - uCam; float tP = length(v); vec3 d = v / tP;',
    '  float b = dot(uCam, d); float bI = sqrt(max(dot(uCam, uCam) - b * b, 0.0));',
    '  float occ = (b < 0.0 && tP > -b) ? smoothstep(0.995, 1.03, bI) : 1.0;',
    '  float size = aB.x * uResY * 0.0026 / max(tP, 0.25);',
    '  float sz = clamp(size, 1.0, 9.0 * uPx);',
    '  vI = I * occ * uGain * min(1.0, size) * smoothstep(0.2, 0.9, tP);',
    '  vCol = c;',
    '  gl_Position = proj(P);',
    '  gl_PointSize = sz + 1.0;',
    '}'
  ].join('\n');

  /* ------------------------------ helpers ------------------------------ */

  function rng(seed) {            // deterministic PRNG (mulberry32)
    var a = seed >>> 0;
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function compile(type, src) {
    var sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      var log = gl.getShaderInfoLog(sh);
      gl.deleteShader(sh);
      throw new Error('shader: ' + log);
    }
    return sh;
  }

  function program(vs, fs, attribs) {
    var p = gl.createProgram();
    gl.attachShader(p, compile(gl.VERTEX_SHADER, vs));
    gl.attachShader(p, compile(gl.FRAGMENT_SHADER, highp ? fs : fs.replace(/precision highp float;/g, 'precision mediump float;')));
    for (var i = 0; i < attribs.length; i++) gl.bindAttribLocation(p, i, attribs[i]);
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (var k = 0; k < n; k++) {
      var info = gl.getActiveUniform(p, k);
      var name = info.name.replace(/\[0\]$/, '');
      u[name] = gl.getUniformLocation(p, info.name);
    }
    return { p: p, u: u };
  }

  function buffer(data, target) {
    var b = gl.createBuffer();
    target = target || gl.ARRAY_BUFFER;
    gl.bindBuffer(target, b);
    gl.bufferData(target, data, gl.STATIC_DRAW);
    return b;
  }

  /* ---------------------------- geometry ------------------------------- */

  function buildStars(count) {
    var r = rng(10205), a = new Float32Array(count * 6);
    for (var i = 0; i < count; i++) {
      var z = r() * 2 - 1, ph = r() * 6.2831853, s = Math.sqrt(1 - z * z);
      a[i * 6] = s * Math.cos(ph); a[i * 6 + 1] = z; a[i * 6 + 2] = s * Math.sin(ph);
      a[i * 6 + 3] = 0.20 + Math.pow(r(), 5) * 0.80;      // most stars faint, a few bright
      a[i * 6 + 4] = Math.pow(r(), 2.5);                   // mostly blue-white, few warm
      a[i * 6 + 5] = r();
    }
    nStars = count; return buffer(a);
  }

  function buildLines(segs) {
    var r = rng(2025), verts = [], idx = [], base = 0;
    function addLine(L, phi, s0, s1, kind, width) {
      var seed = r();
      for (var i = 0; i <= segs; i++) {
        var s = s0 + (s1 - s0) * i / segs;
        verts.push(L, phi, s, -1, seed, kind, width, L, phi, s, 1, seed, kind, width);
        if (i < segs) { var o = base + i * 2; idx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); }
      }
      base += (segs + 1) * 2;
    }
    // closed loops: nested L-shells
    var shells = [[1.45, 7], [1.9, 8], [2.5, 10], [3.3, 12], [4.4, 10], [5.8, 8]];
    for (var a = 0; a < shells.length; a++) {
      var L = shells[a][0], n = shells[a][1], off = r() * 6.28;
      for (var j = 0; j < n; j++) addLine(L * (0.96 + 0.08 * r()), off + j * 6.2831853 / n, 0, 1, 0, 1.0 - a * 0.06);
    }
    // open polar streamers: very large L, only the part within r < ~13 of each pole
    for (var q = 0; q < 8; q++) {
      var Lo = 26 + r() * 60, ph = r() * 6.2831853;
      var th0 = Math.asin(Math.sqrt(1 / Lo)), thC = Math.asin(Math.sqrt(13 / Lo));
      var sc = (thC - th0) / (Math.PI - 2 * th0);
      addLine(Lo, ph, 0, sc, 1, 0.8);
      addLine(Lo, ph + 1.3, 1 - sc, 1, 1, 0.8);
    }
    nLineIdx = idx.length;
    linesIdx = buffer(new Uint16Array(idx), gl.ELEMENT_ARRAY_BUFFER);
    return buffer(new Float32Array(verts));
  }

  function buildPlasma(count) {
    var r = rng(7), a = new Float32Array(count * 8);
    for (var i = 0; i < count; i++) {
      a[i * 8] = 1.35 + Math.pow(r(), 1.7) * 4.6;         // L
      a[i * 8 + 1] = r() * 6.2831853;                      // phi
      a[i * 8 + 2] = r();                                  // phase
      a[i * 8 + 3] = 0.03 + r() * 0.09;                    // speed
      a[i * 8 + 4] = 0.7 + r() * 1.6;                      // size
      a[i * 8 + 5] = r(); a[i * 8 + 6] = r() > 0.5 ? 1 : 0; a[i * 8 + 7] = 0;
    }
    nPlasma = count; return buffer(a);
  }

  function buildEjecta(count) {
    var r = rng(99), a = new Float32Array(count * 8);
    for (var i = 0; i < count; i++) {
      var z = r() * 2 - 1, ph = r() * 6.2831853, s = Math.sqrt(1 - z * z);
      a[i * 8] = s * Math.cos(ph); a[i * 8 + 1] = z; a[i * 8 + 2] = s * Math.sin(ph);
      a[i * 8 + 3] = 0.25 + Math.pow(r(), 2) * 1.0;        // speed
      a[i * 8 + 4] = 0.9 + r() * 2.2;                      // size
      a[i * 8 + 5] = r(); a[i * 8 + 6] = r() * 0.25; a[i * 8 + 7] = 0;
    }
    nEjecta = count; return buffer(a);
  }

  function buildDust(count) {
    var r = rng(4242), a = new Float32Array(count * 8);
    for (var i = 0; i < count; i++) {
      var z = r() * 2 - 1, ph = r() * 6.2831853, s = Math.sqrt(1 - z * z);
      var rad = 1.5 + Math.pow(r(), 1.6) * 46;
      a[i * 8] = s * Math.cos(ph) * rad; a[i * 8 + 1] = z * rad * 0.7; a[i * 8 + 2] = s * Math.sin(ph) * rad;
      a[i * 8 + 3] = 0; a[i * 8 + 4] = 0.5 + r() * 1.3; a[i * 8 + 5] = r(); a[i * 8 + 6] = 0; a[i * 8 + 7] = 0;
    }
    nDust = count; return buffer(a);
  }

  function bakeNebula(w, h) {
    var tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    var fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    var complete = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    if (complete) {
      gl.viewport(0, 0, w, h);
      gl.disable(gl.BLEND);
      gl.useProgram(progNebula.p);
      bindQuad();
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(fb);
    return tex;
  }

  function bindQuad() {
    gl.bindBuffer(gl.ARRAY_BUFFER, quad);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2);
  }

  /* ------------------------------ set-up ------------------------------- */

  function build() {
    var hp = gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT);
    highp = !!(hp && hp.precision > 0);
    progNebula = program(VS_QUAD, FS_NEBULA, ['aPos']);
    progScene = program(VS_QUAD, FS_SCENE, ['aPos']);
    progStars = program(VS_STARS, FS_STARS, ['aDir', 'aStar']);
    progLines = program(VS_LINES, FS_LINES, ['aLine', 'aMeta']);
    progSparks = program(VS_SPARKS, FS_STARS, ['aA', 'aB']);
    quad = buffer(new Float32Array([-1, -1, 3, -1, -1, 3]));    // one big triangle
    var low = tier === 'low';
    starsBuf = buildStars(low ? 3500 : 9000);
    linesBuf = buildLines(low ? 56 : 96);
    plasmaBuf = buildPlasma(low ? 500 : 1500);
    ejectaBuf = buildEjecta(low ? 350 : 900);
    dustBuf = buildDust(low ? 300 : 800);
    nebulaTex = bakeNebula(low ? 1024 : 2048, low ? 512 : 1024);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
  }

  function init(cv, opts) {
    canvas = cv; opts = opts || {};
    tier = opts.tier || 'high';
    var attrs = { alpha: false, antialias: false, depth: false, stencil: false, premultipliedAlpha: false,
                  powerPreference: 'high-performance', preserveDrawingBuffer: !!opts.preserve };
    try { gl = canvas.getContext('webgl', attrs) || canvas.getContext('experimental-webgl', attrs); } catch (e) { gl = null; }
    if (!gl) return false;
    try { build(); } catch (e) { if (window.console) console.warn('[magnetar] WebGL set-up failed:', e.message); gl = null; return false; }
    canvas.addEventListener('webglcontextlost', function (ev) { ev.preventDefault(); lost = true; }, false);
    canvas.addEventListener('webglcontextrestored', function () {
      try { build(); lost = false; } catch (e) { ok = false; }
    }, false);
    ok = true;
    return true;
  }

  function resize(w, h, scale) {
    cssW = Math.max(1, w); cssH = Math.max(1, h);
    var bw = Math.max(2, Math.round(cssW * scale)), bh = Math.max(2, Math.round(cssH * scale));
    if (canvas.width !== bw || canvas.height !== bh) { canvas.width = bw; canvas.height = bh; }
    W = bw; H = bh; pxScale = bh / cssH;
  }

  /* ------------------------------- draw -------------------------------- */

  var magM = new Float32Array(9), magAxis = [0, 1, 0], ringArr = new Float32Array(16);

  function setCommon(P) {
    var u = P.u;
    if (u.uCam) gl.uniform3f(u.uCam, S.cam[0], S.cam[1], S.cam[2]);
    if (u.uRight) gl.uniform3f(u.uRight, S.right[0], S.right[1], S.right[2]);
    if (u.uUp) gl.uniform3f(u.uUp, S.up[0], S.up[1], S.up[2]);
    if (u.uFwd) gl.uniform3f(u.uFwd, S.fwd[0], S.fwd[1], S.fwd[2]);
    if (u.uTanHalf) gl.uniform1f(u.uTanHalf, S.tanHalf);
    if (u.uAspect) gl.uniform1f(u.uAspect, W / H);
    if (u.uShift) gl.uniform2f(u.uShift, S.shift[0], S.shift[1]);
    if (u.uTime) gl.uniform1f(u.uTime, S.time);
    if (u.uPx) gl.uniform1f(u.uPx, pxScale);
    if (u.uRes) gl.uniform2f(u.uRes, W, H);
    if (u.uLens) gl.uniform1f(u.uLens, S.lens);
    if (u.uMagM) gl.uniformMatrix3fv(u.uMagM, false, magM);
    if (u.uTwist) gl.uniform1f(u.uTwist, S.twist);
    if (u.uPulse) gl.uniform1f(u.uPulse, S.pulse);
    if (u.uFlash) gl.uniform1f(u.uFlash, S.flash);
  }

  function draw() {
    if (!ok || lost) return;
    // magnetic frame -> world:  Ry(spin) * Rz(tilt)   (column-major)
    var c = Math.cos(S.spin), s = Math.sin(S.spin), ct = Math.cos(S.tilt), st = Math.sin(S.tilt);
    magM[0] = c * ct;  magM[1] = st;  magM[2] = -s * ct;
    magM[3] = -c * st; magM[4] = ct;  magM[5] = s * st;
    magM[6] = s;       magM[7] = 0;   magM[8] = c;
    magAxis[0] = magM[3]; magAxis[1] = magM[4]; magAxis[2] = magM[5];
    for (var i = 0; i < 4; i++) { ringArr[i * 4] = S.rings[i][0]; ringArr[i * 4 + 1] = S.rings[i][1]; ringArr[i * 4 + 2] = S.rings[i][2]; ringArr[i * 4 + 3] = 0; }

    gl.viewport(0, 0, W, H);

    // 1 — scene
    gl.disable(gl.BLEND);
    gl.useProgram(progScene.p);
    setCommon(progScene);
    var u = progScene.u;
    gl.uniform1f(u.uSpin, S.spin);
    gl.uniform3f(u.uMag, magAxis[0], magAxis[1], magAxis[2]);
    gl.uniform1f(u.uExposure, S.exposure);
    gl.uniform1f(u.uNebGain, S.nebGain);
    gl.uniform1f(u.uDim, S.dim);
    gl.uniform1f(u.uBeam, S.beam);
    gl.uniform1f(u.uCrack, S.crack);
    gl.uniform1f(u.uHaze, S.haze);
    gl.uniform4fv(u.uRing, ringArr);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, nebulaTex);
    gl.uniform1i(u.uNeb, 0);
    bindQuad();
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);

    // 2 — stars
    if (S.starGain > 0.01) {
      gl.useProgram(progStars.p);
      setCommon(progStars);
      gl.uniform1f(progStars.u.uGain, S.starGain * Math.min(1, S.exposure));
      gl.bindBuffer(gl.ARRAY_BUFFER, starsBuf);
      gl.enableVertexAttribArray(0); gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
      gl.drawArrays(gl.POINTS, 0, nStars);
    }

    // 3 — field lines
    if (S.lineGain * S.reveal > 0.004) {
      gl.useProgram(progLines.p);
      setCommon(progLines);
      u = progLines.u;
      gl.uniform1f(u.uReveal, S.reveal);
      gl.uniform1f(u.uGain, S.lineGain * S.dim);
      gl.uniform1f(u.uShake, S.shake);
      gl.uniform1f(u.uWidth, 5.0);
      gl.bindBuffer(gl.ARRAY_BUFFER, linesBuf);
      gl.enableVertexAttribArray(0); gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 28, 0);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 16);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, linesIdx);
      gl.drawElements(gl.TRIANGLES, nLineIdx, gl.UNSIGNED_SHORT, 0);
    }

    // 4 — sparks: plasma, ejecta, dust
    gl.useProgram(progSparks.p);
    setCommon(progSparks);
    u = progSparks.u;
    gl.uniform1f(u.uResY, H);
    gl.uniform1f(u.uBurstAge, S.burstAge);
    function sparks(buf, n, mode, gain) {
      if (gain <= 0.004 || !n) return;
      gl.uniform1f(u.uMode, mode);
      gl.uniform1f(u.uGain, gain);
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.enableVertexAttribArray(0); gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 32, 0);
      gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16);
      gl.drawArrays(gl.POINTS, 0, n);
    }
    sparks(plasmaBuf, nPlasma, 0, S.sparkGain * S.reveal * S.dim * 0.9);
    if (S.burstAge >= 0 && S.burstAge < 7) sparks(ejectaBuf, nEjecta, 1, S.dim);
    sparks(dustBuf, nDust, 2, S.dustGain * Math.min(1, S.exposure));
  }

  /* ---------------------- projection helpers for the UI ---------------- */

  // world point -> CSS pixels (null when behind the camera)
  function project(P) {
    var vx = P[0] - S.cam[0], vy = P[1] - S.cam[1], vz = P[2] - S.cam[2];
    var z = vx * S.fwd[0] + vy * S.fwd[1] + vz * S.fwd[2];
    if (z <= 0.05) return null;
    var x = (vx * S.right[0] + vy * S.right[1] + vz * S.right[2]) / ((cssW / cssH) * S.tanHalf * z) + S.shift[0];
    var y = (vx * S.up[0] + vy * S.up[1] + vz * S.up[2]) / (S.tanHalf * z) + S.shift[1];
    return { x: (x * 0.5 + 0.5) * cssW, y: (0.5 - y * 0.5) * cssH, z: z };
  }

  // star centre and apparent radius in CSS pixels
  function starScreen() {
    var p = project([0, 0, 0]);
    var d = Math.sqrt(S.cam[0] * S.cam[0] + S.cam[1] * S.cam[1] + S.cam[2] * S.cam[2]);
    var r = d > 1.0001 ? Math.tan(Math.asin(1 / d)) / S.tanHalf * cssH * 0.5 : cssH * 4;
    return p ? { x: p.x, y: p.y, r: r, dist: d } : { x: cssW * 0.5, y: cssH * 0.5, r: r, dist: d };
  }

  // magnetic frame -> world (for anchoring labels to the field)
  function magToWorld(v) {
    return [magM[0] * v[0] + magM[3] * v[1] + magM[6] * v[2],
            magM[1] * v[0] + magM[4] * v[1] + magM[7] * v[2],
            magM[2] * v[0] + magM[5] * v[1] + magM[8] * v[2]];
  }

  // world radius -> CSS pixels at the star's depth (used to sync DOM effects with shock rings)
  function worldToPx(radius) {
    var d = Math.sqrt(S.cam[0] * S.cam[0] + S.cam[1] * S.cam[1] + S.cam[2] * S.cam[2]);
    return radius / (d * S.tanHalf) * cssH * 0.5;
  }

  // debug: show the baked nebula texture full-screen
  function debugNebula() {
    gl.viewport(0, 0, W, H); gl.disable(gl.BLEND);
    gl.useProgram(progNebula.p); bindQuad(); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  return {
    init: init, resize: resize, draw: draw, state: S, debugNebula: debugNebula,
    project: project, starScreen: starScreen, magToWorld: magToWorld, worldToPx: worldToPx,
    isOk: function () { return ok && !lost; },
    canvas: function () { return canvas; },
    size: function () { return { w: W, h: H, cssW: cssW, cssH: cssH }; },
    tier: function () { return tier; }
  };
})();

/* ==========================================================================
   DIRECTOR — moves the camera and schedules what the star does.

   • Intro: the camera starts ~120 m above the crust and pulls back
     exponentially until the whole magnetosphere is in frame.
   • Afterwards the page scroll position drives the camera (the further you
     scroll, the further you recede) and the pointer adds a little parallax.
   • The star spins once every 7.56 s — the real period of SGR 1806-20 —
     and every time a beam sweeps past the camera the page "pulses".
   ========================================================================== */

var Director = (function () {
  var E = Engine, S = E.state;
  var PERIOD = 7.56;                 // seconds per rotation
  var H0 = 0.012;                    // starting altitude (star radii): ~120 m for a 10 km star
  var T_BURST = 3.7, T_END = 5.6;    // intro timeline (seconds)

  var cam = { dist: 1 + H0, az: -0.55, el: 0.5, roll: 0.3, pitch: 0, sx: 0, sy: 0, dim: 1, lens: 0.55 };
  var hero = { dist: 6.6, az: 0.45, el: 0.25, roll: 0, sx: 0.40, sy: 0.02, dim: 1, lens: 0.55 };
  var keys = [];                     // scroll keyframes: {y, dist, az, el, sx, sy, dim, lens}
  var scrollY = 0, pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  var intro = { on: true, t: 0, burst: false, done: false, fast: false };
  var rings = [];                    // {born, speed, amp, width, decay}
  var burstBorn = -100, lastPulse = 0, pulseArmed = true, nextAuto = 40;
  var clock = 0, lastNow = 0, running = false, visible = true, reduced = false;
  var scale = 1, scaleMax = 1.5, frameAvg = 16, frames = 0, eco = false, skipFlip = false;
  var listeners = { frame: [], pulse: [], burst: [], introEnd: [], wave: [] };

  function on(name, fn) { listeners[name].push(fn); }
  function emit(name, a, b, c) { var l = listeners[name]; for (var i = 0; i < l.length; i++) l[i](a, b, c); }

  function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smooth(a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
  function smoother(x) { x = clamp(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10); }
  function outCubic(x) { x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); }

  /* ---------------------------- events --------------------------------- */

  function addRing(born, speed, amp, width, decay) {
    if (rings.length >= 4) rings.shift();
    rings.push({ born: born, speed: speed, amp: amp, width: width, decay: decay });
  }

  // A starquake: the crust cracks, the field snaps, a shell of light races outwards.
  function burst(strength, born) {
    strength = strength == null ? 1 : strength;
    burstBorn = born == null ? clock : born;
    addRing(burstBorn, 3.4, 1.15 * strength, 0.15, 0.30);
    addRing(burstBorn + 0.18, 2.3, 0.5 * strength, 0.24, 0.45);
    emit('burst', strength);
  }

  /* ---------------------------- camera --------------------------------- */

  // The opening shot. The camera starts in a skimming orbit ~120 m up, looking along the
  // surface towards the curved horizon, then climbs away exponentially while turning
  // back to face the star, until the whole magnetosphere fits in the frame.
  function introState(t) {
    var x = clamp((t - 0.35) / 3.5, 0, 1), u = 0.5 - 0.5 * Math.cos(Math.PI * x);
    var h = Math.exp(lerp(Math.log(H0), Math.log(hero.dist - 1), u)) * (1 + 0.3 * smooth(0, 0.5, t) * (1 - u));
    var e2 = outCubic(t / 4.8), e3 = smoother((t - 2.2) / 2.7);
    var horizon = Math.asin(1 / (1 + h));                       // angle between "straight down" and the horizon
    return {
      dist: 1 + h,
      az: hero.az - 1.25 * (1 - e2),
      el: lerp(0.66, hero.el, e2),
      roll: 0.26 * (1 - e2),
      pitch: Math.max(0, horizon - 0.15) * (1 - smooth(0.22, 0.80, u)),
      sx: hero.sx * e3, sy: hero.sy * e3,
      dim: 1, lens: hero.lens * smooth(1.2, 3.4, t)
    };
  }

  function scrollState(y) {
    if (!keys.length) return hero;
    if (y <= keys[0].y) return keys[0];
    for (var i = 0; i < keys.length - 1; i++) {
      var a = keys[i], b = keys[i + 1];
      if (y <= b.y) {
        var t = smoother((y - a.y) / Math.max(1, b.y - a.y));
        return {
          dist: Math.exp(lerp(Math.log(a.dist), Math.log(b.dist), t)),
          az: lerp(a.az, b.az, t), el: lerp(a.el, b.el, t), roll: 0,
          sx: lerp(a.sx, b.sx, t), sy: lerp(a.sy, b.sy, t),
          dim: lerp(a.dim, b.dim, t), lens: lerp(a.lens, b.lens, t)
        };
      }
    }
    return keys[keys.length - 1];
  }

  function applyCamera(c, parallax) {
    var az = c.az + pointer.x * 0.085 * parallax + 0.02 * Math.sin(clock * 0.11) * parallax;
    var el = clamp(c.el - pointer.y * 0.05 * parallax + 0.012 * Math.sin(clock * 0.083 + 1.0) * parallax, -1.2, 1.2);
    var ce = Math.cos(el), d = c.dist;
    var px = d * ce * Math.sin(az), py = d * Math.sin(el), pz = d * ce * Math.cos(az);
    var fx = -px / d, fy = -py / d, fz = -pz / d;
    // right = normalize(fwd x worldUp), up = right x fwd
    var rx = -fz, rz = fx, rl = Math.sqrt(rx * rx + rz * rz) || 1; rx /= rl; rz /= rl;
    var ux = -rz * fy, uy = rz * fx - rx * fz, uz = rx * fy;
    // pitch: tilt the view up from the star's centre towards the horizon (used by the opening shot)
    var p = c.pitch || 0;
    if (p) {
      var cpt = Math.cos(p), spt = Math.sin(p);
      var gx = fx * cpt + ux * spt, gy = fy * cpt + uy * spt, gz = fz * cpt + uz * spt;
      ux = ux * cpt - fx * spt; uy = uy * cpt - fy * spt; uz = uz * cpt - fz * spt;
      fx = gx; fy = gy; fz = gz;
    }
    var cr = Math.cos(c.roll), sr = Math.sin(c.roll);
    S.cam[0] = px; S.cam[1] = py; S.cam[2] = pz;
    S.fwd[0] = fx; S.fwd[1] = fy; S.fwd[2] = fz;
    S.right[0] = rx * cr + ux * sr; S.right[1] = uy * sr; S.right[2] = rz * cr + uz * sr;
    S.up[0] = ux * cr - rx * sr; S.up[1] = uy * cr; S.up[2] = uz * cr - rz * sr;
    S.shift[0] = c.sx; S.shift[1] = c.sy;
    S.dim = c.dim; S.lens = c.lens;
  }

  /* ----------------------------- update -------------------------------- */

  function update(dt) {
    if (reduced) dt *= 0.2;            // visitors who asked for less motion get a near-still star
    clock += dt;
    S.time = clock;
    S.spin = (clock / PERIOD) * 6.283185307 + 2.2;

    pointer.x += (pointer.tx - pointer.x) * (1 - Math.exp(-dt * 3));
    pointer.y += (pointer.ty - pointer.y) * (1 - Math.exp(-dt * 3));

    if (intro.on) {
      intro.t += dt * (intro.fast ? 5 : 1);
      var t = intro.t, c = introState(t);
      cam.dist = c.dist; cam.az = c.az; cam.el = c.el; cam.roll = c.roll; cam.pitch = c.pitch; cam.sx = c.sx; cam.sy = c.sy; cam.dim = 1; cam.lens = c.lens;
      S.exposure = 1 + 4.4 * Math.exp(-t * 2.5);              // eyes adapting to the glare
      S.haze = 0.92 * Math.exp(-t * 3.0);
      S.nebGain = smooth(0.4, 2.4, t) / S.exposure;
      S.starGain = smooth(0.5, 2.6, t);
      S.dustGain = 0.75 * smooth(0.6, 2.0, t);
      S.reveal = smooth(1.9, 4.3, t);
      S.beam = smooth(1.6, 3.8, t);
      S.sparkGain = smooth(2.0, 4.1, t);
      if (!intro.burst && t >= T_BURST) { intro.burst = true; burst(1, clock - (t - T_BURST) / (intro.fast ? 5 : 1)); }
      if (t >= T_END) { intro.on = false; intro.done = true; cam.pitch = 0; emit('introEnd'); }
      applyCamera(cam, smooth(3.0, 5.2, t));
    } else {
      var g = scrollState(scrollY), k = reduced ? 1 : 1 - Math.exp(-dt * 4.2);   // no gliding for reduced motion
      cam.dist = Math.exp(lerp(Math.log(cam.dist), Math.log(g.dist), k));
      cam.pitch = 0;
      cam.az += (g.az - cam.az) * k; cam.el += (g.el - cam.el) * k; cam.roll += (0 - cam.roll) * k;
      cam.sx += (g.sx - cam.sx) * k; cam.sy += (g.sy - cam.sy) * k;
      cam.dim += (g.dim - cam.dim) * k; cam.lens += (g.lens - cam.lens) * k;
      S.exposure = 1; S.haze = 0; S.nebGain = 1; S.starGain = 1; S.reveal = 1; S.beam = 1; S.sparkGain = 1; S.dustGain = 0.75;
      applyCamera(cam, 1);
      if (!reduced && clock > nextAuto && cam.dist < 9) { burst(0.8); nextAuto = clock + 34 + 22 * Math.abs(Math.sin(clock * 3.7)); }
    }

    // lighthouse pulse: how directly is the magnetic pole pointing at the camera?
    var st = Math.sin(S.tilt), ct = Math.cos(S.tilt), sp = Math.sin(S.spin), cp = Math.cos(S.spin);
    var mx = -cp * st, mz = sp * st;
    // (compare azimuths only, so the pulse comes once per turn whatever the camera's elevation)
    var al = (mx * S.cam[0] + mz * S.cam[2]) / ((Math.sqrt(mx * mx + mz * mz) || 1) * (Math.sqrt(S.cam[0] * S.cam[0] + S.cam[2] * S.cam[2]) || 1));
    S.pulse = Math.pow(Math.max(al, 0), 30);
    if (S.pulse > 0.42 && pulseArmed) {
      pulseArmed = false; lastPulse = clock;
      if (!intro.on && !reduced) addRing(clock, 2.0, 0.20, 0.20, 0.55);
      emit('pulse');
    } else if (S.pulse < 0.12) pulseArmed = true;

    // starquake envelope
    var ba = clock - burstBorn;
    S.burstAge = ba >= 0 && ba < 8 ? ba : -1;
    S.flash = ba >= 0 ? Math.exp(-ba * 4.6) : 0;
    S.crack = ba >= 0 ? Math.exp(-ba * 0.9) : 0;
    S.shake = ba >= 0 ? Math.exp(-ba * 2.6) : 0;

    // shock rings
    for (var i = rings.length - 1; i >= 0; i--) {
      var r = rings[i], age = clock - r.born;
      if (age > 14) { rings.splice(i, 1); continue; }
      r.rad = 1 + r.speed * Math.max(age, 0);
      r.a = age < 0 ? 0 : r.amp * Math.exp(-age * r.decay) / (1 + r.rad * 0.10);
      r.w = r.width * (1 + r.rad * 0.07);
    }
    for (var j = 0; j < 4; j++) {
      var q = rings[j];
      // far away the shells would read as thin geometric circles, so let them fade with distance
      S.rings[j][0] = q ? q.rad : 0; S.rings[j][1] = q ? q.a * (1 - smooth(45, 140, cam.dist)) : 0; S.rings[j][2] = q ? q.w : 1;
    }
  }

  /* ----------------------------- frame loop ---------------------------- */

  var fitW = 0, fitH = 0, touch = false;
  function fit() {
    var w = window.innerWidth, h = window.innerHeight;
    // phones: the address bar sliding away changes the height on every scroll; keep the tallest size seen
    if (touch && w === fitW && h < fitH && fitH - h < 180) h = fitH;
    fitW = w; fitH = h;
    if (touch) E.canvas().style.height = h + 'px';
    E.resize(w, h, Math.min(window.devicePixelRatio || 1, scaleMax) * scale);
  }

  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    if (!visible) { lastNow = now; return; }
    var dt = Math.min((now - lastNow) / 1000, 0.1);
    lastNow = now;
    if (dt <= 0) return;
    // far from the star nothing moves fast: draw every other frame to save battery
    eco = !intro.on && cam.dist > 40 && S.flash < 0.02;
    skipFlip = !skipFlip;
    update(dt);
    if (!(eco && skipFlip)) E.draw();
    emit('frame', dt, clock);
    // adaptive resolution: keep the frame time comfortable on slower GPUs
    frameAvg += (dt * 1000 - frameAvg) * 0.06;
    if (++frames % 45 === 0 && clock > 2) {
      var s0 = scale;
      if (frameAvg > 24 && scale > 0.5) scale = Math.max(0.5, scale * 0.86);
      else if (frameAvg < 17.2 && scale < 1) scale = Math.min(1, scale * 1.06);
      if (s0 !== scale) fit();
    }
  }

  function start(opts) {
    opts = opts || {};
    reduced = !!opts.reducedMotion;
    touch = !!opts.touch;
    scaleMax = opts.maxDpr || 1.5;
    if (opts.hero) for (var k in opts.hero) hero[k] = opts.hero[k];
    if (opts.skipIntro) finishIntro(true);
    fit();
    window.addEventListener('resize', fit);
    document.addEventListener('visibilitychange', function () { visible = !document.hidden; });
    running = true; lastNow = performance.now();
    requestAnimationFrame(function (n) { lastNow = n; requestAnimationFrame(frame); });
  }

  // jump straight to the settled hero view (used for reduced motion and repeat visits)
  function finishIntro(silent) {
    if (!intro.on) return;
    intro.t = T_END + 0.01;
    var c = introState(intro.t);
    for (var k in c) cam[k] = c[k];
    intro.on = false; intro.done = true; intro.burst = true;
    if (!silent) emit('introEnd');
  }

  function skipIntro() { if (intro.on && !intro.fast) intro.fast = true; }

  /* deterministic single frame — used by the automated visual tests */
  function seek(t, y) {
    running = false;
    clock = 0; rings.length = 0; burstBorn = -100; pulseArmed = true;
    intro.on = true; intro.t = 0; intro.burst = false; intro.done = false; intro.fast = false;
    cam.dist = 1 + H0;
    var n = Math.max(1, Math.round(t * 30));
    for (var i = 0; i < n; i++) update(t / n);
    if (y != null) { scrollY = y; for (var j = 0; j < 240; j++) update(1 / 60); }
    fit(); E.draw();
    emit('frame', 0, clock);
  }

  return {
    start: start, on: on, burst: burst, seek: seek, skipIntro: skipIntro, finishIntro: finishIntro,
    setKeys: function (k) { keys = k; },
    setScroll: function (y) { scrollY = y; },
    setPointer: function (x, y) { pointer.tx = x; pointer.ty = y; },
    setHero: function (h) { for (var k in h) hero[k] = h[k]; },
    cam: cam, hero: hero, intro: intro, PERIOD: PERIOD, T_END: T_END,
    clock: function () { return clock; },
    sincePulse: function () { return clock - lastPulse; },
    scale: function () { return scale; },
    frameMs: function () { return frameAvg; }
  };
})();

/* ==========================================================================
   APP — connects the star to the page: boot, intro, scroll, language, gauge.
   ========================================================================== */

var $ = function (s, r) { return (r || document).querySelector(s); };
var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
var root = document.documentElement;
var CFG = JSON.parse($('#cfg').textContent);
var mqReduced = window.matchMedia('(prefers-reduced-motion: reduce)');
var reduced = mqReduced.matches;
var coarse = window.matchMedia('(pointer: coarse)').matches;
var webgl = false;

function lang() { return root.getAttribute('data-lang') === 'tr' ? 'tr' : 'en'; }
function L(x) { return x ? x[lang()] : ''; }
function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
function store(kind, key, val) {            // storage may be blocked (private mode): never let it throw
  try {
    var s = kind === 'session' ? window.sessionStorage : window.localStorage;
    if (val === undefined) return s.getItem(key);
    s.setItem(key, val);
  } catch (e) {}
  return null;
}
function debounce(fn, ms) { var t; return function () { clearTimeout(t); t = setTimeout(fn, ms); }; }
function sup(n) { return String(n).replace(/[-0-9]/g, function (c) { return '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'.charAt(c === '-' ? 0 : +c + 1); }); }

/* ------------------------------ language ---------------------------------- */

function applyLang(l, save) {
  root.setAttribute('data-lang', l);
  root.lang = l;
  $$('[data-i18n]').forEach(function (el) {
    var d;
    try { d = JSON.parse(el.getAttribute('data-i18n')); } catch (e) { return; }
    for (var k in d) el.setAttribute(k, d[k][l]);
  });
  document.title = CFG.title[l];
  var md = $('meta[name="description"]');
  if (md) md.setAttribute('content', CFG.description[l]);
  if (save) store('local', 'mag-lang', l);
  document.dispatchEvent(new CustomEvent('mag:lang'));
}

/* --------------------------- numbers for humans --------------------------- */

function sci(x, digits) {                     // 3.5e12 -> "3.5 × 10¹²"
  if (!isFinite(x) || x <= 0) return '0';
  var e = Math.floor(Math.log(x) / Math.LN10 + 1e-9), m = x / Math.pow(10, e);
  var ms = m.toFixed(digits == null ? 1 : digits);
  if (ms.indexOf('10') === 0) { e += 1; ms = (1).toFixed(digits == null ? 1 : digits); }
  if (lang() === 'tr') ms = ms.replace('.', ',');
  return ms + ' × 10' + sup(e);
}
function group(n) { return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, lang() === 'tr' ? '.' : ','); }
function dec(x, d) { var s = x.toFixed(d); return lang() === 'tr' ? s.replace('.', ',') : s; }

var KM_AU = 1.495978707e8, KM_LY = 9.4607e12, C_KMS = 299792.458;

// The camera's real distance (star radii) is stretched into a much longer journey for the read-out.
function journeyKm(dist) {
  if (dist <= 8) return dist * 10;
  var u = Math.log(dist / 8) / Math.log(620 / 8);
  return Math.pow(10, 1.90309 + Math.pow(clamp(u, 0, 1.02), 0.85) * (17.4231 - 1.90309));   // ends ~28,000 light-years out
}
function fmtDistance(km) {
  var tr = lang() === 'tr';
  if (km < 1e5) return group(km) + ' km';
  if (km < KM_AU * 0.5) return sci(km) + ' km';
  if (km < KM_LY * 0.5) { var au = km / KM_AU; return (au < 100 ? dec(au, 1) : group(au)) + (tr ? ' AB' : ' AU'); }
  var ly = km / KM_LY;
  return (ly < 100 ? dec(ly, 1) : group(ly)) + (tr ? ' ışık yılı' : ' light-years');
}
function fmtLightTime(km) {
  var s = km / C_KMS, tr = lang() === 'tr';
  if (s < 1) return dec(s * 1000, 1) + ' ms';
  if (s < 120) return dec(s, 1) + (tr ? ' sn' : ' s');
  if (s < 7200) return dec(s / 60, 1) + (tr ? ' dk' : ' min');
  if (s < 172800) return dec(s / 3600, 1) + (tr ? ' saat' : ' h');
  if (s < 3.156e7) return dec(s / 86400, 1) + (tr ? ' gün' : ' days');
  var y = km / KM_LY;                         // light-years and years of light-time are the same number
  return (y < 100 ? dec(y, 1) : group(y)) + (tr ? ' yıl' : ' years');
}

/* ------------------------- camera keys from the page ---------------------- */

var sections = [];

function camOf(el) {
  var c = JSON.parse(el.getAttribute('data-cam'));
  var mobile = window.innerWidth < 900;
  if (mobile && c.m) for (var k in c.m) c[k] = c.m[k];
  if (mobile && !c.m) { c.dist *= 1.35; c.dim *= 0.8; }
  return { dist: c.dist, az: c.az, el: c.el, sx: c.x, sy: c.y, dim: c.dim, lens: 0.55 };
}

function buildKeys() {
  var vh = window.innerHeight, keys = [];
  sections = [];
  $$('[data-cam]').forEach(function (el) {
    var r = el.getBoundingClientRect(), top = r.top + window.scrollY, h = r.height, c = camOf(el);
    sections.push({ id: el.id, top: top, bottom: top + h });
    // hold the pose while the section fills the screen, glide between sections
    var y0 = top - vh * 0.22, y1 = top + h - vh * 0.78;
    if (el.id === 'top') { y0 = 0; y1 = Math.max(0, h - vh) + vh * 0.10; }
    if (y1 < y0) { y0 = y1 = top + h / 2 - vh / 2; }
    y0 = Math.max(0, y0);
    var a = { y: y0 }, b = { y: Math.max(y1, y0 + 1) };
    for (var k in c) { a[k] = c[k]; b[k] = c[k]; }
    keys.push(a, b);
  });
  keys.sort(function (p, q) { return p.y - q.y; });
  Director.setKeys(keys);
  var hero = $('#top');
  if (hero) Director.setHero(camOf(hero));
  onScroll();
}

var navEl, odoEl, navLinks = [], lastActive = '';
function onScroll() {
  var y = window.scrollY;
  Director.setScroll(y);
  if (navEl) navEl.classList.toggle('is-solid', y > 24);
  if (odoEl) odoEl.classList.toggle('is-on', y > window.innerHeight * 0.5);
  var probe = y + window.innerHeight * 0.42, active = 'top';
  for (var i = 0; i < sections.length; i++) if (probe >= sections[i].top) active = sections[i].id;
  if (active !== lastActive) {
    lastActive = active;
    navLinks.forEach(function (a) { a.classList.toggle('is-active', a.getAttribute('data-nav') === active); });
  }
}

/* --------------------------------- boot ----------------------------------- */

var pulseEls = [], lastPulse = -1, introEls = [], gaugeT = 0, lastNote = -1, noteT = 0;

function hideBoot() { var b = $('#boot'); if (b) b.classList.add('is-done'); }

function endIntro() {
  root.classList.remove('intro-on');
  root.classList.remove('intro-late');
  introEls.forEach(function (el) { el.style.removeProperty('--wr'); el.style.removeProperty('--wx'); el.style.removeProperty('--wy'); });
  store('session', 'mag-intro', '1');
}

function introFrame() {
  var S = Engine.state, cam = Director.cam, intro = Director.intro;
  var alt = (cam.dist - 1) * 10, altEl = $('#ih-alt'), bEl = $('#ih-b');
  if (altEl) altEl.textContent = alt < 1 ? group(alt * 1000) + ' m' : dec(alt, 1) + ' km';
  if (bEl) bEl.textContent = sci(1e15 / Math.pow(cam.dist, 3)) + ' G';
  // sweep the hero text into view with the first shock ring
  var star = Engine.starScreen();
  var wr = S.burstAge >= 0 ? Engine.worldToPx(1 + 3.4 * S.burstAge) + 80 : 0;
  if (S.burstAge >= 0) root.classList.add('intro-late');          // the read-outs make way for the page
  introEls.forEach(function (el) {
    var r = el.getBoundingClientRect();
    el.style.setProperty('--wx', (star.x - r.left).toFixed(0) + 'px');
    el.style.setProperty('--wy', (star.y - r.top).toFixed(0) + 'px');
    el.style.setProperty('--wr', wr.toFixed(0) + 'px');
  });
  if (!intro.on) endIntro();
}

function frame(dt, clock) {
  var S = Engine.state;
  if (root.classList.contains('intro-on')) introFrame();
  // the lighthouse pulse drives a few glows in the interface
  var p = Math.round(Math.min(1, S.pulse + S.flash) * 20) / 20;
  if (p !== lastPulse) { lastPulse = p; for (var i = 0; i < pulseEls.length; i++) pulseEls[i].style.setProperty('--pulse', p); }
  if (clock - gaugeT > 0.12) { gaugeT = clock; updateGauge(); }
}

function updateGauge() {
  var d = Director.cam.dist, km = journeyKm(d);
  var gd = $('#g-dist'), gv = $('#g-v2'), gk = $('#g-k2'), note = $('#g-note');
  if (!gd) return;
  gd.textContent = fmtDistance(km);
  var B = 1e15 * Math.pow(10 / km, 3);
  if (B >= 1e-3) { gk.textContent = L(CFG.ui.gauge_field); gv.textContent = (B >= 0.1 && B < 1e4 ? dec(B, B < 10 ? 1 : 0) : sci(B)) + ' G'; }
  else { gk.textContent = L(CFG.ui.gauge_light); gv.textContent = fmtLightTime(km); }
  var idx = -1;
  for (var i = 0; i < CFG.waypoints.length; i++) if (km >= CFG.waypoints[i].km * 0.92) idx = i;
  if (idx >= 0 && km > CFG.waypoints[idx].km * 60 && idx !== CFG.waypoints.length - 1) idx = -1;   // long past it
  var key = idx + ':' + lang();
  if (key !== lastNote) {
    lastNote = key;
    note.classList.remove('is-on');
    clearTimeout(noteT);
    if (idx >= 0) {
      setTimeout(function () { note.textContent = L(CFG.waypoints[idx].text); note.classList.add('is-on'); }, 260);
      noteT = setTimeout(function () { note.classList.remove('is-on'); }, 9000);
    }
  }
}

var toastT;
function toast(msg) {
  var el = $('#toast'); if (!el) return;
  el.textContent = msg; el.classList.add('is-on');
  clearTimeout(toastT); toastT = setTimeout(function () { el.classList.remove('is-on'); }, 2600);
}

function boot() {
  navEl = $('#nav');
  odoEl = $('#odo');
  navLinks = $$('[data-nav]');
  pulseEls = $$('.beat, .hero__logo, .nav__brand img');
  introEls = $$('.hero__inner, .hud');
  applyLang(lang(), false);

  var deepLink = window.location.hash.length > 1 && window.location.hash !== '#top';
  var skip = reduced || deepLink || window.scrollY > 40;
  var tier = (coarse || Math.min(window.innerWidth, window.innerHeight) < 700) ? 'low' : 'high';
  var debug = new URLSearchParams(window.location.search);

  try { webgl = Engine.init($('#sky'), { tier: tier, preserve: debug.has('shot') }); } catch (e) { webgl = false; }
  if (!webgl) {
    root.classList.add('no-webgl');
    root.classList.remove('intro-on');
    hideBoot();
  } else {
    buildKeys();
    Director.on('frame', frame);
    Director.on('introEnd', endIntro);
    Director.on('burst', function () { if (!Director.intro.on) toast(L(CFG.ui.burst)); if (typeof onBurst === 'function') onBurst(); });
    Director.on('pulse', function () { if (typeof onPulse === 'function') onPulse(); });
    if (debug.has('shot')) {                      // automated screenshots: one deterministic frame
      root.classList.toggle('intro-on', +debug.get('shot') < Director.T_END);
      buildKeys();
      Director.seek(+debug.get('shot'), debug.has('y') ? +debug.get('y') : (+debug.get('shot') >= Director.T_END ? window.scrollY : null));
      hideBoot();
    } else {
      if (skip) root.classList.remove('intro-on');
      Director.start({ reducedMotion: reduced, skipIntro: skip, touch: coarse, maxDpr: 1.5 });
      if (!skip && store('session', 'mag-intro')) Director.skipIntro();     // seen it this session: play it fast
      requestAnimationFrame(function () { requestAnimationFrame(hideBoot); });
    }
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', debounce(buildKeys, 160));
  window.addEventListener('load', buildKeys);
  document.addEventListener('mag:lang', function () { requestAnimationFrame(buildKeys); lastNote = -1; });
  if (window.ResizeObserver) new ResizeObserver(debounce(buildKeys, 200)).observe($('#main'));
  if (!coarse && !reduced) window.addEventListener('pointermove', function (e) {
    Director.setPointer(e.clientX / window.innerWidth * 2 - 1, e.clientY / window.innerHeight * 2 - 1);
  }, { passive: true });

  // any impatient gesture fast-forwards the intro
  var skipBtn = $('#skip-intro');
  function skipNow() { if (Director.intro.on) Director.skipIntro(); }
  if (skipBtn) skipBtn.addEventListener('click', skipNow);
  ['wheel', 'touchmove', 'keydown'].forEach(function (ev) { window.addEventListener(ev, skipNow, { passive: true }); });

  if (typeof initUI === 'function') initUI();
  onScroll();
}

/* ==========================================================================
   UI — everything the visitor can touch.
   ========================================================================== */

var lastBurstClick = 0;

/* reveal elements as they scroll into view; count numbers up; decode kickers */
function initReveal() {
  var els = $$('[data-reveal]');
  if (!('IntersectionObserver' in window)) { els.forEach(function (el) { el.classList.add('in'); }); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (!en.isIntersecting) return;
      var el = en.target;
      el.classList.add('in');
      io.unobserve(el);
      $$('[data-count]', el).forEach(countUp);
      if (el.hasAttribute('data-count')) countUp(el);
      if (el.classList.contains('kicker')) $$('.i18n', el).forEach(decode);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -7% 0px' });
  els.forEach(function (el) { io.observe(el); });
}

function countUp(el) {
  if (el.__done) return; el.__done = true;
  var target = +el.getAttribute('data-count'), plain = el.hasAttribute('data-plain');
  if (reduced) { el.textContent = plain ? target : group(target); return; }
  var from = plain ? target - 25 : 0, t0 = performance.now(), dur = 1500;
  (function tick(now) {
    var k = clamp((now - t0) / dur, 0, 1), e = 1 - Math.pow(1 - k, 4);
    var v = Math.round(from + (target - from) * e);
    el.textContent = plain ? v : group(v);
    if (k < 1) requestAnimationFrame(tick);
  })(t0);
}

function decode(el) {
  if (reduced || el.__dec) return; el.__dec = true;
  var final = el.textContent, glyphs = '01<>/#*+=ABCDEFGHKMNRSTXZ', n = 0, total = 16;
  (function tick() {
    n++;
    var out = '', shown = Math.floor(final.length * n / total);
    for (var i = 0; i < final.length; i++) {
      var ch = final.charAt(i);
      out += (i < shown || ch === ' ') ? ch : glyphs.charAt(Math.floor(Math.random() * glyphs.length));
    }
    el.textContent = n >= total ? final : out;
    if (n < total) setTimeout(tick, 34);
  })();
}

/* navigation, language, small-screen menu */
function initNav() {
  var btn = $('#menu-btn'), menu = $('#menu');
  function setMenu(open) {
    menu.classList.toggle('is-open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.style.overflow = open ? 'hidden' : '';
  }
  if (btn && menu) {
    btn.addEventListener('click', function () { setMenu(!menu.classList.contains('is-open')); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu.classList.contains('is-open')) { setMenu(false); btn.focus(); } });
    window.addEventListener('resize', function () { if (window.innerWidth > 1120) setMenu(false); });
  }
  var lb = $('#lang');
  if (lb) lb.addEventListener('click', function () { applyLang(lang() === 'tr' ? 'en' : 'tr', true); });
}

/* buttons that lean towards the pointer: a small joke about magnets */
function initMagnetic() {
  if (coarse || reduced) return;
  $$('[data-magnetic]').forEach(function (el) {
    el.addEventListener('pointermove', function (e) {
      var r = el.getBoundingClientRect();
      el.style.transform = 'translate(' + ((e.clientX - r.left - r.width / 2) * 0.22).toFixed(1) + 'px,' + ((e.clientY - r.top - r.height / 2) * 0.32).toFixed(1) + 'px)';
    });
    el.addEventListener('pointerleave', function () { el.style.transform = ''; });
  });
  $$('.card').forEach(function (el) {
    el.addEventListener('pointermove', function (e) {
      var r = el.getBoundingClientRect();
      el.style.setProperty('--mx', (e.clientX - r.left).toFixed(0) + 'px');
      el.style.setProperty('--my', (e.clientY - r.top).toFixed(0) + 'px');
    });
  });
}

/* the star reacts: click it for a starquake */
var INTERACTIVE = 'a,button,input,textarea,select,label,summary,dialog,.card,.sp,.shot,.tx,.frame,.subteam,.vm__card,.form,.curve';
function overStar(e) {
  if (!webgl || Director.intro.on) return false;
  if (e.target.closest && e.target.closest(INTERACTIVE)) return false;
  var s = Engine.starScreen(), dx = e.clientX - s.x, dy = e.clientY - s.y;
  return dx * dx + dy * dy < Math.pow(Math.max(s.r * 1.12, 24), 2);
}
function initStar() {
  document.addEventListener('click', function (e) {
    if (!overStar(e)) return;
    var now = performance.now();
    if (now - lastBurstClick < 1300) return;
    lastBurstClick = now;
    Director.burst(1);
  });
  if (!coarse) document.addEventListener('pointermove', function (e) { root.classList.toggle('on-star', overStar(e)); }, { passive: true });
}

/* season charts: hover or focus a pulse to read the match */
function initCurves() {
  $$('[data-curve]').forEach(function (box) {
    var read = $('.curve__read', box), trace = $('.trace', box), bars = $$('.bar', box), sel = null;
    if (trace && trace.getTotalLength) box.style.setProperty('--len', Math.ceil(trace.getTotalLength()));
    function show(bar) {
      bars.forEach(function (b) { b.classList.toggle('is-sel', b === bar); });
      if (!bar) { read.textContent = read.getAttribute('data-default-' + lang()); return; }
      var d = bar.dataset, word = L(CFG.ui[d.res === 'w' ? 'win' : (d.res === 'l' ? 'loss' : 'tie')]);
      read.innerHTML = 'Q' + d.n + ' · <b>' + word.toUpperCase() + '</b> ' + d.us + '–' + d.them + ' · ' + L(CFG.ui['with']) + ' ' + d['with'] + ' · ' + L(CFG.ui.vs) + ' ' + d.vs;
    }
    bars.forEach(function (bar) {
      bar.addEventListener('pointerenter', function () { show(bar); });
      bar.addEventListener('focus', function () { show(bar); });
      bar.addEventListener('click', function () { sel = sel === bar ? null : bar; show(sel); });
      bar.addEventListener('pointerleave', function () { show(sel); });
      bar.addEventListener('blur', function () { show(sel); });
    });
    document.addEventListener('mag:lang', function () { show(sel); });
  });
}

/* countdowns to the next events */
function initCountdowns() {
  var items = $$('[data-countdown]');
  if (!items.length) return;
  function tick() {
    var now = Date.now();
    items.forEach(function (el) {
      var diff = new Date(el.getAttribute('data-countdown')).getTime() - now;
      var clock = $('.count__clock', el), done = $('.count__done', el);
      if (!(diff > 0)) { clock.hidden = true; done.hidden = false; return; }
      var s = Math.floor(diff / 1000), v = { d: Math.floor(s / 86400), h: Math.floor(s % 86400 / 3600), m: Math.floor(s % 3600 / 60), s: s % 60 };
      $$('[data-u]', el).forEach(function (b) { var u = b.getAttribute('data-u'); b.textContent = u === 'd' ? v.d : ('0' + v[u]).slice(-2); });
    });
  }
  tick(); setInterval(tick, 1000);
}

/* project filter */
function initFilter() {
  var chips = $$('.chip'), cards = $$('#cards .card');
  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      var f = chip.getAttribute('data-filter');
      chips.forEach(function (c) { c.setAttribute('aria-pressed', c === chip ? 'true' : 'false'); });
      cards.forEach(function (card) { card.hidden = !(f === 'all' || card.getAttribute('data-cat') === f); if (!card.hidden) card.classList.add('in'); });
      buildKeys();
    });
  });
}

/* dialogs: project and news details */
function initModal() {
  var dlg = $('#modal'), body = $('#modal-body'), tag = $('#modal-tag'), opener = null;
  if (!dlg || !dlg.showModal) return;
  function open(id, push) {
    var host = document.getElementById(id), src = host && $('[data-full]', host);
    if (!src) return;
    opener = $('[data-open]', host);
    body.innerHTML = src.innerHTML;
    var tagSrc = $('.tag, .tx__date', host);
    tag.innerHTML = tagSrc ? tagSrc.innerHTML : '';
    body.scrollTop = 0;
    if (!dlg.open) dlg.showModal();
    if (push && window.history.replaceState) window.history.replaceState(null, '', '#' + id);
  }
  function close() { if (dlg.open) dlg.close(); }
  dlg.addEventListener('close', function () {
    body.innerHTML = '';
    if (window.history.replaceState) window.history.replaceState(null, '', window.location.pathname + window.location.search);
    if (opener) opener.focus();
  });
  dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.closest('[data-close]')) close(); });
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-open]'); if (b) open(b.getAttribute('data-open'), true); });
  // a link straight to one project or news item (also used by the old /projectDetails/.. addresses)
  function fromHash() {
    var h = window.location.hash.slice(1);
    if (/^[pn]-[\w-]+$/.test(h) && document.getElementById(h)) { document.getElementById(h).scrollIntoView({ block: 'center' }); open(h, false); }
  }
  window.addEventListener('hashchange', fromHash);
  setTimeout(fromHash, 350);
}

/* gallery: drag to scroll, click to enlarge */
function initGallery() {
  var strip = $('#strip'), shots = $$('.shot'), dlg = $('#lightbox'), img = $('#lb-img'), cap = $('#lb-cap'), idx = 0, moved = 0, down = false, sx = 0, sl = 0;
  if (!strip) return;
  function page(dir) { strip.scrollBy({ left: dir * strip.clientWidth * 0.8, behavior: reduced ? 'auto' : 'smooth' }); }
  var prev = $('#strip-prev'), next = $('#strip-next');
  if (prev) prev.addEventListener('click', function () { page(-1); });
  if (next) next.addEventListener('click', function () { page(1); });
  strip.addEventListener('pointerdown', function (e) { if (e.pointerType !== 'mouse') return; down = true; moved = 0; sx = e.clientX; sl = strip.scrollLeft; });
  window.addEventListener('pointermove', function (e) { if (!down) return; moved = Math.abs(e.clientX - sx); if (moved > 4) strip.scrollLeft = sl - (e.clientX - sx); });
  window.addEventListener('pointerup', function () { down = false; });
  function show(i) {
    var live = shots.filter(function (s) { return !s.classList.contains('img-missing'); });
    if (!live.length) return;
    idx = (i + live.length) % live.length;
    var s = live[idx];
    img.src = s.getAttribute('data-full');
    img.alt = s.getAttribute('aria-label') || '';
    cap.innerHTML = $('.shot__cap', s).innerHTML;
  }
  shots.forEach(function (s) {
    s.addEventListener('click', function () {
      if (moved > 6 || !dlg || !dlg.showModal) return;
      var live = shots.filter(function (x) { return !x.classList.contains('img-missing'); });
      show(live.indexOf(s)); dlg.showModal();
    });
  });
  if (!dlg) return;
  $('#lb-prev').addEventListener('click', function () { show(idx - 1); });
  $('#lb-next').addEventListener('click', function () { show(idx + 1); });
  dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.classList.contains('lightbox__stage') || e.target.closest('[data-close]')) dlg.close(); });
  dlg.addEventListener('keydown', function (e) { if (e.key === 'ArrowLeft') show(idx - 1); if (e.key === 'ArrowRight') show(idx + 1); });
  dlg.addEventListener('close', function () { img.removeAttribute('src'); });
}

/* contact form */
function initForm() {
  var form = $('#contact-form'), status = $('#form-status'), t0 = Date.now();
  if (!form) return;
  function say(key, err) { status.textContent = L(CFG.ui[key]); status.classList.toggle('is-err', !!err); status.setAttribute('data-key', key); }
  document.addEventListener('mag:lang', function () { var k = status.getAttribute('data-key'); if (k) status.textContent = L(CFG.ui[k]); });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var f = form.elements, data = { first_name: f.first_name.value.trim(), last_name: f.last_name.value.trim(), email: f.email.value.trim(),
      phone: f.phone.value.trim(), message: f.message.value.trim(), website: f.website.value, elapsed: Date.now() - t0, lang: lang() };
    if (!data.first_name || !data.last_name || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(data.email) || data.message.length < 5) { say('f_invalid', true); return; }
    if (CFG.static) { say('f_static', true); return; }
    var btn = form.querySelector('button[type="submit"]');
    btn.disabled = true; say('f_sending');
    fetch(form.getAttribute('action'), { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(data) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j && j.ok, code: j && j.error }; }); })
      .then(function (r) { if (r.ok) { say('f_ok'); form.reset(); t0 = Date.now(); } else say(r.code === 'invalid' ? 'f_invalid' : 'f_err', true); })
      .catch(function () { say('f_err', true); })
      .then(function () { btn.disabled = false; });
  });
}

/* broken or missing images never leave a hole in the layout */
function initImages() {
  function missing(img) { var host = img.closest('[data-img]'); if (host) host.classList.add('img-missing'); }
  document.addEventListener('error', function (e) { if (e.target && e.target.tagName === 'IMG') missing(e.target); }, true);
  $$('img').forEach(function (img) { if (img.complete && img.naturalWidth === 0 && img.getAttribute('src')) missing(img); });
}

function initUI() {
  initImages(); initReveal(); initNav(); initMagnetic(); initStar(); initCurves(); initCountdowns();
  initFilter(); initModal(); initGallery(); initForm();
  if (typeof initAudio === 'function') initAudio();
  var top = $('#back-top');
  if (top) top.addEventListener('click', function (e) { e.preventDefault(); window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' }); });
}

/* ==========================================================================
   SOUND — optional, off until the visitor asks for it. Everything is
   synthesised in the browser: a low drone, a soft tick each time the beam
   sweeps past (radio pulsars really do sound like a slow metronome), and a
   rumble for starquakes.
   ========================================================================== */

var Sound = (function () {
  var ctx = null, master = null, noiseBuf = null, on = false;

  function ensure() {
    if (ctx) return true;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    ctx = new AC();
    master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
    var lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 420; lp.connect(master);
    [[55, 0.30], [82.41, 0.16], [110.4, 0.07], [164.8, 0.03]].forEach(function (v, i) {
      var o = ctx.createOscillator(), g = ctx.createGain(), l = ctx.createOscillator(), lg = ctx.createGain();
      o.type = 'sine'; o.frequency.value = v[0]; g.gain.value = v[1];
      l.frequency.value = 0.05 + i * 0.031; lg.gain.value = v[1] * 0.45;      // slow breathing
      l.connect(lg); lg.connect(g.gain); o.connect(g); g.connect(lp); o.start(); l.start();
    });
    var len = ctx.sampleRate * 2, d;
    noiseBuf = ctx.createBuffer(1, len, ctx.sampleRate); d = noiseBuf.getChannelData(0);
    for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    return true;
  }

  function noise() { var s = ctx.createBufferSource(); s.buffer = noiseBuf; return s; }

  function set(v) {
    if (v && !ensure()) return false;
    on = v;
    if (!ctx) return true;
    if (v && ctx.state === 'suspended') ctx.resume();
    var t = ctx.currentTime;
    master.gain.cancelScheduledValues(t);
    master.gain.setValueAtTime(master.gain.value, t);
    master.gain.linearRampToValueAtTime(v ? 0.5 : 0, t + (v ? 1.4 : 0.35));
    return true;
  }

  function tick() {
    if (!on || !ctx) return;
    var t = ctx.currentTime, n = noise(), bp = ctx.createBiquadFilter(), g = ctx.createGain();
    bp.type = 'bandpass'; bp.frequency.value = 1500; bp.Q.value = 5;
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.16, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22);
    n.connect(bp); bp.connect(g); g.connect(master); n.start(t); n.stop(t + 0.25);
    var o = ctx.createOscillator(), og = ctx.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(330, t); o.frequency.exponentialRampToValueAtTime(165, t + 0.5);
    og.gain.setValueAtTime(0.0001, t); og.gain.exponentialRampToValueAtTime(0.05, t + 0.02); og.gain.exponentialRampToValueAtTime(0.0001, t + 0.6);
    o.connect(og); og.connect(master); o.start(t); o.stop(t + 0.65);
  }

  function quake() {
    if (!on || !ctx) return;
    var t = ctx.currentTime, o = ctx.createOscillator(), og = ctx.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(96, t); o.frequency.exponentialRampToValueAtTime(28, t + 1.4);
    og.gain.setValueAtTime(0.0001, t); og.gain.exponentialRampToValueAtTime(0.55, t + 0.03); og.gain.exponentialRampToValueAtTime(0.0001, t + 1.8);
    o.connect(og); og.connect(master); o.start(t); o.stop(t + 1.9);
    var n = noise(), lp = ctx.createBiquadFilter(), g = ctx.createGain();
    lp.type = 'lowpass'; lp.frequency.setValueAtTime(3800, t); lp.frequency.exponentialRampToValueAtTime(160, t + 1.6);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.22, t + 0.04); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.9);
    n.connect(lp); lp.connect(g); g.connect(master); n.start(t); n.stop(t + 2);
  }

  document.addEventListener('visibilitychange', function () {
    if (!ctx || !on) return;
    if (document.hidden) ctx.suspend(); else ctx.resume();
  });

  return { set: set, tick: tick, quake: quake, isOn: function () { return on; } };
})();

function onPulse() { Sound.tick(); }
function onBurst() { Sound.quake(); }

function initAudio() {
  var btn = $('#sound');
  if (!btn) return;
  if (!(window.AudioContext || window.webkitAudioContext)) { btn.hidden = true; return; }
  btn.addEventListener('click', function () {
    var want = !Sound.isOn();
    if (Sound.set(want)) btn.setAttribute('aria-pressed', want ? 'true' : 'false');
  });
}

/* ------------------------------- start-up -------------------------------- */

function startSite() {
  try { boot(); }
  catch (e) {                                  // whatever happens, never leave the page hidden
    root.classList.remove('intro-on');
    hideBoot();
    if (window.console) console.error('[magnetar]', e);
  }
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', startSite); else startSite();

// watchdog: if the intro has not handed over after a while, show the page anyway
setTimeout(function () {
  if (root.classList.contains('intro-on')) { if (webgl) Director.finishIntro(); root.classList.remove('intro-on'); }
  hideBoot();
}, 11000);

})();
"""


# ══════════════════════════════════════════════════════════════════════════════
#  6. SERVER  —  a small WSGI application (standard library only).
#     `application` is what a hosting service such as PythonAnywhere imports.
# ══════════════════════════════════════════════════════════════════════════════

MIME = {
    ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
    ".svg": "image/svg+xml", ".ico": "image/x-icon", ".avif": "image/avif", ".woff2": "font/woff2", ".woff": "font/woff",
    ".mp4": "video/mp4", ".webm": "video/webm", ".pdf": "application/pdf", ".txt": "text/plain; charset=utf-8",
    ".json": "application/json", ".webmanifest": "application/manifest+json",
}

# Addresses of the previous website -> the matching place on this one.
LEGACY_PAGES = {"aboutus": "about", "projects": "impact", "blog": "news", "sponsors": "sponsors",
                "contact": "contact", "resources": "resources", "gallery": "gallery", "admin": "top"}
LEGACY_PROJECTS = {old: "p-" + p["id"] for p in PROJECTS for old in p.get("legacy", ())}
LEGACY_NEWS = {n["legacy"]: "n-" + n["id"] for n in NEWS if n.get("legacy")}

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_write_lock = threading.Lock()
_recent = {}                                   # visitor -> times of their recent messages


def _sha256(text):
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


class Site:
    """The rendered page, built once and kept in memory together with its compressed copy."""

    def __init__(self):
        self.html = build_page(static=False).encode("utf-8")
        self.gz = gzip.compress(self.html, 6)
        self.etag = '"%s"' % hashlib.sha256(self.html).hexdigest()[:20]
        self.csp = "; ".join([
            "default-src 'self'",
            "script-src 'sha256-%s' 'sha256-%s'" % (_sha256(HEAD_JS), _sha256(JS)),   # only the two scripts of this file may run
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data:",
            "font-src 'self'",
            "connect-src 'self'",
            "object-src 'none'", "base-uri 'none'", "form-action 'self'", "frame-ancestors 'none'",
        ])


_site = None


def site():
    global _site
    if _site is None:
        _site = Site()
    return _site


def _headers(environ, extra=(), csp=True):
    h = [("X-Content-Type-Options", "nosniff"),
         ("Referrer-Policy", "strict-origin-when-cross-origin"),
         ("X-Frame-Options", "DENY"),
         ("Permissions-Policy", "geolocation=(), camera=(), microphone=(), payment=()"),
         ("Cross-Origin-Opener-Policy", "same-origin")]
    if csp:
        h.append(("Content-Security-Policy", site().csp))
    if environ.get("wsgi.url_scheme") == "https" or environ.get("HTTP_X_FORWARDED_PROTO", "") == "https":
        h.append(("Strict-Transport-Security", "max-age=31536000"))
    return h + list(extra)


def _reply(environ, start_response, status, body, ctype="text/plain; charset=utf-8", extra=(), csp=True):
    if isinstance(body, str):
        body = body.encode("utf-8")
    start_response(status, _headers(environ, [("Content-Type", ctype), ("Content-Length", str(len(body)))] + list(extra), csp))
    return [] if environ.get("REQUEST_METHOD") == "HEAD" else [body]


def _redirect(environ, start_response, where, permanent=False):
    return _reply(environ, start_response, "301 Moved Permanently" if permanent else "302 Found", "", extra=[("Location", where)])


def _base_url(environ):
    scheme = environ.get("HTTP_X_FORWARDED_PROTO") or environ.get("wsgi.url_scheme", "http")
    host = environ.get("HTTP_HOST") or "%s:%s" % (environ.get("SERVER_NAME", "localhost"), environ.get("SERVER_PORT", "80"))
    return "%s://%s" % (scheme, host)


def embedded_asset(rel):
    """The logo is carried inside this file, so the brand survives even without the asset folder."""
    if rel in ("img/logo.webp", "img/logo-sm.webp"):
        return base64.b64decode(LOGO_WEBP_BASE64), "image/webp"
    return None, None


def _serve_asset(environ, start_response, rel):
    rel = rel.replace("\\", "/")
    path = (ASSET_DIR / rel).resolve()
    inside = ASSET_DIR.resolve() in path.parents              # never serve anything outside the asset folder
    ctype = MIME.get(path.suffix.lower())
    if inside and ctype and path.is_file():
        stat = path.stat()
        etag = '"%x-%x"' % (int(stat.st_mtime), stat.st_size)
        cache = [("Cache-Control", "public, max-age=604800"), ("ETag", etag)]
        if environ.get("HTTP_IF_NONE_MATCH") == etag:
            start_response("304 Not Modified", _headers(environ, cache, csp=False))
            return []
        return _reply(environ, start_response, "200 OK", path.read_bytes(), ctype, cache, csp=False)
    data, ctype = embedded_asset(rel)
    if data:
        return _reply(environ, start_response, "200 OK", data, ctype, [("Cache-Control", "public, max-age=86400")], csp=False)
    return _reply(environ, start_response, "404 Not Found", "Not found", csp=False)


def _clean(value, limit):
    return _CONTROL_RE.sub("", str(value or "")).strip()[:limit]


def save_message(fields, visitor):
    """Validate a contact form submission and append it to the inbox file. Returns (ok, error-code)."""
    if fields.get("website"):                                   # hidden field: only robots fill it in
        return True, ""                                         # pretend all is well, store nothing
    msg = {
        "first_name": _clean(fields.get("first_name"), 80), "last_name": _clean(fields.get("last_name"), 80),
        "email": _clean(fields.get("email"), 160), "phone": _clean(fields.get("phone"), 40),
        "message": _clean(fields.get("message"), 4000), "lang": "tr" if fields.get("lang") == "tr" else "en",
    }
    if not msg["first_name"] or not msg["last_name"] or not _EMAIL_RE.match(msg["email"]) or len(msg["message"]) < 5:
        return False, "invalid"
    now = time.time()
    with _write_lock:
        if len(_recent) > 5000:                                 # keep the rate-limit table small
            _recent.clear()
        times = [x for x in _recent.get(visitor, []) if now - x < MESSAGE_WINDOW_MIN * 60]
        if len(times) >= MESSAGE_LIMIT:
            _recent[visitor] = times
            return False, "busy"
        times.append(now)
        _recent[visitor] = times
        msg["received"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with open(MESSAGES_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(msg, ensure_ascii=False) + "\n")
    return True, ""


def _contact(environ, start_response):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    if length <= 0 or length > 20000:
        return _reply(environ, start_response, "400 Bad Request", '{"ok":false,"error":"invalid"}', "application/json")
    raw = environ["wsgi.input"].read(length)
    ctype = environ.get("CONTENT_TYPE", "")
    is_json = "application/json" in ctype
    try:
        if is_json:
            fields = json.loads(raw.decode("utf-8"))
            if not isinstance(fields, dict):
                raise ValueError("not an object")
        else:                                                   # plain HTML form post (no JavaScript)
            fields = {k: v[0] for k, v in parse_qs(raw.decode("utf-8"), keep_blank_values=True).items()}
    except (ValueError, UnicodeDecodeError):
        return _reply(environ, start_response, "400 Bad Request", '{"ok":false,"error":"invalid"}', "application/json")
    visitor = (environ.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or environ.get("REMOTE_ADDR", "?"))[:64]
    try:
        ok, error = save_message(fields, visitor)
    except OSError:
        ok, error = False, "storage"
    if not is_json:                                             # no JavaScript: answer with a small page
        note = ("Message received. Thank you! · Mesajınız ulaştı. Teşekkürler!" if ok else
                "The message could not be sent. Please go back and check the form. · Mesaj gönderilemedi.")
        return _reply(environ, start_response, "200 OK" if ok else "400 Bad Request",
                      NOT_FOUND.replace("<b>404</b>", "").replace("404 · ", "").replace("Nothing orbits here. Bu yörüngede bir şey yok.", note),
                      "text/html; charset=utf-8")
    status = "200 OK" if ok else ("429 Too Many Requests" if error == "busy" else ("400 Bad Request" if error == "invalid" else "500 Internal Server Error"))
    return _reply(environ, start_response, status, json.dumps({"ok": ok, "error": error}), "application/json", [("Cache-Control", "no-store")])


NOT_FOUND = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 · Magnetar #10205</title><style>html{background:#02030a;color:#cfdcf7;font:16px/1.6 system-ui,sans-serif}body{min-height:100vh;margin:0;display:grid;place-items:center;text-align:center}
b{display:block;font:400 clamp(3rem,16vw,9rem)/1 monospace;color:transparent;-webkit-text-stroke:1px #22d3ff}a{color:#22d3ff}</style>
<main><b>404</b><p>Nothing orbits here. Bu yörüngede bir şey yok.</p><p><a href="/">Magnetar #10205</a></p></main></html>"""


def application(environ, start_response):
    """WSGI entry point."""
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/") or "/"

    if path == "/api/contact":
        if method != "POST":
            return _reply(environ, start_response, "405 Method Not Allowed", "POST only", extra=[("Allow", "POST")])
        return _contact(environ, start_response)
    if method not in ("GET", "HEAD"):
        return _reply(environ, start_response, "405 Method Not Allowed", "Method not allowed", extra=[("Allow", "GET, HEAD")])

    if path in ("/", "/index.html"):
        s = site()
        cache = [("Cache-Control", "no-cache"), ("ETag", s.etag), ("Vary", "Accept-Encoding")]
        if environ.get("HTTP_IF_NONE_MATCH") == s.etag:
            start_response("304 Not Modified", _headers(environ, cache))
            return []
        if "gzip" in environ.get("HTTP_ACCEPT_ENCODING", ""):
            return _reply(environ, start_response, "200 OK", s.gz, "text/html; charset=utf-8", cache + [("Content-Encoding", "gzip")])
        return _reply(environ, start_response, "200 OK", s.html, "text/html; charset=utf-8", cache)

    if path.startswith("/assets/"):
        return _serve_asset(environ, start_response, path[len("/assets/"):])
    if path == "/favicon.ico":
        return _serve_asset(environ, start_response, "img/icon-180.png")
    if path == "/robots.txt":
        return _reply(environ, start_response, "200 OK", "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % _base_url(environ))
    if path == "/sitemap.xml":
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               "<url><loc>%s/</loc></url></urlset>\n" % esc(_base_url(environ)))
        return _reply(environ, start_response, "200 OK", xml, "application/xml; charset=utf-8")
    if path == "/healthz":
        return _reply(environ, start_response, "200 OK", "ok")

    # addresses from the previous website
    parts = [p for p in path.split("/") if p]
    if len(parts) == 1 and parts[0] in LEGACY_PAGES:
        return _redirect(environ, start_response, "/#" + LEGACY_PAGES[parts[0]], permanent=True)
    if len(parts) == 2 and parts[1].isdigit() and parts[0] in ("projectDetails", "blogDetails"):
        table, fallback = (LEGACY_PROJECTS, "impact") if parts[0] == "projectDetails" else (LEGACY_NEWS, "news")
        return _redirect(environ, start_response, "/#" + table.get(int(parts[1]), fallback), permanent=True)

    return _reply(environ, start_response, "404 Not Found", NOT_FOUND, "text/html; charset=utf-8")


app = application            # the name some hosts and tutorials expect


# ══════════════════════════════════════════════════════════════════════════════
#  7. EMBEDDED LOGO
#     The team logo (WebP), so the site keeps its identity even without the asset folder.
# ══════════════════════════════════════════════════════════════════════════════

LOGO_WEBP_BASE64 = """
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
cUoriAOmhLwIeCc7HqxUNDICPK0FPyie1GwWY30VsJ0JbLykD36yXhxy+Kcz7rMMOe0BP0/Aqox1yl8D59Sv+yiV1H9+niucOum1
MfxtCZEzyvIE1Aqh3yRMWK6DK0yVkecI6CJO43Zi3b0rRdRGJTxAiu/6zQJ1TP8IkcyPHe/d0qNRq8N7sH7eSY4e1w3bfoMuZksq
ZX9fvblWgsSeoCowV3xeGBeQsEjHtEIK2iydxbJJfO+/YwRgQL2cPP39saGSNT38DG5U/F2cY0ciLvmIMgdmQasIPw9ypNXGp9Tl
0ztPpmw0xcvELzZzD7uyT6/XLfJBWjuvohP+PcqPmt17pCVCusH6x9AvQ9lUdQh9O6DuHKU2PlPvOZuJDgl60f3iZe7U7iHlCfzA
8yGrk8HvoRyzaIU+pKVTQ48UKp+Lss7uJTY2eEGoqH3LFfvgXBSJLu9JxZk/+YBldzuahbV/LXQfiMKD4IZalhjkkQe+S9RXlHIa
SvNThMrc2B+3pHiQXOX8szTQOU5VV+fwpQsd/79b/p/xmw9vciOLGG8Zn6Iv33USbMiZ9//t6UgyLFHjdGJkJT8TKrOqnxNzFmIt
L/4kqP787QEWK/cZ2fIuZZazL7yZ82WmgOTdTNAnSLC4G7OUtSzfhCdeK3c0C6QAiQmqjyGUgD3C6hdSAhkHy2ehEf7OcJu5R+Yd
V2C7OW22+LPvJywA9UQbb0lQmSl5j4U0AFwPvbqJ97m71A4sLWEWCfI0+Y8rlfc9OIYYW982Ty41LP91rS8HRZfs9mg0EGjvTtGp
A0ds4NDUx3xD7yldRJsyJn4s/BurwZh7jueoQTh2WOpx9CopNue2wTD+j1IVO4uOI/PP/wxKj20Lb9Pikmz0zwCQM/2Axd1HDgfb
qgaIL+Fw/d5UW7tEIPCn4s/B8qfi7OW227qzoGtvoI+ji2kWyJklMEWjxtGBpBNEbUATK5tz3wKQqn4uzlttviz8Hyp+LsyQLHEo
W0kNhWwHd8XZy223xZ+D5U/F2cttt8Wfg+VPxdnLbbfFn4PlT8XZy223xZ+D5U/F2dDJVPxdnLbbfFn4PaAA/vwNoAAAAABPOaif
GxKmsuvEeU2lrErbcZ2CNzhqCAh1oAI+CJnDOQTZAVSI+JOXKCN7p2Yfa+Gx+eRYLSyE7cLY4dDOPuTZyquF9UDirM4m4ZrN9pVo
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
RSjwAAAAAAAAAAAAAA==
"""


# ══════════════════════════════════════════════════════════════════════════════
#  8. COMMAND LINE
# ══════════════════════════════════════════════════════════════════════════════

def referenced_assets():
    """Every file in the asset folder that the page refers to."""
    files = set(re.findall(r'%s/((?:img|fonts)/[\w.\-]+)' % ASSETS, build_page() ))
    return sorted(files)


def check():
    """Build the page and report missing assets. Returns the number of problems found."""
    page = build_page()
    missing = [f for f in referenced_assets() if not (ASSET_DIR / f).is_file() and not embedded_asset(f)[0]]
    print("Page built: %d KB of HTML (%d KB compressed)." % (len(page.encode("utf-8")) // 1024, len(gzip.compress(page.encode("utf-8"))) // 1024))
    print("Content: %d seasons, %d projects, %d news items, %d sponsors, %d gallery photos." % (len(SEASONS), len(PROJECTS), len(NEWS), len(SPONSORS), len(GALLERY)))
    if not ASSET_DIR.is_dir():
        print("Asset folder not found: %s\n  The site works, but photos, sponsor logos and fonts will be missing." % ASSET_DIR)
    elif missing:
        print("Missing from %s:" % ASSET_DIR)
        for f in missing:
            print("  - " + f)
    else:
        print("All %d referenced asset files are present." % len(referenced_assets()))
    return len(missing)


def export(target):
    """Write a static copy of the site: index.html plus the asset folder."""
    out = Path(target).resolve()
    (out / "assets" / "img").mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(build_page(static=True), encoding="utf-8")
    if ASSET_DIR.is_dir():
        shutil.copytree(str(ASSET_DIR), str(out / "assets"), dirs_exist_ok=True)
    for name in ("logo.webp", "logo-sm.webp"):                 # make sure the logo is always there
        if not (out / "assets" / "img" / name).is_file():
            (out / "assets" / "img" / name).write_bytes(base64.b64decode(LOGO_WEBP_BASE64))
    print("Static site written to %s\nOpen index.html, or upload the folder to any web host." % out)
    print("Note: a static copy has no server, so the contact form shows your other contact channels instead.")


def serve(host, port, open_browser=True):
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

    class Server(ThreadingMixIn, WSGIServer):
        daemon_threads = True
        # On Windows "reuse address" would let two copies listen on the same port at once,
        # so it is only switched on elsewhere (where it simply allows a quick restart).
        allow_reuse_address = os.name != "nt"

    class Handler(WSGIRequestHandler):
        def log_message(self, fmt, *args):                      # keep the console quiet: only pages and problems
            line = fmt % args
            if '"GET /assets/' not in line or ' 404 ' in line:
                sys.stderr.write("  %s\n" % line)

    site()                                                      # build the page now, so mistakes show up at once
    httpd = None
    for candidate in range(port, port + 20):
        try:
            httpd = make_server(host, candidate, application, server_class=Server, handler_class=Handler)
            break
        except OSError:
            continue
    if httpd is None:
        sys.exit("No free port between %d and %d." % (port, port + 19))
    shown = "127.0.0.1" if host in ("0.0.0.0", "") else host
    url = "http://%s:%d/" % (shown, httpd.server_port)
    print("\n  MAGNETAR #10205  ·  the site is live at  %s\n  Press Ctrl+C to stop.\n" % url, flush=True)
    if not ASSET_DIR.is_dir():
        print("  Note: the folder '%s' was not found next to this file;\n  photos, sponsor logos and fonts will be missing.\n" % ASSET_DIR.name, flush=True)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    finally:
        httpd.server_close()


def serve_with_reload(argv):
    """--dev: run the server in a child process and restart it whenever this file changes."""
    me = Path(__file__).resolve()
    child_args = [sys.executable, str(me)] + [a for a in argv if a != "--dev"] + ["--child"]
    first = True
    try:
        while True:
            stamp = me.stat().st_mtime
            proc = subprocess.Popen(child_args + ([] if first else ["--no-browser"]))
            first = False
            while proc.poll() is None:
                time.sleep(0.5)
                if me.stat().st_mtime != stamp:
                    print("  File changed, restarting...")
                    proc.terminate()
                    proc.wait()
                    break
            else:
                if proc.returncode not in (0, None):            # it crashed (probably a typo): wait for the next save
                    print("  Waiting for the file to be saved again...")
                    while me.stat().st_mtime == stamp:
                        time.sleep(0.5)
                else:
                    return
    except KeyboardInterrupt:
        pass


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description="Magnetar #10205 team website (single file).")
    ap.add_argument("--host", default=None, help="address to listen on (default %s)" % DEFAULT_HOST)
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", DEFAULT_PORT)), help="port (default %d)" % DEFAULT_PORT)
    ap.add_argument("--lan", action="store_true", help="listen on all network interfaces so phones on the same Wi-Fi can open the site")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser automatically")
    ap.add_argument("--dev", action="store_true", help="restart automatically when this file is saved")
    ap.add_argument("--export", metavar="DIR", help="write a static copy of the site into DIR and exit")
    ap.add_argument("--check", action="store_true", help="build the page, report missing assets and exit")
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):                      # Turkish characters on old Windows consoles
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass
    if args.check:
        return 1 if check() else 0
    if args.export:
        export(args.export)
        return 0
    if args.dev and not args.child:
        serve_with_reload(argv)
        return 0
    host = args.host or ("0.0.0.0" if args.lan else DEFAULT_HOST)
    serve(host, args.port, open_browser=not args.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
