# Allwyn Arena matches calendar

A calendar feed you can subscribe to, listing every match played at Allwyn Arena (Agia Sophia, Nea Filadelfeia, Athens). The feed updates itself.

- **Source:** FotMob's public team feeds for AEK Athens, Greece and Greece (W), filtered to matches whose venue is Allwyn Arena (or its earlier names). An AEK home game with no venue listed yet appears as *(venue TBC)*.
- **Refresh:** a GitHub Action runs `build_calendar.py` every hour and commits `allwyn-arena.ics` when something changes.
- **Scores:** once a match has a score, it appears in the title and as "Final score" and "Winner" lines in the notes.
- **Reminders:** each match has an alert 24, 6 and 4 hours before kick-off.

To subscribe in Apple Calendar, choose File → New Calendar Subscription and paste the feed URL.
