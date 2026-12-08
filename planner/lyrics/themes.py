"""📝 The themes a transcript is counted for, as keyword lists per language.

A zero-shot classifier scored every track of the spike "explicit" (0.58-0.95)
and told only "love" apart, so a theme is a count of keyword hits instead,
stored per track; a theme counts as present at THEME_MIN_HITS. A word ending
in * matches every word that starts with it (inflected forms), the others
match as whole words; a phrase matches as written.
"""

# Two hits, not one: one "snow" or one "Nacht" is any winter song.
THEME_MIN_HITS = 2


THEMES: dict[str, dict[str, tuple[str, ...]]] = {
    "christmas": {
        "en": ("christmas", "xmas", "santa", "jingle", "sleigh", "reindeer", "mistletoe",
               "snowman", "silent night", "holy night", "noel", "jesus christ is born",
               "merry", "rudolph", "december"),
        "de": ("weihnacht*", "christkind*", "nikolaus", "heilige nacht", "stille nacht",
               "tannenbaum", "lametta", "schlitten", "rentier*", "advent*", "glöckchen",
               "christbaum", "bescherung", "fröhliche weihnacht"),
        "es": ("navid*", "nochebuena", "villancico*", "belén", "reyes magos", "papá noel",
               "santa claus", "campanas de belén", "feliz navidad", "pesebre"),
        "ru": ("рождеств*", "новый год", "новогод*", "ёлк*", "елк*", "дед мороз*",
               "снегурочк*", "колядк*", "сочельник*"),
    },
    "love": {
        "en": ("love*", "lover*", "kiss*", "heart*", "darling", "baby", "honey",
               "romance", "forever"),
        "de": ("liebe*", "lieb", "küss*", "kuss", "herz*", "schatz", "zärtlich*",
               "verliebt*", "für immer"),
        "es": ("amor*", "beso*", "besar*", "corazón*", "quiero", "te amo", "cariño",
               "enamor*", "mi vida"),
        "ru": ("любл*", "любов*", "люби*", "поцелу*", "сердц*", "сердеч*", "милый",
               "милая", "навсегда"),
    },
    "alcohol_drugs": {
        "en": ("drunk*", "beer*", "whiskey", "whisky", "vodka", "tequila", "wine",
               "booze", "shots", "high", "weed", "cocaine", "drug*", "liquor"),
        "de": ("betrunken*", "besoffen*", "bier*", "schnaps*", "wodka", "wein", "sekt",
               "saufen", "rausch", "drogen", "kokain", "prost"),
        "es": ("borrach*", "cerveza*", "tequila", "ron", "vino", "trago*", "copa*",
               "droga*", "cocaína", "fumar", "marihuana", "emborrach*"),
        "ru": ("пьян*", "водк*", "пив*", "вин*", "наркот*", "кокаин*", "бухат*",
               "выпьем", "выпить"),
    },
    "violence": {
        "en": ("kill*", "gun*", "shoot*", "murder*", "blood*", "dead", "die", "knife",
               "fight*", "bullet*", "war"),
        "de": ("töte*", "mord*", "blut*", "waffe*", "schieß*", "messer", "krieg*",
               "kampf", "tot"),
        "es": ("matar*", "mato", "muerte", "sangre", "pistola*", "bala*", "cuchillo",
               "guerra", "asesin*", "disparo*"),
        "ru": ("убить", "убью", "убил*", "кров*", "пистолет*", "пул*", "нож", "войн*",
               "смерт*"),
    },
    "sexual": {
        "en": ("sex*", "naked", "nude", "bed", "body", "booty", "strip*", "horny",
               "sexy"),
        "de": ("sex*", "nackt*", "bett", "körper", "geil*", "erotik*"),
        "es": ("sexo", "sexy", "desnud*", "cama", "cuerpo", "perreo", "caliente"),
        "ru": ("секс*", "голая", "голый", "постел*", "тело", "страст*"),
    },
}
