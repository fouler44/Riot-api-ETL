import os
from api_client import get_match_by_puuid, get_match_data
from data_transformer import transform_match_data
from db_manager import (
    get_db_connection, create_tables,
    begin_tx, commit_tx, rollback_tx, 
    upsert_match, upsert_players, upsert_champions, upsert_participations
)

def main():

    player_puuid = os.getenv("PUUID", "")
    if not player_puuid:
        print("PUUID invalido o vacio")
        return
    
    conn = get_db_connection()
    if conn is None:
        print("No se pudo establecer la conexión a la base de datos")
        return

    try:
        create_tables(conn)
    except Exception as e:
        print("Error creando tablas")
        conn.close()
        return

    try:
        print(f"\n--- Extrayendo IDs de partidas para {player_puuid} ---")
        match_ids = get_match_by_puuid(puuid=player_puuid, count=5)
    except Exception as e:
        print("Fallo al obtener match_ids")
        conn.close()
        return
    
    if not match_ids:
        print("No se encontraron IDs de partidas. Saliendo.")
        conn.close()
        return

    # a partir de aqui es iterar y procesar cada partida
    for idx, match_id in enumerate(match_ids, start=1) :
        print(f"\n--- Procesando partida [{idx}/{len(match_ids)}]: {match_id} ---")

        try:
            match_data = get_match_data(match_id)
            if not match_data:
                print(f"JSON vacio o invalido: {match_id}")
                continue
        
            # Aqui se transforma la partida
            match_info, participants_data = transform_match_data(match_data)
            if match_info is None:
                print(f"transformacion vacia: {match_id}")
                continue
            
            # Se separan los 3 diccionarios de la tupla
            players_to_insert = [p[0] for p in participants_data]
            champions_to_insert = [p[1] for p in participants_data]
            participations_to_insert = [p[2] for p in participants_data]
            
            # Transaccion para insertar
            try:
                begin_tx(conn)
                upsert_match(conn, [match_info])
                upsert_players(conn, players_to_insert)
                upsert_champions(conn, champions_to_insert)
                upsert_participations(conn, participations_to_insert)
                commit_tx(conn)
                print(f"{match_id} insertado o actualizado con exito")
            except Exception as e:
                rollback_tx(conn)
                print(f"Error en {match_id} al insertar: {e}")
                
        except Exception as e:
            print(f"Error inesperado en {match_id}: {e}")
    
    
    conn.close()            
    print("\nProceso ETL completado")

if __name__ == "__main__":
    main()