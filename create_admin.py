import sqlite3
from passlib.context import CryptContext

bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
hashed_password = bcrypt_context.hash('admin123')

conn = sqlite3.connect('database.db')
c = conn.cursor()

c.execute("SELECT id FROM students WHERE email='admin@admin.com'")
if not c.fetchone():
    c.execute("INSERT INTO students (name, ra, email, password, active, admin) VALUES ('Administrador', 0, 'admin@admin.com', ?, 1, 1)", (hashed_password,))
    conn.commit()
    print('Admin user created.')
else:
    c.execute("UPDATE students SET admin=1, password=? WHERE email='admin@admin.com'", (hashed_password,))
    conn.commit()
    print('Admin user updated.')
conn.close()
