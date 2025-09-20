import psycopg2
from db_manager import get_db_connection

def analyze_kda(conn, puuid):
    query = """
    SELECT
        AVG(kills) AS avg_kills,
        AVG(deaths) AS avg_deaths,
        AVG(assists) AS avg_assists
    FROM
        match_participation
    WHERE
        puuid = %s;
    """
    with conn.cursor() as cur:
        cur.execute(query, (puuid,))
        result = cur.fetchone()
        print(f"KDA promedio para {puuid}:")
        print(f"Kills: {result[0]}, Deaths: {result[1]}, Assists: {result[2]}")

if __name__ == '__main__':
    conn = get_db_connection()
    if conn:
        analyze_kda(conn, 'tu_puuid_del_jugador_aqui')
        conn.close()