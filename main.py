from api_client import get_match_by_puuid, get_match_data
from data_transformer import transform_match_data
from db_manager import get_db_connection, create_tables, insert_data


def main():
    """
    Función principal que orquesta el pipeline ETL.
    """
    # 1. Configuración inicial
    player_puuid = "S7mh-oa9XVP-n2JUXBNhvUV7NrQJIi0KEJ01Lci9wzsPvUp1_n0ZnHy7yi7UD9-1npuZss9r0uCERw"  # Reemplaza con el PUUID real
    
    # 2. Conectar a la base de datos y crear las tablas
    conn = get_db_connection()

    create_tables(conn)

    # 3. Extracción: Obtener los IDs de las partidas
    print(f"\n--- Extrayendo IDs de partidas para {player_puuid} ---")
    match_ids = get_match_by_puuid(puuid=player_puuid, count=5)
    
    if not match_ids:
        print("No se encontraron IDs de partidas. Saliendo.")
        conn.close()
        return

    # 4. Iterar y procesar cada partida
    for match_id in match_ids:
        print(f"\n--- Procesando partida: {match_id} ---")

        # a. Extracción: Obtener los datos de la partida
        match_data = get_match_data(match_id)
        if not match_data:
            continue

        # b. Transformación: Procesar el JSON
        match_info, participants_data = transform_match_data(match_data)
        if match_info is None:
            continue
            
        # c. Carga: Insertar los datos en la base de datos
        # Preparar los datos para las inserciones masivas
        players_to_insert = [p[0] for p in participants_data]
        champions_to_insert = [p[1] for p in participants_data]
        participations_to_insert = [p[2] for p in participants_data]
        
        # Insertar los datos en el orden correcto para evitar errores de clave foránea
        insert_data(conn, 'match', [match_info])
        insert_data(conn, 'player', players_to_insert)
        insert_data(conn, 'champion', champions_to_insert)
        insert_data(conn, 'match_participation', participations_to_insert)

    # 5. Cerrar la conexión
    conn.close()
    print("\nProceso ETL completado. ¡Base de datos poblada!")

if __name__ == "__main__":
    main()