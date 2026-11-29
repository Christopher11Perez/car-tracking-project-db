import os

POOL_CONFIG = {
    "minconn": 1,
    "maxconn": 5,
}

# DB Configuration
# # Render
PG_DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "cartracking"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "sslmode": os.getenv("DB_SSLMODE", "prefer"),
    "options": "-c search_path=projectfall2026,public",
}

# # Docker
# PG_DB_CONFIG = {
#     "dbname": "cartracking",
#     "user": "postgres",
#     "password": "postgres",
#     "host": "localhost",
#     "port": 5432
# }