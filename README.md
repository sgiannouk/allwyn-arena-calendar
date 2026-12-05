# Allwyn Arena matches calendar

A calendar feed you can subscribe to, listing every match played at Allwyn Arena (Agia Sophia, Nea Filadelfeia, Athens). The feed updates itself.

- **Source:** FotMob's public team feeds for AEK Athens, Greece and Greece (W), filtered to matches whose venue is Allwyn Arena (or its earlier names). An AEK home game with no venue listed yet appears as *(venue TBC)*.
- **Refresh:** a GitHub Action runs `build_calendar.py` every 6 hours and commits `allwyn-arena.ics` when something changes.
- **Reminders:** each match has an alert 24 hours and 4 hours before kick-off.

To subscribe in Apple Calendar, choose File → New Calendar Subscription and paste the feed URL.
