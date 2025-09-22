import psycopg2
from psycopg2 import extras
from config import DB_CONFIG

def get_db_connection():
    """
    Establece y devuelve una conexión a la base de datos PostgreSQL.
    Maneja la configuración de la conexión importada desde config.py.
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("Conexión a la base de datos exitosa.")
        return conn
    except psycopg2.Error as e:
        raise RuntimeError(f"No se pudo conectar a la BD: {e}")

    
def create_tables(conn):
    """
    Crea las tablas Player, Match, Champion y MatchParticipation si no existen.
    Utiliza un solo script SQL para crear todas las tablas, lo que es eficiente.
    """
    create_tables_sql = """
    -- Tabla para jugadores
    CREATE TABLE IF NOT EXISTS player (
        puuid VARCHAR(78) PRIMARY KEY,
        summoner_name VARCHAR(80) NOT NULL
    );
    
    -- Tabla para partidas
    CREATE TABLE IF NOT EXISTS match (
        match_id VARCHAR(50) PRIMARY KEY,
        duration_seconds INTEGER NOT NULL,
        game_mode VARCHAR(50) NOT NULL,
        patch_version VARCHAR(50) NOT NULL           
    );
    
    -- Tabla para campeones
    CREATE TABLE IF NOT EXISTS champion (
        champion_id INTEGER PRIMARY KEY,
        champion_name VARCHAR(50) NOT NULL
    );
    
    -- Tabla puente para la participación en partidas
    CREATE TABLE IF NOT EXISTS match_participation (
        participation_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        match_id VARCHAR(50) NOT NULL REFERENCES match(match_id) ON DELETE CASCADE,
        puuid VARCHAR(78) NOT NULL REFERENCES player(puuid) ON DELETE CASCADE,
        champion_id INTEGER    NOT NULL REFERENCES champion(champion_id),
        kills INTEGER NOT NULL,
        deaths INTEGER NOT NULL,
        assists INTEGER NOT NULL,
        lane VARCHAR(20) NOT NULL,
        win BOOLEAN NOT NULL,
        UNIQUE (match_id, puuid)
    );
    
    CREATE INDEX IF NOT EXISTS idx_mp_puuid ON match_participation(puuid);
    """
    
    try:
        with conn.cursor() as cur:
            cur.execute(create_tables_sql)
        conn.commit()
        print("Tablas creadas o ya existentes.")
    except psycopg2.Error as e:
        print(f"Error al crear tablas {e}")
        conn.rollback()

def begin_tx(conn):
    """
    Desactiva autocommit para iniciar una transacción explícita.
    """
    if getattr(conn, "autocommit", True):
        conn.autocommit = False
        
def commit_tx(conn):
    """
    Confirma y vuelve a activar autocommit
    """
    conn.commit()
    conn.autocommit = True
    
def rollback_tx(conn):
    """
    Revierte y vuelve a activar autocommit
    """
    conn.rollback()
    conn.autocommit = True
    
def upsert_match(conn, rows):
    """
    Inserta o actualiza partidas (match).
    Args:
        conn: Objeto de conexión a la base de datos.
        rows: Lista de diccionarios a insertar.
    Clave: match_id\n
    Actualiza: duración, modo de juego, versión del parche.
    """
    if not rows:
        return
    
    query = """
    INSERT INTO match (match_id, duration_seconds, game_mode, patch_version)
    VALUES %s
    ON CONFLICT (match_id) DO UPDATE
        SET duration_seconds = EXCLUDED.duration_seconds,
            game_mode = EXCLUDED.game_mode,
            patch_version = EXCLUDED.patch_version
    """
    
    data = [
        (r["match_id"], r["duration_seconds"], r["game_mode"], r["patch_version"])
        for r in rows
    ]
    
    with conn.cursor() as cur:
        extras.execute_values(cur, query, data)
        
def upsert_players(conn, rows):
    """
    Inserta o actualiza jugadores (player).
    Args:
        conn: Objeto de conexión a la base de datos.
        rows: Lista de diccionarios a insertar.
    Clave: puuid\n
    Actualiza: summoner_name (por si cambió el Riot ID).
    """
    
    if not rows:
        return
    
    query = """
    INSERT INTO player (puuid, summoner_name)
    VALUES %s
    ON CONFLICT (puuid) DO UPDATE
        SET summoner_name = EXCLUDED.summoner_name 
    """
    
    data = [(r["puuid"], r["summoner_name"]) for r in rows]
    
    with conn.cursor() as cur:
        extras.execute_values(cur, query, data)
        
def upsert_champions(conn, rows):
    """
    Inserta o actualiza campeones (champion).
    
    Args:
        conn: Objeto de conexión a la base de datos.
        rows: Lista de diccionarios a insertar.
    
    Clave: champion_id\n
    Actualiza: champion_name (por si el nombre cambia/formato).
    """
    
    if not rows:
        return
    
    query = """
    INSERT INTO champion (champion_id, champion_name)
    VALUES %s
    ON CONFLICT (champion_id) DO UPDATE
        SET champion_name = EXCLUDED.champion_name
    """
    
    data = [(r["champion_id"], r["champion_name"]) for r in rows]
    
    with conn.cursor() as cur:
        extras.execute_values(cur, query, data)
    
def upsert_participations(conn, rows):
    """
    Inserta o actualiza participaciones (match_participation)
    
    Args:
        conn: Objeto de conexión a la base de datos.
        rows: Lista de diccionarios a insertar.
        
    Clave compuesta: (match_id, puuid)
    Actualiza: stats y metadatos de la participación.
    """
    
    if not rows:
        return
    
    query = """
    INSERT INTO match_participation (match_id, puuid, champion_id, kills, deaths, assists, lane, win)
    VALUES %s 
    ON CONFLICT (match_id, puuid) DO UPDATE
        SET champion_id = EXCLUDED.champion_id,
            kills = EXCLUDED.kills,
            deaths = EXCLUDED.deaths,
            assists = EXCLUDED.assists,
            lane = EXCLUDED.lane,
            win = EXCLUDED.win
    """

    data = [
        (r["match_id"], r["puuid"], r["champion_id"], r["kills"], 
         r["deaths"], r["assists"], r["lane"], r["win"]) 
        for r in rows
    ]
    
    with conn.cursor() as cur:
        extras.execute_values(cur, query, data)
