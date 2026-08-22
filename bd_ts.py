import sqlite3
import pandas as pd
import os 
import re

db_path='taylor_swift_sql.db' 
excel_path='ts_discography.xlsx' 

# Remover o ficheiro DB para garantir uma execução limpa
if os.path.exists(db_path):
    os.remove(db_path)

conn = sqlite3.connect(db_path) 
cursor = conn.cursor()

cursor.executescript("""
-- Tabela ALBUM: album_id, album_title, album_url, category
CREATE TABLE Album(
    album_id INTEGER PRIMARY KEY AUTOINCREMENT,
    album_title TEXT NOT NULL UNIQUE,
    album_url TEXT,
    category TEXT
);

-- Tabela SONG: song_id, song_title, song_url, song_release_date, song_page_views, song_lyrics
CREATE TABLE IF NOT EXISTS Song (
    song_id INTEGER PRIMARY KEY AUTOINCREMENT,
    song_title TEXT NOT NULL,
    song_url TEXT,
    song_release_date STRING,
    song_page_views INTEGER,
    song_lyrics TEXT,
    UNIQUE (song_title) -- Assumindo que títulos de músicas são únicos globalmente, ou se não, que a combinação (song_title, album_id) era a chave. Para simplificar o ID, mantemos song_title como quase-chave.
);

-- Tabela PEOPLE: person_id, name
CREATE TABLE IF NOT EXISTS People (
    person_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

-- Tabela PARTICIPATION: song_id, person_id, role
CREATE TABLE IF NOT EXISTS Participation (
    song_id INTEGER NOT NULL,
    person_id INTEGER NOT NULL,
    role TEXT NOT NULL, 
    PRIMARY KEY (song_id, person_id, role),
    FOREIGN KEY (song_id) REFERENCES Song(song_id),
    FOREIGN KEY (person_id) REFERENCES People(person_id)
);

-- Tabela TAGS: song_id, tag
CREATE TABLE IF NOT EXISTS Tags (
    song_id INTEGER NOT NULL,
    tag TEXT NOT NULL,
    PRIMARY KEY (song_id, tag),
    FOREIGN KEY (song_id) REFERENCES Song(song_id)
);

-- Tabela CONTAINS: album_id, song_id, album_track_number
CREATE TABLE IF NOT EXISTS Contains(
    song_id INTEGER NOT NULL,
    album_id INTEGER NOT NULL,
    album_track_number INTEGER NOT NULL,
    PRIMARY KEY (song_id, album_id),
    FOREIGN KEY(song_id) REFERENCES Song(song_id),
    FOREIGN KEY(album_id) REFERENCES Album (album_id)
);
""")
conn.commit()

# --- INÍCIO DO POVOAMENTO DE DADOS (ÁLBUNS, MÚSICAS, PESSOAS, PARTICIPAÇÃO) ---
df = pd.read_excel(excel_path, sheet_name="ts_discography")

# Povoar Album 
albums=df[['album_title','album_url','category']].drop_duplicates()
album_id_map={}
for _, row in albums.iterrows():
    cursor.execute("""
                    INSERT OR IGNORE INTO Album(album_title,album_url,category)
                    VALUES (?,?,?)
                    """, (row['album_title'],row['album_url'],row['category']))
    cursor.execute("SELECT album_id FROM Album WHERE album_title=?", (row['album_title'],))
    result = cursor.fetchone()
    if result:
        album_id_map[row['album_title']] = result[0] #armazenar ids dos albuns
conn.commit()

# Povoar Song
songs_data=df[['song_title','song_url','song_release_date','song_page_views','song_lyrics']].drop_duplicates(subset=['song_title']).copy()
songs_data['song_url'] = songs_data['song_url'].fillna('').astype(str).replace(['nan', 'NaT'], '')
songs_data['song_release_date'] = songs_data['song_release_date'].fillna('').astype(str).replace(['nan', 'NaT'], '')
songs_data['song_lyrics'] = (songs_data['song_lyrics']
                         .astype(str)
                         .str.replace('[', '', regex=False)
                         .str.replace(']', '', regex=False)
                         .str.replace(',', '\n', regex=False)
                         .str.replace('"',''))

song_id_map = {}
# Usamos a relação (song_title) para mapear o song_id,
# mas se houver músicas com o mesmo nome em álbuns diferentes, apenas uma será inserida.
for _,row in songs_data.iterrows():
    cursor.execute("""
                 INSERT OR IGNORE INTO Song(song_title,song_url,song_release_date,song_page_views,song_lyrics)
                    Values(?,?,?,?,?)
                    """,(row['song_title'],row['song_url'],row['song_release_date'],row['song_page_views'],row['song_lyrics']))
    cursor.execute("SELECT song_id FROM Song WHERE song_title=?", (row['song_title'],))
    result = cursor.fetchone()
    if result:
        song_id_map[row['song_title']] = result[0]#mapeamento dos ids das musicas
conn.commit()

# Povoar People e Participation
everyone=set()
people_cols=['song_artists','song_writers','song_producers']
for col in people_cols:
    for person in df[col].dropna():
        if isinstance(person,str):
            clean=person.replace('[', '').replace(']', '').replace('(', '').replace(')', '').replace("'",'')#limpar as strings
            for x in re.split(r',\s*', clean):
                if x.strip():
                    everyone.add(x.strip())
                
people_id_map={}
for person_name in everyone:
    cursor.execute("""
                     INSERT OR IGNORE INTO People(name)
                    Values(?)
                    """,(person_name,))
    cursor.execute("SELECT person_id FROM People WHERE name=?",(person_name,))
    result = cursor.fetchone()
    if result:
        people_id_map[person_name]=result[0]
conn.commit()

for _, row in df.iterrows():
    song_title = row['song_title']
    album_title = row['album_title']
    album_id = album_id_map.get(album_title)
    song_id = song_id_map.get(song_title)
    
    if song_id is None:
        continue
        
    def process_people(people_str, role): #função para povoamento das colunas para people
        if pd.notna(people_str):
            if isinstance(people_str, str):
                clean = people_str.replace('[', '').replace(']', '').replace('(', '').replace(')', '').replace("'", '')
                for person in re.split(r',\s*', clean):
                    person_name = person.strip()
                    if person_name in people_id_map:
                        person_id = people_id_map[person_name]
                        cursor.execute("""
                            INSERT OR IGNORE INTO Participation(song_id, person_id, role)
                            VALUES (?, ?, ?)
                        """, (song_id, person_id, role))
    
    process_people(row['song_artists'], 'artist')
    process_people(row['song_writers'], 'writer')
    process_people(row['song_producers'], 'producer')
    
conn.commit()

#povoamento de tags
for _, row in df.iterrows():
    song_title = row['song_title']
    song_id = song_id_map.get(song_title) 
    if song_id is None:
        continue
    if pd.notna(row['song_tags']) and isinstance(row['song_tags'], str):
        clean = row['song_tags'].replace('[', '').replace(']', '').replace("'", '')
        for tag_name in re.split(r',\s*', clean):
            tag_name = tag_name.strip()
            if tag_name: # Garante que não insere tags vazias
                 cursor.execute("""
                     INSERT OR IGNORE INTO Tags(song_id, tag)
                     VALUES (?, ?)
                 """, (song_id, tag_name))
conn.commit()
# Povoar Contains
for _, row in df.iterrows():
    song_title = row['song_title']
    album_title = row['album_title']
    track_number = row['album_track_number']

    album_id = album_id_map.get(album_title)
    song_id = song_id_map.get(song_title) 

    if song_id is not None and album_id is not None:
        cursor.execute("""
            INSERT OR IGNORE INTO Contains(song_id, album_id, album_track_number)
            VALUES (?, ?, ?)
        """, (song_id, album_id, track_number))
        
conn.commit()
conn.close()