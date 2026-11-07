from sqlalchemy import create_engine, text

url = "postgresql+psycopg2://postgres:CoworkingPass2026!@coworking-orders-db.ct2ig8a2g3m9.us-east-2.rds.amazonaws.com:5432/orders_db"
engine = create_engine(url)

with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR UNIQUE NOT NULL,
            full_name VARCHAR NOT NULL,
            role VARCHAR NOT NULL DEFAULT 'user',
            hashed_password VARCHAR NOT NULL
        );
    """))
    conn.commit()
    print("Tabla 'users' creada o verificada en AWS RDS con exito.")
