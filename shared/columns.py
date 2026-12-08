"""The column indices of a playlist table. The desk builds the tables; the
evening reads the play, title and regen cells of the ones it is handed.
"""

# Table column indices  (▶ is left of Title)
COL_DANCE = 0
COL_HEAT = 1
COL_PLAY = 2   # ← left of title
COL_ARTIST = 3 # artist tag, sits LEFT of Title and shares its width (like the library)
COL_TITLE = 4
COL_BPM = 5
COL_LEN = 6    # ⏱ track duration
COL_POP = 7
COL_CLASS = 8
COL_RATING = 9 # ★ stars, added later: saved ticks are shifted (migrate_column_settings)
COL_CUSTOM = 10 # the free Custom field (planner.music.custom_field), added after ★
COL_FILE = 11  # the cleaned-up file name, now that Title shows the title tag
COL_ALBUM = 12 # the ID3 album tag
COL_COMMENT = 13 # the COMM text as the file has it ('vocal AS')
COL_PLAYS = 14  # 🔁 how often the title played in the last 24 h, any list
COL_KIDS = 15  # 🧒 fine for kids or not, by the lyrics analysis or the operator
COL_REGEN = 16 # stays last: a deck's header rows span every column left of it
N_COLS = 17
