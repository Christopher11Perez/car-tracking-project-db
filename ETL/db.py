import psycopg

# # # Docker
# def get_connection():
#     return psycopg.connect(
#         host="localhost",
#         port=5432,
#         dbname="cartracking",
#         user="postgres",
#         password="postgres",
#         options="-c search_path=projectfall2026,public"
# #     )

# Render
def get_connection():
    return psycopg.connect(
        host="dpg-dc8al70m7kps73dkukm0-a.virginia-postgres.render.com",
        port=5432,
        dbname="proj_db_tzwy_qwzj",
        user="proj_db_tzwy_user",
        password="DfUu1sYUAHGijvdGnkG4DCvUHV7M4tMb",
        sslmode="require",
        options="-c search_path=projectfall2026,public"
    )