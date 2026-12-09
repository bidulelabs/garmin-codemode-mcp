NEVER_WRITE = "N'écris rien dans Garmin."

QUESTIONS = {
    "volume": (
        "Avec Garmin, donne mon volume de course à pied (types running et trail_running) par semaine du lundi au "
        "dimanche, sur les 12 dernières semaines complètes : nombre de sorties, km, D+ et heures. "
        f"Réponds par un tableau, rien d'autre. {NEVER_WRITE}"
    ),
    "recovery": (
        "Avec Garmin, sur les 28 dernières nuits : moyenne par semaine de la VFC nocturne, des heures de sommeil et "
        "du score de sommeil, puis la liste des nuits où la VFC nocturne est sous 60 ms. "
        f"Réponds par un tableau et une liste, rien d'autre. {NEVER_WRITE}"
    ),
    "laps": (
        "Avec Garmin, pour chaque sortie de course à pied des 14 derniers jours qui contient du fractionné, donne les "
        "répétitions de travail : durée, allure en min/km, FC moyenne. "
        f"Réponds par un tableau par séance, rien d'autre. {NEVER_WRITE}"
    ),
    "drift": (
        "Avec Garmin, prends ma sortie de course à pied (types running et trail_running) la plus longue en distance "
        "sur les 8 dernières semaines. Donne sa date, sa distance en km et sa durée, puis sa dérive cardiaque : "
        "rapport vitesse (m/min) sur FC (bpm) de la première moitié et de la seconde moitié de la sortie (coupée "
        f"par temps écoulé), et la variation en %. Réponds par un tableau, rien d'autre. {NEVER_WRITE}"
    ),
}
SHARED_QUESTIONS = ("volume", "recovery", "laps")
