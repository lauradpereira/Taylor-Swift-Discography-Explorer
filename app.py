import warnings
warnings.filterwarnings('ignore', category=FutureWarning)
from flask import abort, render_template, Flask, request
import logging
import db
app = Flask(__name__)


logging.basicConfig(level=logging.INFO)

# --- Rotas Principais ---

# Página Inicial
@app.route('/')
def index():
    """
    Exibe estatísticas gerais do banco de dados de música.
    """
    stats = db.execute('''
    SELECT
      (SELECT COUNT(*) FROM Song) AS n_songs,
      (SELECT COUNT(*) FROM Album) AS n_albums,
      (SELECT COUNT(*) FROM People) AS n_people,
      (SELECT COUNT(*) FROM Participation) AS n_participations
    ''').fetchone()
    logging.info(stats)
    return render_template('index.html', stats=stats)

# --- Rotas para Músicas (Songs) ---

@app.route('/songs/')
def list_songs(): # NOME MANTIDO
    """
    Lista todas as músicas, ordenadas pelo título.
    """
    songs = db.execute(
      '''
      SELECT song_id, song_title, song_release_date, song_page_views
      FROM Song
      ORDER BY song_title
      ''').fetchall()
    return render_template('song-list.html', songs=songs)


@app.route('/songs/<int:id>/')
def get_song(id):
    """
    Exibe detalhes de uma música específica (por id).
    """
    # 1. Busca da Song
    song = db.execute(
      '''
      SELECT song_id, song_title, song_url, song_release_date, song_page_views, song_lyrics
      FROM Song
      WHERE song_id = ?
      ''', [id]).fetchone()

    if song is None:
        abort(404, f'Song id {id} does not exist.')

    # 2. Procura do Álbum 
    album = db.execute(
      '''
      SELECT A.album_id, A.album_title, C.album_track_number
      FROM Album A JOIN Contains C ON (A.album_id = C.album_id)
      WHERE C.song_id = ?
      ''', [id]).fetchone()

    # 3. Pessoas envolvidas e o role
    people = db.execute(
      '''
      SELECT P.person_id, P.name, PA.role
      FROM People P JOIN Participation PA ON (P.person_id = PA.person_id)
      WHERE PA.song_id = ?
      ORDER BY PA.role, P.name
      ''', [id]).fetchall() 

    # 4. Tags da música 
    tags = db.execute(
      '''
      SELECT tag
      FROM Tags
      WHERE song_id = ?
      ORDER BY tag
      ''', [id]).fetchall()

    return render_template('song.html', 
                          song=song, album=album, people=people, tags=tags)

@app.route('/songs/search')
def search_song(): 
    expr = request.args.get("expr", "").lower()
    search_term = f"%{expr}%"
    songs = db.execute(
      ''' 
      SELECT song_id, song_title
      FROM Song 
      WHERE LOWER(song_title) LIKE ?
      ''', [search_term]).fetchall()
    return render_template('song-search.html',
                           search_expr=expr, songs=songs)



# --- Rotas para Álbuns (Albums) ---

@app.route('/albums/')
def list_albums(): 
    """
    Lista todos os álbuns.
    """
    albums = db.execute('''
      SELECT album_id, album_title, category 
      FROM Album
      ORDER BY album_title
    ''').fetchall()
    return render_template('album-list.html', albums=albums)

@app.route('/albums/search')
def search_album():
    expr = request.args.get("expr", "").lower()
    search_term = f"%{expr}%"

    albums = db.execute(
        '''
        SELECT 
        a.album_id,
        a.album_title,
        a.category,
        COUNT(C.song_id) AS total_songs
        FROM Album a
        LEFT JOIN Contains C ON a.album_id = C.album_id
        WHERE LOWER(a.album_title) LIKE ?
        GROUP BY a.album_id, a.album_title, a.category
        ORDER BY a.album_title
        ''',
        [search_term]
    ).fetchall()

    return render_template("album-search.html",
                           search_expr=expr,
                           albums=albums)



@app.route('/albums/<int:id>/')
def view_songs_by_album(id): # NOME MANTIDO
    """
    Exibe detalhes de um álbum e as músicas que ele contém.
    """
    album = db.execute(
      '''
      SELECT album_id, album_title, album_url, category
      FROM Album 
      WHERE album_id = ?
      ''', [id]).fetchone()

    if album is None:
        abort(404, f'Album id {id} does not exist.')
    songs = db.execute(
      '''
      SELECT S.song_id, S.song_title, C.album_track_number
      FROM Song S JOIN Contains C ON (S.song_id = C.song_id)
      WHERE C.album_id = ?
      ORDER BY C.album_track_number
      ''', [id]).fetchall()

    return render_template('album.html', 
                           album=album, songs=songs)

# --- Rotas para Pessoas (People) ---

@app.route('/people/')
def list_people(): 
    people = db.execute('''
      SELECT person_id, name AS Name
      FROM People
      ORDER BY name
    ''').fetchall()
    return render_template('people-list.html', people=people)

@app.route('/people/search')
def search_people():
    search_expr = request.args.get("expr", "").lower()

    people = db.execute("""
        SELECT person_id, name
        FROM people
        WHERE name LIKE ?
        ORDER BY name
    """, [f"%{search_expr}%"]).fetchall()

    return render_template(
        "people-search.html",
        people=people,
        search_expr=search_expr
    )


@app.route('/people/<int:id>/')
def view_songs_by_people(id): 
    """
    Exibe detalhes de uma pessoa e as músicas em que participou.
    """
    person = db.execute(
    '''
    SELECT person_id, name
    FROM PEOPLE
    WHERE person_id = ?
    ''', [id]).fetchone()

    if person is None:
        abort(404, f'Person id {id} does not exist.')
    songs = db.execute(
      '''
      SELECT S.song_id, S.song_title, PA.role
      FROM Song S JOIN Participation PA ON (S.song_id = PA.song_id)
      WHERE PA.person_id = ?
      ORDER BY S.song_title
      ''', [id]).fetchall()

    return render_template('people.html', 
                           person=person, songs=songs)

def format_large_number(number):
    """Formata números grandes com separador de milhar (ponto) e remove zeros decimais."""
    if number is None:
        return 'N/A'
    # Esta formatação ({:,.0f}) remove as casas decimais e adiciona separador de milhar.
    return "{:,.0f}".format(number).replace(",", ".")

@app.route('/queries/')
def queries():    
    queries_list = [
        {
            'title': '1. Músicas ordenadas pela data de lançamento',
            'sql': """
            SELECT * FROM song
ORDER BY song_release_date;
            """,
            'description': 'Seleciona todas as músicas e ordena por data de lançamento.',
            'is_list': True,
            'headers': ['ID', 'Título', 'URL', 'Data Lançamento', 'Visualizações'],
            'columns': ['song_id', 'song_title', 'song_url', 'song_release_date', 'song_page_views'], 
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
            'format_map': {'song_page_views': format_large_number},
        },
        {
            'title': '2. Músicas que não pertecem a um álbum',
            'sql': """
            SELECT s.song_id, s.song_title, s.song_url
FROM song s
LEFT JOIN contains c ON s.song_id = c.song_id
WHERE c.album_id IS NULL;
            """,
            'description': 'Lista as músicas que não estão associadas a nenhum álbum.',
            'is_list': True,
            'headers': ['ID', 'Título', 'URL Genius'],
            'columns': ['song_id', 'song_title', 'song_url'],
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
        },
        {
            'title': '3. Músicas em que o Ed Sheeran colaborou',
            'sql': """
            SELECT DISTINCT s.song_id, s.song_title, s.song_page_views 
FROM song s 
NATURAL JOIN participation pa 
NATURAL JOIN people pe 
WHERE pe.name = 'Ed Sheeran' 
ORDER BY s.song_page_views DESC; 
            """,
            'description': 'Orderna por nº de visualizações músicas em que Ed Sheeran participou.',
            'is_list': True,
            'headers': ['ID', 'Título', 'Visualizações'],
            'columns': ['song_id', 'song_title', 'song_page_views'],
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
        },
        {
            'title': '4. Músicas do álbum "THE TORTURED POETS DEPARTMENT: THE ANTHOLOGY"',
            'sql': """
            SELECT s.song_id, s.song_title, c.album_track_number, s.song_url 
FROM song s
JOIN contains c ON s.song_id = c.song_id
JOIN album a ON c.album_id = a.album_id 
WHERE a.album_title LIKE 'THE TORTURED POETS DEPARTMENT: THE ANTHOLOGY';
            """,
            'description': 'Lista o título, número da faixa e URL das músicas que pertencem ao álbum especificado.',
            'is_list': True,
            'headers': ['Título', 'Faixa Nº', 'URL Genius'],
            'columns': ['song_title', 'album_track_number', 'song_url'],
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
        },
        {
            'title': '5. Contagem de músicas por álbum ',
            'sql': """
            SELECT a.album_id, a.album_title, COUNT(c.song_id) AS Total_Songs 
FROM album a
LEFT JOIN contains c ON a.album_id = c.album_id 
GROUP BY a.album_id 
ORDER BY Total_Songs DESC;
            """,
            'description': 'Conta o número total de músicas em cada álbum e ordena por ordem decrescente.',
            'is_list': True,
            'headers': ['ID', 'Álbum', 'Total de Músicas'],
            'columns': ['album_id', 'album_title', 'Total_Songs'],
            'link_type': 'Album',
            'link_col': 'album_title',
            'id_col': 'album_id',
        },
        {
            'title': '6. Top 10 músicas mais vistas',
            'sql': """
            SELECT s.song_id, s.song_title, a.album_id, a.album_title, s.song_page_views 
FROM song s
JOIN contains c ON s.song_id = c.song_id
JOIN album a ON c.album_id = a.album_id 
ORDER BY s.song_page_views DESC 
LIMIT 10;
            """,
            'description': 'Lista as 10 músicas com o maior número de visualizações, indicando a qual álbum pertencem.',
            'is_list': True,
            'headers': ['ID', 'Título da Música', 'Álbum', 'Visualizações'],
            # Colunas de IDs necessárias para link_map (Q3 original)
            'columns': ['song_id', 'song_title', 'album_title', 'song_page_views'],
            'format_map': {'song_page_views': format_large_number},
            'link_type': 'Multiple', 
            'link_map': {
                'song_title': {'route': 'get_song', 'id_col': 'song_id'},
                'album_title': {'route': 'view_songs_by_album', 'id_col': 'album_id'},
            },
        },
        {
            'title': '7. Top 15 pessoas que mais colaboraram na discografia',
            'sql':"""
            SELECT pe.person_id, pe.name, COUNT(pa.role) AS Num_Colaboracoes
FROM people pe
JOIN participation pa ON pe.person_id = pa.person_id
WHERE pe.name <> 'Taylor Swift'
GROUP BY pe.person_id
ORDER BY Num_Colaboracoes DESC
LIMIT 15;
            """,
            'description':'Indica as 10 pessoas que mais colaboraram nesta discografia, excluindo a própria Taylor Swift.',
            'is_list':True,
            'headers':['Nome do colaborador','Nº de colaborações'],
            'columns': ['name', 'Num_Colaboracoes'],
            'link_type':'People',
            'link_col':'name',
            'id_col':'person_id',
        },
        {
            'title': '8. Contagem de participantes por música',
            'sql': """
            SELECT s.song_id, s.song_title, COUNT(DISTINCT p.person_id) AS num
FROM song s 
JOIN participation p ON s.song_id = p.song_id 
GROUP BY s.song_id
ORDER BY num DESC;
            """,
            'description': 'Conta o número de pessoas diferentes (escritores, produtores, artistas) que participaram em cada música.',
            'is_list': True,
            'headers': ['ID', 'Título da Música', 'Nº Colaboradores'],
            'columns': ['song_id', 'song_title', 'num'], 
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
        },
        {
            'title': "9. Musicas, lyrics e album correspondente em que as palavras 'baby' e 'love' estão incluídas nas lyrics",
            'sql': """
            SELECT s.song_id, s.song_title, a.album_title, s.song_lyrics
FROM song s
NATURAL JOIN contains
NATURAL JOIN album a
WHERE s.song_lyrics LIKE '%baby%' AND s.song_lyrics LIKE '%love%'
ORDER BY a.album_title;
            """,
            'description': "Mostrar o id, título e as lyrics de músicas que tenham as palavras 'baby' e love' nas suas lyrics, e o seu élbum correspondente.",
            'is_list': True,
            'headers': ['ID', 'Título da Música', 'Album', 'Lyrics'],
            # Adicionado song_id nas colunas (Correção do erro anterior)
            'columns': ['song_id', 'song_title', 'album_title', 'song_lyrics'], 
            'link_type': 'Song',
            'link_col': 'song_title',
            'id_col': 'song_id',
        },
        {
            'title': '10. Média de Músicas por álbum com 15 ou mais faixas',
            'sql': """
            WITH num_musicas AS (
  SELECT album_id, COUNT(song_id) AS num 
  FROM contains 
  GROUP BY album_id 
  HAVING num >= 15
) 
SELECT AVG(num) AS Media FROM num_musicas;
""",
            'description': 'Calcula a média de músicas por álbum, considerando apenas aqueles com 15 ou mais faixas.',
            'is_list': False, # Resultado único
            'headers': ['Media'],
            'columns': ['Media'],
            'format_map': {'Media': lambda x: str(f"{x:g}").replace(".", ",") if x is not None else 'N/A'}
        },
        {
            'title': '11. Produtores envolvidos em musicas de albuns da categoria 1989 com mais de 1M de visualizações',
            'sql': """
            SELECT p.person_id, p.name
FROM people p
NATURAL JOIN participation par
NATURAL JOIN song s
NATURAL JOIN album a
WHERE par.role = 'producer' AND
s.song_page_views > '1000000' AND
a.category LIKE '%1989%'
GROUP BY p.name;
            """,
            'description': "Encontrar os produtores de músicas dos albuns da categoria '1989' com mais de 1M de visualizações.",
            'is_list': True,
            'headers': ['ID', 'Nome'],
            'columns': ['person_id', 'name'], 
            'link_type': 'People',
            'link_col': 'name',
            'id_col': 'person_id',
        },
        {
            'title': '12. Participações da Taylor Swift em músicas de outros artistas',
            'sql': """
            SELECT pa.role, COUNT(pa.role) AS num  
FROM people pe  
natural join participation pa 
JOIN song s ON pa.song_id = s.song_id  
JOIN contains c ON s.song_id = c.song_id  
JOIN album a ON c.album_id = a.album_id  
WHERE a.category = 'Other Artist Songs'  
AND pe.name = 'Taylor Swift'  
GROUP BY pa.role  
ORDER BY num DESC 
            """,
            'description': 'Saber o número de participações (em cada role) da Taylor Swift em musicas de outros artistas.',
            'is_list': True, 
            'headers': ['Role', 'Número'],
            'columns': ['role', 'num'], 
            'link_type': None,
        },
        {
            'title': '13. Álbum com maior média de visualizações por música',
            'sql': """
            WITH num_visualizacoes AS (
  SELECT a.album_id, a.album_title, 
  SUM(s.song_page_views) AS Total_Views, 
  COUNT(s.song_id) AS Total_Songs 
  FROM album a 
  JOIN contains c ON a.album_id = c.album_id
  JOIN song s ON c.song_id = s.song_id
  WHERE s.song_page_views IS NOT null AND S.song_page_views > 0
  GROUP BY a.album_id
  
) 
SELECT album_id, album_title, 
Total_Views / Total_Songs AS Media_Visualizacoes_Por_Musica 
FROM num_visualizacoes
ORDER BY Media_Visualizacoes_Por_Musica DESC 
LIMIT 1;
            """,
            'description': 'Identifica o álbum cuja média de visualizações por música é a mais alta.',
            'is_list': False,
            'headers': ['ID', 'Álbum', 'Média de Visualizações'],
            'columns': ['album_id', 'album_title', 'Media_Visualizacoes_Por_Musica'], 
            'link_type': 'Album',
            'link_col': 'album_title',
            'id_col': 'album_id',
            'format_map': {'Media_Visualizacoes_Por_Musica': format_large_number},
        },
        {
            'title': '14. Tags mais usadas em cada álbum',
            'sql': """
            WITH ContagemTags AS (  
SELECT a.album_id, a.album_title, COUNT(t.tag) AS num_tag, t.tag  
FROM album a  
JOIN contains c ON a.album_id = c.album_id  
JOIN tags t ON c.song_id = t.song_id  
GROUP BY a.album_id, a.album_title, t.tag  
),  
MaxContagem AS (  
SELECT album_id, MAX(num_tag) AS maximo  
FROM ContagemTags  
GROUP BY album_id  
)  
SELECT ct.album_id, ct.album_title, ct.tag AS Tags_Mais_Usadas, ct.num_tag  
FROM ContagemTags ct 
JOIN MaxContagem mc ON ct.album_id = mc.album_id  
WHERE ct.num_tag = mc.maximo and ct.num_tag > 5  
ORDER BY ct.num_tag DESC; 
            """,
            'description': 'Descobrir as tags mais usadas em cada álbum com no minimo 6 utilizações.',
            'is_list': True,
            'headers': ['ID', 'Álbum', 'Tag', 'Número'],
            'columns': ['album_id', 'album_title', 'Tags_mais_usadas', 'num_tag'], 
            'link_type': 'Album',
            'link_col': 'album_title',
            'id_col': 'album_id',
        },
    ]

    results = []
    for q in queries_list:
        try:
            # Executa a query
            res = db.execute(q['sql']).fetchall()

            if q['is_list']:
                q['result'] = res if res else []
            else:
                q['result'] = res[0] if res else {col: None for col in q['columns']}

        except Exception as e:
            q['error'] = str(e)
            q['result'] = None

        results.append(q)

    return render_template('queries.html', queries=results)