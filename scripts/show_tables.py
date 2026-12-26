import sqlite3

connection = sqlite3.connect("chatbot.db")
names = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
print([name for (name,) in names])
connection.close()
