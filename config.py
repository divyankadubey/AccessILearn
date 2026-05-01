import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Use environment variables for sensitive data
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'a_very_secret_key'
    
    # Database URL - support both PostgreSQL and SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///accessilearn.db'
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False