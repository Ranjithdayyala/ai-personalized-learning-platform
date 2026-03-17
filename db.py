from pymongo import MongoClient

def get_db():
    client = MongoClient("mongodb+srv://user123:user123@cluster0.8svb9mq.mongodb.net/?appName=Cluster0")
    db = client["learning_platform"]
    return db
