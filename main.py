import psycopg2
from psycopg2 import sql


def create_db(conn):
    with conn.cursor() as cur:
        cur.execute("""
            DROP TABLE IF EXISTS phones;
            DROP TABLE IF EXISTS clients;
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS phones (
                id SERIAL PRIMARY KEY,
                client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                phone VARCHAR(30) NOT NULL,
                UNIQUE(client_id, phone)
            );
        """)

    conn.commit()


def add_client(conn, first_name, last_name, email, phones=None):
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO clients (first_name, last_name, email)
            VALUES (%s, %s, %s)
            RETURNING id;
        """, (first_name, last_name, email))

        client_id = cur.fetchone()[0]

        if phones:
            for phone in phones:
                cur.execute("""
                    INSERT INTO phones (client_id, phone)
                    VALUES (%s, %s)
                    ON CONFLICT (client_id, phone) DO NOTHING;
                """, (client_id, phone))

    conn.commit()
    return client_id


def add_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id FROM clients WHERE id = %s;
        """, (client_id,))
        client = cur.fetchone()

        if client is None:
            raise ValueError(f"Клиент с id={client_id} не найден")

        cur.execute("""
            INSERT INTO phones (client_id, phone)
            VALUES (%s, %s)
            ON CONFLICT (client_id, phone) DO NOTHING;
        """, (client_id, phone))

    conn.commit()


def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id FROM clients WHERE id = %s;
        """, (client_id,))
        client = cur.fetchone()

        if client is None:
            raise ValueError(f"Клиент с id={client_id} не найден")

        fields = []
        values = []

        if first_name is not None:
            fields.append("first_name = %s")
            values.append(first_name)

        if last_name is not None:
            fields.append("last_name = %s")
            values.append(last_name)

        if email is not None:
            fields.append("email = %s")
            values.append(email)

        if fields:
            query = f"""
                UPDATE clients
                SET {', '.join(fields)}
                WHERE id = %s;
            """
            values.append(client_id)
            cur.execute(query, tuple(values))

        if phones is not None:
            cur.execute("""
                DELETE FROM phones
                WHERE client_id = %s;
            """, (client_id,))

            for phone in phones:
                cur.execute("""
                    INSERT INTO phones (client_id, phone)
                    VALUES (%s, %s)
                    ON CONFLICT (client_id, phone) DO NOTHING;
                """, (client_id, phone))

    conn.commit()


def delete_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute("""
            DELETE FROM phones
            WHERE client_id = %s AND phone = %s;
        """, (client_id, phone))

    conn.commit()


def delete_client(conn, client_id):
    with conn.cursor() as cur:
        cur.execute("""
            DELETE FROM clients
            WHERE id = %s;
        """, (client_id,))

    conn.commit()


def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    with conn.cursor() as cur:
        query = """
            SELECT c.id, c.first_name, c.last_name, c.email, p.phone
            FROM clients c
            LEFT JOIN phones p ON c.id = p.client_id
            WHERE 1=1
        """
        params = []

        if first_name is not None:
            query += " AND c.first_name = %s"
            params.append(first_name)

        if last_name is not None:
            query += " AND c.last_name = %s"
            params.append(last_name)

        if email is not None:
            query += " AND c.email = %s"
            params.append(email)

        if phone is not None:
            query += " AND p.phone = %s"
            params.append(phone)

        query += " ORDER BY c.id;"

        cur.execute(query, tuple(params))
        results = cur.fetchall()

    return results


def print_clients(rows, title="Результат поиска"):
    print(f"\n{title}:")
    if not rows:
        print("Ничего не найдено")
        return

    for row in rows:
        client_id, first_name, last_name, email, phone = row
        print(
            f"id={client_id}, "
            f"имя={first_name}, "
            f"фамилия={last_name}, "
            f"email={email}, "
            f"телефон={phone}"
        )


if __name__ == "__main__":
    with psycopg2.connect(
        database="clients_db",
        user="postgres",
        password="Antinew-1981",
        host="localhost",
        port="5432"
    ) as conn:

        # 1. Создаём таблицы
        create_db(conn)
        print("База данных создана")

        # 2. Добавляем клиентов
        client1_id = add_client(
            conn,
            "Иван",
            "Иванов",
            "ivanov@mail.ru",
            phones=["+79990000001", "+79990000002"]
        )

        client2_id = add_client(
            conn,
            "Петр",
            "Петров",
            "petrov@mail.ru"
        )

        client3_id = add_client(
            conn,
            "Анна",
            "Сидорова",
            "sidorova@mail.ru",
            phones=["+79990000003"]
        )

        print(f"Добавлены клиенты: {client1_id}, {client2_id}, {client3_id}")

        # 3. Добавляем телефон существующему клиенту
        add_phone(conn, client2_id, "+79990000004")
        print(f"Клиенту {client2_id} добавлен телефон")

        # 4. Меняем данные клиента
        change_client(
            conn,
            client1_id,
            first_name="Иван",
            last_name="Смирнов",
            email="smirnov@mail.ru",
            phones=["+79991111111", "+79992222222"]
        )
        print(f"Данные клиента {client1_id} изменены")

        # 5. Удаляем один телефон у клиента
        delete_phone(conn, client1_id, "+79992222222")
        print(f"У клиента {client1_id} удалён один телефон")

        # 6. Поиск по имени
        rows = find_client(conn, first_name="Иван")
        print_clients(rows, "Поиск по имени Иван")

        # 7. Поиск по фамилии
        rows = find_client(conn, last_name="Петров")
        print_clients(rows, "Поиск по фамилии Петров")

        # 8. Поиск по email
        rows = find_client(conn, email="sidorova@mail.ru")
        print_clients(rows, "Поиск по email")

        # 9. Поиск по телефону
        rows = find_client(conn, phone="+79990000004")
        print_clients(rows, "Поиск по телефону")

        # 10. Удаляем клиента
        delete_client(conn, client3_id)
        print(f"Клиент {client3_id} удалён")

        # Проверка после удаления
        rows = find_client(conn)
        print_clients(rows, "Все клиенты после удаления")