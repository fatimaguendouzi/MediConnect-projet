from fastapi import FastAPI, HTTPException, Query, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
from fastapi.middleware.cors import CORSMiddleware
import pymysql
from fastapi.responses import HTMLResponse
from passlib.context import CryptContext
from groq import Groq
import os, jwt, datetime
from dotenv import load_dotenv
from pathlib import Path
from fastapi.staticfiles import StaticFiles

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

app = FastAPI()
try:
    app.mount("/static", StaticFiles(directory="."), name="static")
except:
    pass

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

# ════════════════════════════════════════════
# JWT CONFIG
# ════════════════════════════════════════════
JWT_SECRET = os.getenv("JWT_SECRET", "")
if not JWT_SECRET:
    import secrets
    JWT_SECRET = secrets.token_hex(32)
    print("⚠️  JWT_SECRET non défini dans .env — clé temporaire générée.")

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24
security = HTTPBearer(auto_error=False)

def create_token(user_id: int, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=JWT_EXPIRE_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expiré — veuillez vous reconnecter")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Token invalide")

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(401, "Authentification requise")
    return decode_token(credentials.credentials)

def require_role(role: str):
    def checker(user=Depends(get_current_user)):
        if user.get("role") != role:
            raise HTTPException(403, f"Accès refusé — rôle {role} requis")
        return user
    return checker

def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        return None
    try:
        return decode_token(credentials.credentials)
    except:
        return None

# ════════════════════════════════════════════
# CORS
# ════════════════════════════════════════════
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=True,
)

# ════════════════════════════════════════════
# LOCAL DOCTORS FALLBACK
# ════════════════════════════════════════════
DOCTORS_LOCAL = [ 

{"id":1,"name":"Mansouri","surname":"Meriem","wilaya":"Aïn Defla","specialite":"Ophtalmologie"},
{"id":2,"name":"Hadjadj","surname":"Leila","wilaya":"Tébessa","specialite":"Médecine du travail"},
{"id":3,"name":"Tebboune","surname":"Tarek","wilaya":"Tissemsilt","specialite":"Oncologie"},
{"id":4,"name":"Boulahia","surname":"Soumia","wilaya":"Alger","specialite":"Orthopédie"},
{"id":5,"name":"Aït Ouyahia","surname":"Khaled","wilaya":"Aïn Témouchent","specialite":"ORL"},
{"id":6,"name":"Meziane","surname":"Meriem","wilaya":"Tipaza","specialite":"Anesthésie-Réanimation"},
{"id":7,"name":"Oussalah","surname":"Fatima","wilaya":"Béchar","specialite":"Hématologie"},
{"id":8,"name":"Maamri","surname":"Hassen","wilaya":"Alger","specialite":"Oncologie"},
{"id":9,"name":"Hamidi","surname":"Asma","wilaya":"Guelma","specialite":"Endocrinologie"},
{"id":10,"name":"Oussalah","surname":"Meriem","wilaya":"M'Sila","specialite":"Pédiatrie"},
{"id":11,"name":"Zidane","surname":"Nadia","wilaya":"Tébessa","specialite":"Médecine générale"},
{"id":12,"name":"Benali","surname":"Zineb","wilaya":"Béchar","specialite":"Oncologie"},
{"id":13,"name":"Benali","surname":"Karima","wilaya":"Béjaïa","specialite":"Chirurgie générale"},
{"id":14,"name":"Mansouri","surname":"Bilal","wilaya":"Béni Abbès","specialite":"Endocrinologie"},
{"id":15,"name":"Maamri","surname":"Nadia","wilaya":"Béjaïa","specialite":"Infectiologie"},
{"id":16,"name":"Amrouche","surname":"Karim","wilaya":"Alger","specialite":"Urologie"},
{"id":17,"name":"Belhadj","surname":"Karima","wilaya":"Bouira","specialite":"Néphrologie"},
{"id":18,"name":"Guerrouf","surname":"Ahmed","wilaya":"Relizane","specialite":"Gynécologie-Obstétrique"},
{"id":19,"name":"Meziane","surname":"Zineb","wilaya":"Jijel","specialite":"Radiologie"},
{"id":20,"name":"Tebboune","surname":"Soumia","wilaya":"In Guezzam","specialite":"Médecine du travail"},
{"id":21,"name":"Haouassi","surname":"Asma","wilaya":"Jijel","specialite":"Radiologie"},
{"id":22,"name":"Remili","surname":"Tarek","wilaya":"Khenchela","specialite":"Chirurgie générale"},
{"id":23,"name":"Zidane","surname":"Fatima","wilaya":"Bordj Badji Mokhtar","specialite":"Psychiatrie"},
{"id":24,"name":"Cherif","surname":"Asma","wilaya":"Bordj Bou Arréridj","specialite":"Médecine interne"},
{"id":25,"name":"Tahir","surname":"Yacine","wilaya":"Bordj Bou Arréridj","specialite":"Chirurgie cardiaque"},
{"id":26,"name":"Hadjadj","surname":"Houria","wilaya":"In Guezzam","specialite":"Ophtalmologie"},
{"id":27,"name":"Saidani","surname":"Omar","wilaya":"Guelma","specialite":"ORL"},
{"id":28,"name":"Zidane","surname":"Rachid","wilaya":"El Tarf","specialite":"Radiologie"},
{"id":29,"name":"Mansouri","surname":"Nadia","wilaya":"Sidi Bel Abbès","specialite":"Cardiologie"},
{"id":30,"name":"Zidane","surname":"Bilal","wilaya":"Jijel","specialite":"Endocrinologie"},
{"id":31,"name":"Saidani","surname":"Walid","wilaya":"El Bayadh","specialite":"Anesthésie-Réanimation"},
{"id":32,"name":"Belhadj","surname":"Houria","wilaya":"Tébessa","specialite":"Radiologie"},
{"id":33,"name":"Belhadj","surname":"Zineb","wilaya":"Khenchela","specialite":"Pédiatrie"},
{"id":34,"name":"Kaci","surname":"Karima","wilaya":"Médéa","specialite":"Neurologie"},
{"id":35,"name":"Remili","surname":"Omar","wilaya":"Khenchela","specialite":"Pneumologie"},
{"id":36,"name":"Remili","surname":"Samira","wilaya":"Bordj Badji Mokhtar","specialite":"Chirurgie cardiaque"},
{"id":37,"name":"Benouaret","surname":"Riad","wilaya":"El Tarf","specialite":"Médecine légale"},
{"id":38,"name":"Maamri","surname":"Amina","wilaya":"Béni Abbès","specialite":"Urologie"},
{"id":39,"name":"Tebboune","surname":"Meriem","wilaya":"M'Sila","specialite":"Cardiologie"},
{"id":40,"name":"Benali","surname":"Ahmed","wilaya":"Djanet","specialite":"Médecine générale"},
{"id":41,"name":"Benouaret","surname":"Leila","wilaya":"Chlef","specialite":"Dermatologie"},
{"id":42,"name":"Meziane","surname":"Hassen","wilaya":"Ouargla","specialite":"Anesthésie-Réanimation"},
{"id":43,"name":"Kaci","surname":"Amina","wilaya":"Relizane","specialite":"Neurologie"},
{"id":44,"name":"Belhadj","surname":"Dalila","wilaya":"Tissemsilt","specialite":"Pédiatrie"},
{"id":45,"name":"Haouassi","surname":"Zineb","wilaya":"Chlef","specialite":"Ophtalmologie"},
{"id":46,"name":"Kaci","surname":"Karima","wilaya":"Khenchela","specialite":"Endocrinologie"},
{"id":47,"name":"Aït Ouyahia","surname":"Mohamed","wilaya":"Oum El Bouaghi","specialite":"Orthopédie"},
{"id":48,"name":"Hamidi","surname":"Samir","wilaya":"M'Sila","specialite":"Néphrologie"},
{"id":49,"name":"Remili","surname":"Karim","wilaya":"Saïda","specialite":"Médecine générale"},
{"id":50,"name":"Oussalah","surname":"Ahmed","wilaya":"Tipaza","specialite":"Endocrinologie"},
{"id":51,"name":"Chelgham","surname":"Amina","wilaya":"Tipaza","specialite":"Chirurgie cardiaque"},
{"id":52,"name":"Benali","surname":"Samir","wilaya":"Aïn Defla","specialite":"Chirurgie générale"},
{"id":53,"name":"Laouici","surname":"Hassen","wilaya":"Ouargla","specialite":"Rhumatologie"},
{"id":54,"name":"Belhadj","surname":"Yacine","wilaya":"Saïda","specialite":"Dermatologie"},
{"id":55,"name":"Oussalah","surname":"Dalila","wilaya":"Médéa","specialite":"Médecine interne"},
{"id":56,"name":"Benali","surname":"Walid","wilaya":"Tiaret","specialite":"Dermatologie"},
{"id":57,"name":"Tebboune","surname":"Zineb","wilaya":"Djanet","specialite":"Orthopédie"},
{"id":58,"name":"Amrouche","surname":"Walid","wilaya":"Oum El Bouaghi","specialite":"Stomatologie"},
{"id":59,"name":"Amrouche","surname":"Yacine","wilaya":"El Tarf","specialite":"Dermatologie"},
{"id":60,"name":"Aït Ouyahia","surname":"Samir","wilaya":"Tébessa","specialite":"Néphrologie"},
{"id":61,"name":"Laouici","surname":"Zineb","wilaya":"Béjaïa","specialite":"Pneumologie"},
{"id":62,"name":"Saidani","surname":"Samira","wilaya":"Aïn Defla","specialite":"Stomatologie"},
{"id":63,"name":"Hadjadj","surname":"Omar","wilaya":"Khenchela","specialite":"Cardiologie"},
{"id":64,"name":"Remili","surname":"Karim","wilaya":"Jijel","specialite":"Hématologie"},
{"id":65,"name":"Bouras","surname":"Walid","wilaya":"Tissemsilt","specialite":"Pneumologie"},
{"id":66,"name":"Remili","surname":"Dalila","wilaya":"Chlef","specialite":"Cardiologie"},
{"id":67,"name":"Hamidi","surname":"Amina","wilaya":"Ouargla","specialite":"Orthopédie"},
{"id":68,"name":"Benali","surname":"Hassen","wilaya":"Tébessa","specialite":"Neurologie"},
{"id":69,"name":"Cherif","surname":"Karim","wilaya":"Jijel","specialite":"Médecine générale"},
{"id":70,"name":"Amrouche","surname":"Riad","wilaya":"Guelma","specialite":"Néphrologie"},
{"id":71,"name":"Aït Ouyahia","surname":"Tarek","wilaya":"Bouira","specialite":"Cardiologie"},
{"id":72,"name":"Oussalah","surname":"Houria","wilaya":"Béchar","specialite":"Pneumologie"},
{"id":73,"name":"Benali","surname":"Hassen","wilaya":"Béni Abbès","specialite":"Ophtalmologie"},
{"id":74,"name":"Belhadj","surname":"Samir","wilaya":"M'Sila","specialite":"Rhumatologie"},
{"id":75,"name":"Mansouri","surname":"Fatima","wilaya":"Saïda","specialite":"Néphrologie"},
{"id":76,"name":"Benouaret","surname":"Karima","wilaya":"Tipaza","specialite":"Neurologie"},
{"id":77,"name":"Bouras","surname":"Asma","wilaya":"In Guezzam","specialite":"Gynécologie-Obstétrique"},
{"id":78,"name":"Oussalah","surname":"Samir","wilaya":"Relizane","specialite":"Rhumatologie"},
{"id":79,"name":"Tahir","surname":"Bilal","wilaya":"Médéa","specialite":"Chirurgie cardiaque"},
{"id":80,"name":"Saidani","surname":"Samir","wilaya":"Saïda","specialite":"Gastro-entérologie"},
{"id":81,"name":"Laouici","surname":"Leila","wilaya":"Ouargla","specialite":"Oncologie"},
{"id":82,"name":"Oussalah","surname":"Asma","wilaya":"Tiaret","specialite":"Médecine générale"},
{"id":83,"name":"Guerrouf","surname":"Omar","wilaya":"M'Sila","specialite":"Médecine interne"},
{"id":84,"name":"Hadjadj","surname":"Omar","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie générale"},
{"id":85,"name":"Belhadj","surname":"Amina","wilaya":"Médéa","specialite":"Gastro-entérologie"},
{"id":86,"name":"Tebboune","surname":"Amina","wilaya":"Relizane","specialite":"Endocrinologie"},
{"id":87,"name":"Amrouche","surname":"Karim","wilaya":"Saïda","specialite":"Cardiologie"},
{"id":88,"name":"Tebboune","surname":"Amina","wilaya":"Béni Abbès","specialite":"Anesthésie-Réanimation"},
{"id":89,"name":"Laouici","surname":"Karima","wilaya":"El Tarf","specialite":"Endocrinologie"},
{"id":90,"name":"Cherif","surname":"Karim","wilaya":"Sidi Bel Abbès","specialite":"Rhumatologie"},
{"id":91,"name":"Guerrouf","surname":"Zineb","wilaya":"Aïn Témouchent","specialite":"Médecine légale"},
{"id":92,"name":"Saidani","surname":"Yacine","wilaya":"El Meniaa","specialite":"Psychiatrie"},
{"id":93,"name":"Benali","surname":"Mohamed","wilaya":"Bouira","specialite":"Infectiologie"},
{"id":94,"name":"Bouras","surname":"Riad","wilaya":"Médéa","specialite":"Dermatologie"},
{"id":95,"name":"Meziane","surname":"Tarek","wilaya":"Tiaret","specialite":"Néphrologie"},
{"id":96,"name":"Meziane","surname":"Omar","wilaya":"Bouira","specialite":"Rhumatologie"},
{"id":97,"name":"Oussalah","surname":"Hassen","wilaya":"Médéa","specialite":"Gastro-entérologie"},
{"id":98,"name":"Saidani","surname":"Amina","wilaya":"Chlef","specialite":"Ophtalmologie"},
{"id":99,"name":"Aït Ouyahia","surname":"Riad","wilaya":"Bordj Bou Arréridj","specialite":"Chirurgie générale"},
{"id":100,"name":"Amrouche","surname":"Asma","wilaya":"Relizane","specialite":"Endocrinologie"},
{"id":101,"name":"Meziane","surname":"Karim","wilaya":"El Meniaa","specialite":"Médecine du travail"},
{"id":102,"name":"Benouaret","surname":"Khaled","wilaya":"Bordj Bou Arréridj","specialite":"Gynécologie-Obstétrique"},
{"id":103,"name":"Belhadj","surname":"Karima","wilaya":"Aïn Témouchent","specialite":"Néphrologie"},
{"id":104,"name":"Cherif","surname":"Samira","wilaya":"Djanet","specialite":"Stomatologie"},
{"id":105,"name":"Laouici","surname":"Rachid","wilaya":"Tipaza","specialite":"Médecine légale"},
{"id":106,"name":"Saidani","surname":"Dalila","wilaya":"Relizane","specialite":"Oncologie"},
{"id":107,"name":"Saidani","surname":"Samir","wilaya":"Béjaïa","specialite":"Oncologie"},
{"id":108,"name":"Bouras","surname":"Rachid","wilaya":"Jijel","specialite":"Pneumologie"},
{"id":109,"name":"Kaci","surname":"Fatima","wilaya":"Médéa","specialite":"Chirurgie générale"},
{"id":110,"name":"Tahir","surname":"Dalila","wilaya":"El Tarf","specialite":"ORL"},
{"id":111,"name":"Oussalah","surname":"Leila","wilaya":"Aïn Defla","specialite":"Endocrinologie"},
{"id":112,"name":"Meziane","surname":"Hassen","wilaya":"Bordj Bou Arréridj","specialite":"Néphrologie"},
{"id":113,"name":"Meziane","surname":"Hassen","wilaya":"Bordj Badji Mokhtar","specialite":"Médecine générale"},
{"id":114,"name":"Tebboune","surname":"Nadia","wilaya":"Bordj Badji Mokhtar","specialite":"Ophtalmologie"},
{"id":115,"name":"Benali","surname":"Bilal","wilaya":"El Bayadh","specialite":"Hématologie"},
{"id":116,"name":"Kaci","surname":"Mohamed","wilaya":"Saïda","specialite":"Orthopédie"},
{"id":117,"name":"Laouici","surname":"Leila","wilaya":"Bordj Badji Mokhtar","specialite":"Oncologie"},
{"id":118,"name":"Kaci","surname":"Nadia","wilaya":"Ouargla","specialite":"Ophtalmologie"},
{"id":119,"name":"Kaci","surname":"Tarek","wilaya":"El Meniaa","specialite":"ORL"},
{"id":120,"name":"Meziane","surname":"Yacine","wilaya":"Bordj Bou Arréridj","specialite":"Gynécologie-Obstétrique"},
{"id":121,"name":"Belhadj","surname":"Houria","wilaya":"Chlef","specialite":"Gynécologie-Obstétrique"},
{"id":122,"name":"Djeraba","surname":"Yacine","wilaya":"Médéa","specialite":"Médecine générale"},
{"id":123,"name":"Tebboune","surname":"Hassen","wilaya":"El Meniaa","specialite":"Psychiatrie"},
{"id":124,"name":"Benouaret","surname":"Amina","wilaya":"Alger","specialite":"Médecine légale"},
{"id":125,"name":"Kaci","surname":"Bilal","wilaya":"Sidi Bel Abbès","specialite":"Médecine générale"},
{"id":126,"name":"Benouaret","surname":"Hassen","wilaya":"Béjaïa","specialite":"Anesthésie-Réanimation"},
{"id":127,"name":"Cherif","surname":"Yacine","wilaya":"Khenchela","specialite":"Gynécologie-Obstétrique"},
{"id":128,"name":"Oussalah","surname":"Rachid","wilaya":"El Meniaa","specialite":"Gynécologie-Obstétrique"},
{"id":129,"name":"Kaci","surname":"Houria","wilaya":"Ouargla","specialite":"Infectiologie"},
{"id":130,"name":"Tebboune","surname":"Rachid","wilaya":"Béni Abbès","specialite":"Médecine légale"},
{"id":131,"name":"Amrouche","surname":"Tarek","wilaya":"El Tarf","specialite":"Médecine interne"},
{"id":132,"name":"Bouras","surname":"Nadia","wilaya":"Khenchela","specialite":"Ophtalmologie"},
{"id":133,"name":"Belhadj","surname":"Karima","wilaya":"Tiaret","specialite":"Médecine du travail"},
{"id":134,"name":"Boulahia","surname":"Rachid","wilaya":"Bordj Bou Arréridj","specialite":"Cardiologie"},
{"id":135,"name":"Chelgham","surname":"Riad","wilaya":"Ouargla","specialite":"Neurologie"},
{"id":136,"name":"Belhadj","surname":"Riad","wilaya":"Tipaza","specialite":"Dermatologie"},
{"id":137,"name":"Oussalah","surname":"Tarek","wilaya":"Tipaza","specialite":"Ophtalmologie"},
{"id":138,"name":"Amrouche","surname":"Karim","wilaya":"Tipaza","specialite":"Hématologie"},
{"id":139,"name":"Remili","surname":"Meriem","wilaya":"Béchar","specialite":"Urologie"},
{"id":140,"name":"Remili","surname":"Ahmed","wilaya":"Tipaza","specialite":"Endocrinologie"},
{"id":141,"name":"Cherif","surname":"Amina","wilaya":"Oum El Bouaghi","specialite":"ORL"},
{"id":142,"name":"Haouassi","surname":"Riad","wilaya":"El Meniaa","specialite":"Médecine générale"},
{"id":143,"name":"Laouici","surname":"Fatima","wilaya":"Alger","specialite":"Oncologie"},
{"id":144,"name":"Maamri","surname":"Rachid","wilaya":"Bordj Bou Arréridj","specialite":"Radiologie"},
{"id":145,"name":"Maamri","surname":"Tarek","wilaya":"Aïn Témouchent","specialite":"Cardiologie"},
{"id":146,"name":"Benali","surname":"Bilal","wilaya":"M'Sila","specialite":"Urologie"},
{"id":147,"name":"Oussalah","surname":"Rachid","wilaya":"Sidi Bel Abbès","specialite":"Dermatologie"},
{"id":148,"name":"Oussalah","surname":"Samira","wilaya":"Tipaza","specialite":"Stomatologie"},
{"id":149,"name":"Tebboune","surname":"Riad","wilaya":"Tipaza","specialite":"Orthopédie"},
{"id":150,"name":"Cherif","surname":"Rachid","wilaya":"El Meniaa","specialite":"Infectiologie"},
{"id":151,"name":"Djeraba","surname":"Walid","wilaya":"Béjaïa","specialite":"Médecine générale"},
{"id":152,"name":"Benali","surname":"Asma","wilaya":"Aïn Témouchent","specialite":"Orthopédie"},
{"id":153,"name":"Hamidi","surname":"Khaled","wilaya":"Aïn Témouchent","specialite":"Endocrinologie"},
{"id":154,"name":"Djeraba","surname":"Leila","wilaya":"Aïn Témouchent","specialite":"Médecine du travail"},
{"id":155,"name":"Cherif","surname":"Asma","wilaya":"Relizane","specialite":"Chirurgie cardiaque"},
{"id":156,"name":"Kaci","surname":"Nadia","wilaya":"El Bayadh","specialite":"Néphrologie"},
{"id":157,"name":"Haouassi","surname":"Karim","wilaya":"Bordj Badji Mokhtar","specialite":"Néphrologie"},
{"id":158,"name":"Belhadj","surname":"Dalila","wilaya":"Jijel","specialite":"Pédiatrie"},
{"id":159,"name":"Guerrouf","surname":"Zineb","wilaya":"Chlef","specialite":"Pédiatrie"},
{"id":160,"name":"Mansouri","surname":"Yacine","wilaya":"El Tarf","specialite":"Endocrinologie"},
{"id":161,"name":"Zidane","surname":"Khaled","wilaya":"In Guezzam","specialite":"Chirurgie cardiaque"},
{"id":162,"name":"Saidani","surname":"Dalila","wilaya":"Ouargla","specialite":"Pédiatrie"},
{"id":163,"name":"Aït Ouyahia","surname":"Dalila","wilaya":"Djanet","specialite":"Dermatologie"},
{"id":164,"name":"Belhadj","surname":"Samira","wilaya":"Aïn Témouchent","specialite":"Endocrinologie"},
{"id":165,"name":"Boulahia","surname":"Amina","wilaya":"Tiaret","specialite":"Endocrinologie"},
{"id":166,"name":"Meziane","surname":"Asma","wilaya":"Bordj Badji Mokhtar","specialite":"Néphrologie"},
{"id":167,"name":"Djeraba","surname":"Nadia","wilaya":"Tipaza","specialite":"Oncologie"},
{"id":168,"name":"Zidane","surname":"Leila","wilaya":"Béjaïa","specialite":"Gastro-entérologie"},
{"id":169,"name":"Hamidi","surname":"Hassen","wilaya":"Bordj Bou Arréridj","specialite":"Ophtalmologie"},
{"id":170,"name":"Hamidi","surname":"Amina","wilaya":"Khenchela","specialite":"Cardiologie"},
{"id":171,"name":"Bouras","surname":"Karim","wilaya":"Guelma","specialite":"Urologie"},
{"id":172,"name":"Guerrouf","surname":"Leila","wilaya":"Médéa","specialite":"Stomatologie"},
{"id":173,"name":"Boulahia","surname":"Asma","wilaya":"Saïda","specialite":"Anesthésie-Réanimation"},
{"id":174,"name":"Tebboune","surname":"Tarek","wilaya":"Sidi Bel Abbès","specialite":"Médecine générale"},
{"id":175,"name":"Hamidi","surname":"Karim","wilaya":"Bordj Badji Mokhtar","specialite":"Psychiatrie"},
{"id":176,"name":"Bouras","surname":"Amina","wilaya":"Tipaza","specialite":"Rhumatologie"},
{"id":177,"name":"Hadjadj","surname":"Dalila","wilaya":"Jijel","specialite":"Dermatologie"},
{"id":178,"name":"Zidane","surname":"Samir","wilaya":"Relizane","specialite":"Stomatologie"},
{"id":179,"name":"Belhadj","surname":"Soumia","wilaya":"M'Sila","specialite":"Médecine du travail"},
{"id":180,"name":"Oussalah","surname":"Zineb","wilaya":"Béchar","specialite":"Néphrologie"},
{"id":181,"name":"Maamri","surname":"Mohamed","wilaya":"Relizane","specialite":"Chirurgie générale"},
{"id":182,"name":"Aït Ouyahia","surname":"Ahmed","wilaya":"Béni Abbès","specialite":"Anesthésie-Réanimation"},
{"id":183,"name":"Tahir","surname":"Karim","wilaya":"El Bayadh","specialite":"Chirurgie générale"},
{"id":184,"name":"Bouras","surname":"Walid","wilaya":"Ouargla","specialite":"Médecine légale"},
{"id":185,"name":"Chelgham","surname":"Karim","wilaya":"In Guezzam","specialite":"Ophtalmologie"},
{"id":186,"name":"Boulahia","surname":"Leila","wilaya":"Aïn Defla","specialite":"Psychiatrie"},
{"id":187,"name":"Hadjadj","surname":"Soumia","wilaya":"Béchar","specialite":"Médecine générale"},
{"id":188,"name":"Remili","surname":"Nadia","wilaya":"Médéa","specialite":"Chirurgie cardiaque"},
{"id":189,"name":"Remili","surname":"Ahmed","wilaya":"Oum El Bouaghi","specialite":"Oncologie"},
{"id":190,"name":"Laouici","surname":"Fatima","wilaya":"In Guezzam","specialite":"Infectiologie"},
{"id":191,"name":"Oussalah","surname":"Khaled","wilaya":"Tébessa","specialite":"Gastro-entérologie"},
{"id":192,"name":"Hamidi","surname":"Leila","wilaya":"M'Sila","specialite":"Dermatologie"},
{"id":193,"name":"Belhadj","surname":"Omar","wilaya":"Béjaïa","specialite":"Rhumatologie"},
{"id":194,"name":"Tebboune","surname":"Fatima","wilaya":"Béni Abbès","specialite":"Urologie"},
{"id":195,"name":"Mansouri","surname":"Zineb","wilaya":"Tébessa","specialite":"Infectiologie"},
{"id":196,"name":"Kaci","surname":"Khaled","wilaya":"Ouargla","specialite":"Infectiologie"},
{"id":197,"name":"Meziane","surname":"Khaled","wilaya":"Aïn Defla","specialite":"Urologie"},
{"id":198,"name":"Hamidi","surname":"Hassen","wilaya":"Médéa","specialite":"Infectiologie"},
{"id":199,"name":"Haouassi","surname":"Amina","wilaya":"El Tarf","specialite":"Rhumatologie"},
{"id":200,"name":"Saidani","surname":"Zineb","wilaya":"Bordj Bou Arréridj","specialite":"Cardiologie"},
{"id":201,"name":"Haouassi","surname":"Omar","wilaya":"In Guezzam","specialite":"Psychiatrie"},
{"id":202,"name":"Amrouche","surname":"Omar","wilaya":"Guelma","specialite":"Radiologie"},
{"id":203,"name":"Hamidi","surname":"Zineb","wilaya":"Ouargla","specialite":"Chirurgie générale"},
{"id":204,"name":"Benouaret","surname":"Samir","wilaya":"In Guezzam","specialite":"Infectiologie"},
{"id":205,"name":"Haouassi","surname":"Hassen","wilaya":"Chlef","specialite":"ORL"},
{"id":206,"name":"Benouaret","surname":"Amina","wilaya":"Aïn Témouchent","specialite":"Endocrinologie"},
{"id":207,"name":"Remili","surname":"Soumia","wilaya":"Tiaret","specialite":"ORL"},
{"id":208,"name":"Aït Ouyahia","surname":"Bilal","wilaya":"In Guezzam","specialite":"Oncologie"},
{"id":209,"name":"Hamidi","surname":"Asma","wilaya":"Tébessa","specialite":"Médecine interne"},
{"id":210,"name":"Mansouri","surname":"Rachid","wilaya":"Béchar","specialite":"Chirurgie générale"},
{"id":211,"name":"Tebboune","surname":"Bilal","wilaya":"Tébessa","specialite":"Infectiologie"},
{"id":212,"name":"Aït Ouyahia","surname":"Zineb","wilaya":"Aïn Témouchent","specialite":"Néphrologie"},
{"id":213,"name":"Hamidi","surname":"Khaled","wilaya":"Béjaïa","specialite":"Médecine du travail"},
{"id":214,"name":"Laouici","surname":"Fatima","wilaya":"Médéa","specialite":"Pédiatrie"},
{"id":215,"name":"Maamri","surname":"Mohamed","wilaya":"El Tarf","specialite":"Ophtalmologie"},
{"id":216,"name":"Kaci","surname":"Amina","wilaya":"Ouargla","specialite":"Dermatologie"},
{"id":217,"name":"Benouaret","surname":"Rachid","wilaya":"Tipaza","specialite":"Médecine légale"},
{"id":218,"name":"Chelgham","surname":"Amina","wilaya":"Bouira","specialite":"Médecine générale"},
{"id":219,"name":"Boulahia","surname":"Omar","wilaya":"Aïn Témouchent","specialite":"ORL"},
{"id":220,"name":"Amrouche","surname":"Samira","wilaya":"Bordj Badji Mokhtar","specialite":"Urologie"},
{"id":221,"name":"Meziane","surname":"Mohamed","wilaya":"Béni Abbès","specialite":"Pédiatrie"},
{"id":222,"name":"Tebboune","surname":"Mohamed","wilaya":"Oum El Bouaghi","specialite":"Anesthésie-Réanimation"},
{"id":223,"name":"Kaci","surname":"Asma","wilaya":"Khenchela","specialite":"Urologie"},
{"id":224,"name":"Hadjadj","surname":"Amina","wilaya":"Djanet","specialite":"Médecine légale"},
{"id":225,"name":"Hadjadj","surname":"Riad","wilaya":"Tipaza","specialite":"Médecine générale"},
{"id":226,"name":"Boulahia","surname":"Hassen","wilaya":"In Guezzam","specialite":"Médecine légale"},
{"id":227,"name":"Oussalah","surname":"Walid","wilaya":"Oum El Bouaghi","specialite":"Chirurgie cardiaque"},
{"id":228,"name":"Kaci","surname":"Houria","wilaya":"Ouargla","specialite":"Cardiologie"},
{"id":229,"name":"Meziane","surname":"Soumia","wilaya":"Chlef","specialite":"Urologie"},
{"id":230,"name":"Saidani","surname":"Amina","wilaya":"Relizane","specialite":"Pneumologie"},
{"id":231,"name":"Saidani","surname":"Ahmed","wilaya":"Bouira","specialite":"Urologie"},
{"id":232,"name":"Mansouri","surname":"Riad","wilaya":"Alger","specialite":"Infectiologie"},
{"id":233,"name":"Bouras","surname":"Nadia","wilaya":"Alger","specialite":"Neurologie"},
{"id":234,"name":"Maamri","surname":"Zineb","wilaya":"Tébessa","specialite":"Chirurgie cardiaque"},
{"id":235,"name":"Hamidi","surname":"Mohamed","wilaya":"Béni Abbès","specialite":"Pédiatrie"},
{"id":236,"name":"Bouras","surname":"Karim","wilaya":"Bordj Badji Mokhtar","specialite":"Urologie"},
{"id":237,"name":"Meziane","surname":"Yacine","wilaya":"Relizane","specialite":"Anesthésie-Réanimation"},
{"id":238,"name":"Amrouche","surname":"Ahmed","wilaya":"M'Sila","specialite":"Stomatologie"},
{"id":239,"name":"Cherif","surname":"Asma","wilaya":"El Tarf","specialite":"Endocrinologie"},
{"id":240,"name":"Benouaret","surname":"Tarek","wilaya":"Sidi Bel Abbès","specialite":"Médecine légale"},
{"id":241,"name":"Tahir","surname":"Samir","wilaya":"Saïda","specialite":"Infectiologie"},
{"id":242,"name":"Tebboune","surname":"Fatima","wilaya":"M'Sila","specialite":"Chirurgie cardiaque"},
{"id":243,"name":"Tahir","surname":"Omar","wilaya":"Tissemsilt","specialite":"Orthopédie"},
{"id":244,"name":"Haouassi","surname":"Dalila","wilaya":"Djanet","specialite":"ORL"},
{"id":245,"name":"Amrouche","surname":"Samira","wilaya":"Béjaïa","specialite":"Chirurgie générale"},
{"id":246,"name":"Hadjadj","surname":"Houria","wilaya":"Oum El Bouaghi","specialite":"Néphrologie"},
{"id":247,"name":"Guerrouf","surname":"Soumia","wilaya":"Médéa","specialite":"Hématologie"},
{"id":248,"name":"Guerrouf","surname":"Houria","wilaya":"M'Sila","specialite":"Cardiologie"},
{"id":249,"name":"Meziane","surname":"Nadia","wilaya":"Jijel","specialite":"Pneumologie"},
{"id":250,"name":"Boulahia","surname":"Walid","wilaya":"Tissemsilt","specialite":"Anesthésie-Réanimation"},
{"id":251,"name":"Cherif","surname":"Nadia","wilaya":"El Bayadh","specialite":"Neurologie"},
{"id":252,"name":"Amrouche","surname":"Hassen","wilaya":"Béchar","specialite":"Stomatologie"},
{"id":253,"name":"Tahir","surname":"Nadia","wilaya":"Alger","specialite":"Endocrinologie"},
{"id":254,"name":"Remili","surname":"Ahmed","wilaya":"Aïn Témouchent","specialite":"Ophtalmologie"},
{"id":255,"name":"Belhadj","surname":"Mohamed","wilaya":"Béchar","specialite":"Oncologie"},
{"id":256,"name":"Benali","surname":"Yacine","wilaya":"Khenchela","specialite":"Médecine interne"},
{"id":257,"name":"Cherif","surname":"Samira","wilaya":"Béchar","specialite":"Cardiologie"},
{"id":258,"name":"Zidane","surname":"Asma","wilaya":"Aïn Témouchent","specialite":"Psychiatrie"},
{"id":259,"name":"Laouici","surname":"Walid","wilaya":"Ouargla","specialite":"Orthopédie"},
{"id":260,"name":"Tebboune","surname":"Fatima","wilaya":"Khenchela","specialite":"Ophtalmologie"},
{"id":261,"name":"Hadjadj","surname":"Asma","wilaya":"Bouira","specialite":"Dermatologie"},
{"id":262,"name":"Laouici","surname":"Bilal","wilaya":"Jijel","specialite":"Gastro-entérologie"},
{"id":263,"name":"Djeraba","surname":"Walid","wilaya":"El Tarf","specialite":"Ophtalmologie"},
{"id":264,"name":"Guerrouf","surname":"Hassen","wilaya":"Relizane","specialite":"Endocrinologie"},
{"id":265,"name":"Tahir","surname":"Tarek","wilaya":"El Meniaa","specialite":"Stomatologie"},
{"id":266,"name":"Chelgham","surname":"Zineb","wilaya":"Jijel","specialite":"Néphrologie"},
{"id":267,"name":"Mansouri","surname":"Mohamed","wilaya":"El Tarf","specialite":"Médecine générale"},
{"id":268,"name":"Guerrouf","surname":"Soumia","wilaya":"Ouargla","specialite":"Rhumatologie"},
{"id":269,"name":"Tebboune","surname":"Zineb","wilaya":"El Bayadh","specialite":"Stomatologie"},
{"id":270,"name":"Benali","surname":"Walid","wilaya":"El Meniaa","specialite":"Anesthésie-Réanimation"},
{"id":271,"name":"Haouassi","surname":"Tarek","wilaya":"El Meniaa","specialite":"Médecine légale"},
{"id":272,"name":"Benouaret","surname":"Nadia","wilaya":"Ouargla","specialite":"Médecine du travail"},
{"id":273,"name":"Cherif","surname":"Leila","wilaya":"Ouargla","specialite":"Gynécologie-Obstétrique"},
{"id":274,"name":"Meziane","surname":"Hassen","wilaya":"Aïn Defla","specialite":"Chirurgie cardiaque"},
{"id":275,"name":"Tahir","surname":"Fatima","wilaya":"Relizane","specialite":"Neurologie"},
{"id":276,"name":"Tebboune","surname":"Asma","wilaya":"Djanet","specialite":"Stomatologie"},
{"id":277,"name":"Kaci","surname":"Tarek","wilaya":"Ouargla","specialite":"Gastro-entérologie"},
{"id":278,"name":"Oussalah","surname":"Zineb","wilaya":"Saïda","specialite":"Gynécologie-Obstétrique"},
{"id":279,"name":"Boulahia","surname":"Riad","wilaya":"El Meniaa","specialite":"Rhumatologie"},
{"id":280,"name":"Haouassi","surname":"Yacine","wilaya":"Sidi Bel Abbès","specialite":"Oncologie"},
{"id":281,"name":"Hamidi","surname":"Khaled","wilaya":"El Tarf","specialite":"Neurologie"},
{"id":282,"name":"Meziane","surname":"Leila","wilaya":"Tissemsilt","specialite":"Pneumologie"},
{"id":283,"name":"Benouaret","surname":"Rachid","wilaya":"Béjaïa","specialite":"Rhumatologie"},
{"id":284,"name":"Benouaret","surname":"Nadia","wilaya":"Bordj Badji Mokhtar","specialite":"Médecine générale"},
{"id":285,"name":"Saidani","surname":"Soumia","wilaya":"Aïn Defla","specialite":"Dermatologie"},
{"id":286,"name":"Belhadj","surname":"Hassen","wilaya":"Relizane","specialite":"Hématologie"},
{"id":287,"name":"Remili","surname":"Ahmed","wilaya":"In Guezzam","specialite":"Gastro-entérologie"},
{"id":288,"name":"Haouassi","surname":"Ahmed","wilaya":"Aïn Defla","specialite":"Rhumatologie"},
{"id":289,"name":"Aït Ouyahia","surname":"Rachid","wilaya":"Tissemsilt","specialite":"Anesthésie-Réanimation"},
{"id":290,"name":"Laouici","surname":"Walid","wilaya":"Béjaïa","specialite":"Neurologie"},
{"id":291,"name":"Maamri","surname":"Samira","wilaya":"Khenchela","specialite":"Psychiatrie"},
{"id":292,"name":"Tebboune","surname":"Nadia","wilaya":"Tébessa","specialite":"Néphrologie"},
{"id":293,"name":"Boulahia","surname":"Meriem","wilaya":"Tissemsilt","specialite":"Gastro-entérologie"},
{"id":294,"name":"Maamri","surname":"Rachid","wilaya":"Tissemsilt","specialite":"Radiologie"},
{"id":295,"name":"Hadjadj","surname":"Samir","wilaya":"Khenchela","specialite":"Pneumologie"},
{"id":296,"name":"Zidane","surname":"Rachid","wilaya":"Saïda","specialite":"Pneumologie"},
{"id":297,"name":"Oussalah","surname":"Fatima","wilaya":"Bouira","specialite":"Psychiatrie"},
{"id":298,"name":"Tebboune","surname":"Samira","wilaya":"Aïn Defla","specialite":"Médecine générale"},
{"id":299,"name":"Mansouri","surname":"Ahmed","wilaya":"Alger","specialite":"Médecine interne"},
{"id":300,"name":"Zidane","surname":"Bilal","wilaya":"Ouargla","specialite":"Ophtalmologie"},
{"id": 301, "name": "Touhami", "surname": "", "wilaya": "Saida", "specialite": "Médecine générale"},
 {"id": 302, "name": "Souar", "surname": "", "wilaya": "Saida", "specialite": "Médecine générale"},
    {"id": 303, "name": "Adim", "surname": "", "wilaya": "Saida", "specialite": "Médecine interne"},
    {"id": 304, "name": "Belmahi", "surname": "", "wilaya": "Saida", "specialite": "Neurologie"},
    {"id": 305, "name": "Messaoud", "surname": "", "wilaya": "Saida", "specialite": "Neurologie"},
    {"id":306, "name": "Liazid", "surname": "", "wilaya": "Saida", "specialite": "Pneumologie"},
    {"id": 307, "name": "Hachemi", "surname": "", "wilaya": "Saida", "specialite": "Pneumologie"},
    {"id": 308, "name": "Ammani", "surname": "", "wilaya": "Saida", "specialite": "Pneumologie"},
    {"id":309, "name": "Derkaoui", "surname": "Imane", "wilaya": "Saida", "specialite": "Cardiologie"},
    {"id": 310, "name": "Ali", "surname": "Cherif", "wilaya": "Saida", "specialite": "Cardiologie"},
    {"id": 311, "name": "Belarbi", "surname": "Mohamed", "wilaya": "Saida", "specialite": "Gastro-entérologie"},
    {"id": 312, "name": "Benyoucef", "surname": "Asma", "wilaya": "Saida", "specialite": "Médecine interne"},
    {"id": 313, "name": "Zidani", "surname": "", "wilaya": "Saida", "specialite": "Rhumatologie"},
    {"id": 314, "name": "Medjahed", "surname": "", "wilaya": "Saida", "specialite": "ORL"},
    {"id": 315, "name": "Khelifi", "surname": "Amine", "wilaya": "Oran", "specialite": "Médecine générale"},
    {"id": 316, "name": "Bensalem", "surname": "Nadia", "wilaya": "Oran", "specialite": "Pédiatrie"},
    {"id": 317, "name": "Zerrouki", "surname": "Yacine", "wilaya": "Oran", "specialite": "Cardiologie"},
    {"id": 318, "name": "Mokhtari", "surname": "Sara", "wilaya": "Oran", "specialite": "Gynécologie"},
    {"id": 319, "name": "Haddad", "surname": "Imane", "wilaya": "Oran", "specialite": "Dermatologie"},
    {"id": 320, "name": "Belkacem", "surname": "Rachid", "wilaya": "Oran", "specialite": "Médecine générale"},
    {"id": 321, "name": "Saidi", "surname": "Fouad", "wilaya": "Oran", "specialite": "Orthopédie"},
    {"id": 322, "name": "Benali", "surname": "Lina", "wilaya": "Oran", "specialite": "Ophtalmologie"},
    {"id": 323, "name": "Cherif", "surname": "Omar", "wilaya": "Oran", "specialite": "ORL"},
    {"id": 324, "name": "Guerfi", "surname": "Salma", "wilaya": "Oran", "specialite": "Psychiatrie"},
    {"id": 325, "name": "Tahar", "surname": "Mehdi", "wilaya": "Oran", "specialite": "Médecine générale"},
    {"id": 326, "name": "Benmoussa", "surname": "Khaled", "wilaya": "Oran", "specialite": "Urologie"},
    {"id": 327, "name": "Djeroud", "surname": "Amina", "wilaya": "Oran", "specialite": "Endocrinologie"},
    {"id": 328, "name": "Bouchama", "surname": "Nassim", "wilaya": "Oran", "specialite": "Pédiatrie"},
    {"id": 329, "name": "Fekhar", "surname": "Sofiane", "wilaya": "Oran", "specialite": "Cardiologie"},
    {"id": 330, "name": "Benali", "surname": "Lina", "wilaya": "Tlemcen", "specialite": "Ophtalmologie"},
    {"id": 331, "name": "Cherif", "surname": "Omar", "wilaya": "Tlemcen", "specialite": "ORL"},
{"id": 332, "name": "Guerfi", "surname": "Salma", "wilaya": "Sétif", "specialite": "Psychiatrie"},
{"id":333,"name":"Guerrouf","surname":"Karim","wilaya":"Adrar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":334,"name":"Hamidi","surname":"Karim","wilaya":"Adrar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":335,"name":"Tebboune","surname":"Khaled","wilaya":"Adrar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":336,"name":"Mansouri","surname":"Anis","wilaya":"Adrar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":337,"name":"Kaci","surname":"Meriem","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":338,"name":"Bouras","surname":"Samira","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":339,"name":"Boulahia","surname":"Leila","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":400,"name":"Ferhat","surname":"Samira","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":401,"name":"Kaci","surname":"Zineb","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":402,"name":"Benali","surname":"Dalila","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":403,"name":"Chelgham","surname":"Nadia","wilaya":"Chlef","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":404,"name":"Haouassi","surname":"Rachid","wilaya":"Laghouat","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":405,"name":"Laouici","surname":"Omar","wilaya":"Laghouat","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":406,"name":"Laouici","surname":"Walid","wilaya":"Laghouat","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":407,"name":"Hadjadj","surname":"Fatima","wilaya":"Laghouat","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":408,"name":"Meziane","surname":"Anis","wilaya":"Laghouat","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":409,"name":"Djeraba","surname":"Imane","wilaya":"Oum El Bouaghi","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":410,"name":"Benali","surname":"Yasmine","wilaya":"Oum El Bouaghi","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":411,"name":"Djeraba","surname":"Zineb","wilaya":"Oum El Bouaghi","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":412,"name":"Senhadji","surname":"Ahmed","wilaya":"Batna","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":413,"name":"Laouici","surname":"Rachid","wilaya":"Batna","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":414,"name":"Guerrouf","surname":"Walid","wilaya":"Batna","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":415,"name":"Mansouri","surname":"Fatima","wilaya":"Batna","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":416,"name":"Belhadj","surname":"Samir","wilaya":"Batna","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":417,"name":"Boumediene","surname":"Karima","wilaya":"Béjaïa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":418,"name":"Amrouche","surname":"Yasmine","wilaya":"Béjaïa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":419,"name":"Amrouche","surname":"Nadia","wilaya":"Béjaïa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":420,"name":"Oussalah","surname":"Samira","wilaya":"Béjaïa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":421,"name":"Tebboune","surname":"Walid","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":422,"name":"Hadjadj","surname":"Samir","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":423,"name":"Tahir","surname":"Bilal","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":424,"name":"Belhadj","surname":"Yacine","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":425,"name":"Hadjadj","surname":"Walid","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":426,"name":"Laouici","surname":"Anis","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":427,"name":"Cherif","surname":"Fatima","wilaya":"Biskra","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":428,"name":"Amrouche","surname":"Amina","wilaya":"Béchar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":429,"name":"Boumediene","surname":"Samira","wilaya":"Béchar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":420,"name":"Benouaret","surname":"Leila","wilaya":"Béchar","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":421,"name":"Haouassi","surname":"Bilal","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":422,"name":"Meziane","surname":"Omar","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":423,"name":"Maamri","surname":"Rachid","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":424,"name":"Laouici","surname":"Fatima","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":425,"name":"Guerrouf","surname":"Omar","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":426,"name":"Guerrouf","surname":"Anis","wilaya":"Blida","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":427,"name":"Djeraba","surname":"Yasmine","wilaya":"Bouira","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":428,"name":"Boumediene","surname":"Houria","wilaya":"Bouira","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":429,"name":"Amrouche","surname":"Mohamed","wilaya":"Bouira","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":420,"name":"Benali","surname":"Soumia","wilaya":"Bouira","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":421,"name":"Boulahia","surname":"Asma","wilaya":"Bouira","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":422,"name":"Hadj","surname":"Tarek","wilaya":"Tamanrasset","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":423,"name":"Meziane","surname":"Sofiane","wilaya":"Tamanrasset","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":424,"name":"Maamri","surname":"Omar","wilaya":"Tamanrasset","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":425,"name":"Tahir","surname":"Anis","wilaya":"Tamanrasset","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":426,"name":"Benali","surname":"Mohamed","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":427,"name":"Chelgham","surname":"Yasmine","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":428,"name":"Zidane","surname":"Leila","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":429,"name":"Bouras","surname":"Karima","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":430,"name":"Amrouche","surname":"Samira","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":431,"name":"Boumediene","surname":"Samira","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":432,"name":"Bouras","surname":"Nadia","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":433,"name":"Bouras","surname":"Nadia","wilaya":"Tébessa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":434,"name":"Cherif","surname":"Sofiane","wilaya":"Tlemcen","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":435,"name":"Maamri","surname":"Ahmed","wilaya":"Tlemcen","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":436,"name":"Hadj","surname":"Hassen","wilaya":"Tlemcen","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":437,"name":"Laouici","surname":"Samir","wilaya":"Tlemcen","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":438,"name":"Hadj","surname":"Rachid","wilaya":"Tlemcen","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":439,"name":"Boulahia","surname":"Soumia","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":440,"name":"Amrouche","surname":"Asma","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":441,"name":"Oussalah","surname":"Imane","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":442,"name":"Oussalah","surname":"Dalila","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":443,"name":"Ferhat","surname":"Amina","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":444,"name":"Zidane","surname":"Samira","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":445,"name":"Saidani","surname":"Samira","wilaya":"Tiaret","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":446,"name":"Mansouri","surname":"Hassen","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":447,"name":"Haouassi","surname":"Walid","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":448,"name":"Meziane","surname":"Yacine","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":449,"name":"Laouici","surname":"Tarek","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":450,"name":"Hadj","surname":"Rachid","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":451,"name":"Hadj","surname":"Hassen","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":452,"name":"Maamri","surname":"Yacine","wilaya":"Tizi Ouzou","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":453,"name":"Remili","surname":"Asma","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":454,"name":"Zidane","surname":"Zineb","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":455,"name":"Djeraba","surname":"Samira","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":456,"name":"Chelgham","surname":"Nadia","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":457,"name":"Oussalah","surname":"Leila","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":458,"name":"Amrouche","surname":"Imane","wilaya":"Alger","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":459,"name":"Hadj","surname":"Yacine","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":460,"name":"Laouici","surname":"Ahmed","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":461,"name":"Hadj","surname":"Omar","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":462,"name":"Tebboune","surname":"Khaled","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":463,"name":"Guerrouf","surname":"Walid","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":464,"name":"Hadj","surname":"Rachid","wilaya":"Djelfa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":465,"name":"Remili","surname":"Leila","wilaya":"Jijel","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":466,"name":"Tahir","surname":"Yacine","wilaya":"Sétif","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":467,"name":"Mansouri","surname":"Rachid","wilaya":"Sétif","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":468,"name":"Hadj","surname":"Fatima","wilaya":"Sétif","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":469,"name":"Hadj","surname":"Yacine","wilaya":"Sétif","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":470,"name":"Hadjadj","surname":"Yacine","wilaya":"Sétif","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":471,"name":"Benouaret","surname":"Asma","wilaya":"Saïda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":472,"name":"Saidani","surname":"Amina","wilaya":"Saïda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":473,"name":"Benouaret","surname":"Meriem","wilaya":"Saïda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":474,"name":"Cherif","surname":"Samir","wilaya":"Skikda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":475,"name":"Haouassi","surname":"Riad","wilaya":"Skikda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":476,"name":"Mansouri","surname":"Tarek","wilaya":"Skikda","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":477,"name":"Zidane","surname":"Samira","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":478,"name":"Zidane","surname":"Sonia","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":479,"name":"Saidani","surname":"Meriem","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":480,"name":"Saidani","surname":"Meriem","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":481,"name":"Kaci","surname":"Samira","wilaya":"Sidi Bel Abbès","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":482,"name":"Laouici","surname":"Ahmed","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":483,"name":"Haouassi","surname":"Anis","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":483,"name":"Hamidi","surname":"Khaled","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":484,"name":"Tebboune","surname":"Hassen","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":485,"name":"Hadj","surname":"Anis","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":486,"name":"Hadj","surname":"Khaled","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":487,"name":"Belounis","surname":"Fatima","wilaya":"Annaba","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":488,"name":"Ferhat","surname":"Asma","wilaya":"Guelma","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":489,"name":"Boumediene","surname":"Karima","wilaya":"Guelma","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":490,"name":"Maamri","surname":"Khaled","wilaya":"Constantine","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":491,"name":"Maamri","surname":"Yacine","wilaya":"Constantine","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":492,"name":"Tahir","surname":"Fatima","wilaya":"Constantine","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":493,"name":"Aït Ouyahia","surname":"Imane","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":494,"name":"Ferhat","surname":"Meriem","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":495,"name":"Benouaret","surname":"Yasmine","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":496,"name":"Ferhat","surname":"Meriem","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":497,"name":"Aït Ouyahia","surname":"Asma","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":498,"name":"Chelgham","surname":"Sonia","wilaya":"Médéa","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":499,"name":"Cherif","surname":"Fatima","wilaya":"Mostaganem","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":500,"name":"Senhadji","surname":"Samir","wilaya":"Mostaganem","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":501,"name":"Guerrouf","surname":"Rachid","wilaya":"Mostaganem","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":502,"name":"Haouassi","surname":"Sofiane","wilaya":"Mostaganem","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":503,"name":"Remili","surname":"Zineb","wilaya":"M'Sila","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":504,"name":"Bouras","surname":"Zineb","wilaya":"M'Sila","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":505,"name":"Saidani","surname":"Soumia","wilaya":"M'Sila","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":506,"name":"Hadjadj","surname":"Fatima","wilaya":"Mascara","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":507,"name":"Hadjadj","surname":"Riad","wilaya":"Mascara","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":508,"name":"Mansouri","surname":"Khaled","wilaya":"Mascara","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":509,"name":"Remili","surname":"Asma","wilaya":"Ouargla","specialite":"Chirurgie dentaire","type":"dentiste"},
{"id":510,"name":"Mansouri","surname":"Walid","wilaya":"Oran","specialite":"Chirurgie dentaire","type":"dentiste"},
]
# ════════════════════════════════════════════
# MODELS
# ════════════════════════════════════════════
class User(BaseModel):
    name: str
    surname: str
    email: str
    password: str
    wilaya: str
    role: str = "Patient"
    specialite: Optional[str] = None

class Login(BaseModel):
    email: str
    password: str

class ChatRequest(BaseModel):
    message: str
    patient_id: Optional[int] = None

class RDVCreate(BaseModel):
    patient_id: int
    medecin_id: int
    date_heure: str
    motif: Optional[str] = ""

class DoctorProfile(BaseModel):
    phone: Optional[str] = None
    website: Optional[str] = None
    specialite: Optional[str] = None
    hopital: Optional[str] = None
    bio: Optional[str] = None

class SlotCreate(BaseModel):
    date_heure: str
    duree_minutes: Optional[int] = 30

class SlotBulkCreate(BaseModel):
    slots: List[SlotCreate]

class MessageCreate(BaseModel):
    receiver_id: int
    content: str

class NotificationCreate(BaseModel):
    user_id: int
    message: str
    type: Optional[str] = "info"

# ════════════════════════════════════════════
# DB
# ════════════════════════════════════════════
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "medic"),
    "cursorclass": pymysql.cursors.DictCursor,
    "charset": "utf8mb4",
    "connect_timeout": 10,
    "autocommit": False
}

def get_db():
    return pymysql.connect(**DB_CONFIG)

def init_db():
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                surname VARCHAR(100) DEFAULT '',
                email VARCHAR(255) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                wilaya VARCHAR(100) DEFAULT '',
                role ENUM('Patient','Doctor','Admin') DEFAULT 'Patient',
                specialite VARCHAR(100),
                is_validated TINYINT(1) DEFAULT 1,
                phone VARCHAR(20),
                website VARCHAR(255),
                hopital VARCHAR(255),
                bio TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS medical_files (
                id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL UNIQUE,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rendezvous (
                id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                medecin_id INT NOT NULL,
                date_heure DATETIME NOT NULL,
                motif TEXT,
                statut ENUM('prevu','en_cours','termine','annule') DEFAULT 'prevu',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (medecin_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS disponibilites (
                id INT AUTO_INCREMENT PRIMARY KEY,
                medecin_id INT NOT NULL,
                date_heure DATETIME NOT NULL,
                duree_minutes INT DEFAULT 30,
                est_libre TINYINT(1) DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_slot (medecin_id, date_heure),
                FOREIGN KEY (medecin_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sender_id INT NOT NULL,
                receiver_id INT NOT NULL,
                content TEXT NOT NULL,
                is_read TINYINT(1) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                message TEXT NOT NULL,
                type VARCHAR(50) DEFAULT 'info',
                is_read TINYINT(1) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chatbot_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                user_query TEXT NOT NULL,
                bot_response TEXT,
                detected_speciality VARCHAR(100) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        for col_sql in [
             "ALTER TABLE users ADD COLUMN is_validated TINYINT(1) DEFAULT 1",
             "ALTER TABLE users ADD COLUMN phone VARCHAR(20)",
             "ALTER TABLE users ADD COLUMN website VARCHAR(255)",
             "ALTER TABLE users ADD COLUMN hopital VARCHAR(255)",
             "ALTER TABLE users ADD COLUMN bio TEXT",
             "ALTER TABLE users ADD COLUMN specialite VARCHAR(100)",
        ]:
            try:
                cursor.execute(col_sql)
            except pymysql.err.OperationalError as e:
                if e.args[0] == 1060:
                    pass
                else:
                    print(f"init_db colonne warning: {e}")
        db.commit()
        print("✅ Tables vérifiées / créées")
    except Exception as e:
        db.rollback()
        print(f"❌ init_db erreur critique: {e}")
        raise
    finally:
        db.close()

# ════════════════════════════════════════════
# LANGUAGE DETECTION
# ════════════════════════════════════════════
def detect_language(text: str) -> str:
    if not text or not text.strip():
        return "fr"
    arabic = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
    if arabic >= 2:
        return "ar"
    fr_words = ["je","tu","il","elle","nous","vous","bonjour","salut","douleur",
                "tête","fièvre","toux","mal","ventre","dos","gorge","yeux",
                "dents","nausée","fatigue","rhume","angine","j'ai","c'est","ça",
                "médecin","santé","malade","symptôme","j ai","ca fait","j ai mal"]
    text_lower = text.lower()
    fr_count = sum(1 for w in fr_words if w in text_lower)
    if fr_count >= 1:
        return "fr"
    if any(c.isalpha() for c in text):
        return "en"
    return "fr"

# ════════════════════════════════════════════
# SPECIALITY MAP
# ════════════════════════════════════════════
SPEC_MAP = {
    "Cardiologie":        ["قلب","ألم الصدر","palpitation","douleur thoracique","chest pain","chest","cœur","heart","cardiologie","cardiologue","تسارع القلب","ضربات قلب","heart pain","cardiac","palpitations"],
    "Neurologie":         ["رأس","صداع","دوخة","أعصاب","neurologie","tête","migraine","vertige","dizziness","headache","maux de tête","épilepsie","head","head pain","brain","dizzy","mal à la tête"],
    "Ophtalmologie":      ["عيون","عيني","ophtalmologie","yeux","eyes","vision","vue","œil","myopie","eye","blur","blurry","sight","seeing","can't see","problème de vue"],
    "Dermatologie":       ["جلد","حكة","طفح","dermatologie","peau","skin","bouton","acné","rash","allergie","إكزيما","itching","itch","hives","éruption","démangeaison"],
    "Pédiatrie":          ["أطفال","طفل","رضيع","pédiatrie","enfant","child","bébé","nourrisson","kid","baby","pediatric","mon enfant","ma fille","mon fils"],
    "Gynécologie":        ["نساء","حمل","دورة","gynécologie","grossesse","femme","règles","ovaire","utérus","pregnancy","period","gynecology","enceinte"],
    "Orthopédie":         ["عظام","كسر","قدم","ساق","ركبة","pied","foot","jambe","leg","genou","knee","hanche","orthopédie","os","fracture","cheville","épaule","كتف","bone","ankle","hip","shoulder","wrist","elbow","coude","poignet"],
    "Rhumatologie":       ["مفاصل","ظهر","ألم الظهر","dos","back","rhumatologie","articulation","arthrose","arthrite","رقبة","back pain","joint","joints","neck","lumbar","colonne","lombalgie"],
    "Gastro-entérologie": ["معدة","بطن","كبد","أمعاء","gastro","ventre","estomac","foie","liver","stomach","diarrhée","nausée","vomissement","ألم البطن","غثيان","قولون","diarrhea","nausea","vomit","belly","abdominal","reflux","brûlures"],
    "Pneumologie":        ["رئة","سعال","تنفس","pneumologie","poumon","toux","cough","respiration","asthme","breath","dyspnée","ضيق التنفس","breathing","shortness","lung","asthma","wheeze","essoufflement"],
    "ORL":                ["أنف","حلق","أذن","سماع","ORL","gorge","throat","nez","oreille","ear","nose","rhume","angine","sinusite","زكام","cold","sore throat","tonsil","hearing","nasal","sinus","otite","pharyngite","mal à la gorge"],
    "Médecine générale":  ["حمى","تعب","إرهاق","سخانة","fièvre","fatigue","fever","general","généraliste","طبيب عام","malaise","courbature","tired","weakness","temperature","flu","grippe","exhausted","pas bien","je me sens mal"],
    "Médecine interne":   ["ضغط","سكري","hypertension","diabète","diabetes","pression","interne","cholestérol","tension","blood pressure","sugar","thyroid","glycémie"],
    "Dentiste":           ["أسنان","سن","ضرس","لثة","dentiste","dent","tooth","teeth","douleur dentaire","دواء سن","toothache","dental","gum","cavity","carie","dents","mal aux dents"],
}

def extract_speciality(text: str) -> str:
    tl = text.lower()
    for spec, kws in SPEC_MAP.items():
        for kw in kws:
            if kw.lower() in tl:
                return spec
    return ""

def get_doctors_by_spec(spec: str) -> list:
    results = []
    if not spec:
        return []
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, name, surname, wilaya, specialite,
                COALESCE(phone,'') as phone,
                COALESCE(website,'') as website,
                COALESCE(hopital,'') as hopital
            FROM users WHERE role='Doctor' AND specialite LIKE %s LIMIT 3
        """, (f"%{spec}%",))
        results = list(cursor.fetchall())
    except:
        pass
    finally:
        db.close()
    if not results:
        results = [d for d in DOCTORS_LOCAL if spec.lower() in (d.get("specialite", "")).lower()][:3]
    return results

# ════════════════════════════════════════════
# HELPER — إنشاء إشعار تلقائي
# ════════════════════════════════════════════
def create_notification(db, user_id: int, message: str, notif_type: str = "info"):
    try:
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO notifications (user_id, message, type) VALUES (%s, %s, %s)",
            (user_id, message, notif_type)
        )
    except:
        pass

# ════════════════════════════════════════════
# SYSTEM PROMPT
# ════════════════════════════════════════════
SYSTEM_PROMPT = """You are MediBot, an AI medical assistant for MediConnect Algeria.

## CRITICAL LANGUAGE RULE — ALWAYS FOLLOW:
- User writes in ARABIC (contains ا ب ت ث...) → respond ONLY in Arabic, no French, no English.
- User writes in FRENCH (je, tu, bonjour, mal, douleur, j'ai...) → respond ONLY in French, no Arabic, no English.
- User writes in ENGLISH (I have, my, pain, doctor...) → respond ONLY in English, no Arabic, no French.
- DETECT language from actual characters/words then MATCH it exactly.
- NEVER default to French. NEVER mix languages.

## RESPONSE FORMAT (max 4 lines, plain text, NO markdown, NO lists):
Line 1: Acknowledge the symptom briefly.
Line 2: Recommended medical specialty.
Line 3: Emergency warning if severe (call 14 for severe chest pain).
Line 4: One short encouraging sentence.

## NON-MEDICAL TOPICS:
If the message is NOT about health/body/symptoms/medicine → politely refuse in user's language.

## SPECIALTIES:
eye/vision/blur → Ophtalmologie | throat/ear/nose → ORL | tooth → Dentiste
heart/chest → Cardiologie | cough/breathing/lung → Pneumologie
head/migraine/dizzy → Neurologie | stomach/nausea/vomit → Gastro-entérologie
back/joint/knee/foot/bone/shoulder → Rhumatologie or Orthopédie
child/baby → Pédiatrie | pregnancy → Gynécologie
fever/fatigue/flu/tired → Médecine générale | diabetes/blood pressure → Médecine interne
skin/rash/itch → Dermatologie"""

# ════════════════════════════════════════════
# LOCAL FALLBACK REPLIES
# ════════════════════════════════════════════
def _local_reply(msg: str) -> str:
    lang = detect_language(msg)
    m = msg.lower()
    if lang == "ar":
        if any(k in m for k in ["صداع","رأس","دوخة","شقيقة","دوار"]): return "يبدو أن لديك صداعاً أو دوخة. يُنصح بمراجعة طبيب أعصاب. استرح وتجنب الضوء الساطع. 💙"
        if any(k in m for k in ["قلب","صدر","ضربات","ألم الصدر"]): return "ألم الصدر قد يكون خطيراً — راجع طبيب قلب أو اتصل بـ 14 فوراً إذا كان شديداً. 🚨"
        if any(k in m for k in ["عيون","عيني","نظر","رؤية","بصر"]): return "مشكلة في العيون أو البصر — راجع طبيب عيون. حافظ على صحة عينيك. 💙"
        if any(k in m for k in ["أسنان","سن","ضرس","لثة"]): return "ألم في الأسنان — راجع طبيب أسنان في أقرب وقت. 💙"
        if any(k in m for k in ["حلق","أنف","أذن","زكام","التهاب"]): return "التهاب في الحلق أو الأنف أو الأذن — راجع طبيب أذن وأنف وحنجرة (ORL). 💙"
        if any(k in m for k in ["ظهر","مفاصل","قدم","ساق","ركبة","عظام","كتف"]): return "ألم في المفاصل أو الظهر — راجع أخصائي رومتولوجيا أو جراحة عظام. 💙"
        if any(k in m for k in ["بطن","معدة","غثيان","كبد","قولون"]): return "ألم في البطن أو غثيان — راجع طبيب أمراض الجهاز الهضمي. 💙"
        if any(k in m for k in ["حمى","سخانة","تعب","إرهاق","مرض"]): return "حمى وتعب — راجع طبيب عام. اشرب السوائل وارتاح جيداً. 💙"
        if any(k in m for k in ["سعال","تنفس","رئة","ضيق","ربو"]): return "مشكلة في التنفس أو سعال مستمر — راجع طبيب أمراض الرئة. 💙"
        if any(k in m for k in ["جلد","حكة","طفح","حساسية","بشرة"]): return "مشكلة جلدية — راجع طبيب أمراض الجلد. 💙"
        if any(k in m for k in ["ضغط","سكري","كوليسترول"]): return "مرض مزمن — راجع طبيب الأمراض الباطنية لمتابعة حالتك. 💙"
        return "وصِف أعراضك بشكل أدق لأساعدك بشكل أفضل. أنا هنا للمساعدة. 💙"
    elif lang == "en":
        if any(k in m for k in ["head","headache","migraine","dizzy","dizziness","vertigo"]): return "You seem to have a headache or dizziness. I recommend consulting a neurologist. Rest and stay hydrated. 💙"
        if any(k in m for k in ["chest","heart","cardiac","palpitation","heart pain"]): return "Chest pain can be serious — consult a cardiologist or call emergency services immediately if severe. 🚨"
        if any(k in m for k in ["eye","vision","blur","blurry","sight","seeing","can't see"]): return "You seem to have an eye or vision problem. I recommend seeing an ophthalmologist. 💙"
        if any(k in m for k in ["tooth","teeth","dental","toothache","gum","cavity"]): return "Dental pain — please see a dentist as soon as possible. 💙"
        if any(k in m for k in ["throat","ear","nose","cold","sinus","tonsil","sore throat","nasal"]): return "Throat, ear or nasal issue — consult an ENT specialist. 💙"
        if any(k in m for k in ["back","joint","knee","foot","ankle","bone","shoulder","wrist","hip","elbow"]): return "Joint or back pain — consult a rheumatologist or orthopedic surgeon. 💙"
        if any(k in m for k in ["stomach","belly","nausea","vomit","liver","diarrhea","abdominal","reflux"]): return "Stomach or abdominal issue — consult a gastroenterologist. Avoid fatty foods and stay hydrated. 💙"
        if any(k in m for k in ["fever","tired","fatigue","flu","temperature","weakness","sick","ill","not well"]): return "Fever or fatigue — consult a general practitioner. Rest well and drink plenty of fluids. 💙"
        if any(k in m for k in ["cough","breathing","breath","lung","asthma","wheeze","shortness"]): return "Breathing or lung issue — consult a pulmonologist. 💙"
        if any(k in m for k in ["skin","rash","itch","acne","hives","allergy"]): return "Skin issue — consult a dermatologist. 💙"
        if any(k in m for k in ["baby","child","kid","pediatric"]): return "For children's health — consult a pediatrician. 💙"
        if any(k in m for k in ["diabetes","blood pressure","hypertension","thyroid","sugar","cholesterol"]): return "Chronic condition — consult an internal medicine specialist. 💙"
        return "Please describe your symptoms more precisely so I can guide you better. I'm here to help. 💙"
    else:
        if any(k in m for k in ["gorge","rhume","angine","nez","oreille","sinusite","otite","pharyngite","mal à la gorge"]): return "Irritation de la gorge ou sinusite — consultez un médecin ORL. Hydratez-vous bien. 💙"
        if any(k in m for k in ["dos","articulation","genou","pied","cheville","os","épaule","hanche","coude","poignet","lombalgie","colonne"]): return "Douleur articulaire ou dorsale — consultez un rhumatologue ou orthopédiste. 💙"
        if any(k in m for k in ["tête","migraine","vertige","mal de tête","dizziness"]): return "Maux de tête ou vertiges — consultez un neurologue. Reposez-vous dans un endroit calme. 💙"
        if any(k in m for k in ["ventre","nausée","vomit","estomac","foie","diarrhée","reflux","brûlures"]): return "Douleur abdominale ou nausée — consultez un gastro-entérologue. Évitez les aliments gras. 💙"
        if any(k in m for k in ["fièvre","fatigue","courbature","malaise","grippe","pas bien","je me sens mal"]): return "Fièvre ou fatigue — consultez un médecin généraliste. Hydratez-vous bien. 💙"
        if any(k in m for k in ["cœur","thoracique","palpitation","douleur thoracique"]): return "Douleur thoracique — consultez un cardiologue ou appelez le 14 si intense. 🚨"
        if any(k in m for k in ["toux","poumon","respiration","souffle","asthme","essoufflement"]): return "Problème respiratoire — consultez un pneumologue. 💙"
        if any(k in m for k in ["dent","dentaire","molaire","gencive","mal aux dents","carie"]): return "Douleur dentaire — consultez un dentiste rapidement. 💙"
        if any(k in m for k in ["yeux","vue","vision","œil","myopie","flou"]): return "Problème visuel — consultez un ophtalmologue. 💙"
        if any(k in m for k in ["peau","bouton","démangeaison","éruption","allergie","acné"]): return "Problème cutané — consultez un dermatologue. 💙"
        if any(k in m for k in ["diabète","tension","hypertension","cholestérol","glycémie"]): return "Maladie chronique — consultez un médecin interniste. 💙"
        if any(k in m for k in ["enfant","bébé","nourrisson","mon fils","ma fille","mon enfant"]): return "Pour la santé de votre enfant — consultez un pédiatre. 💙"
        if any(k in m for k in ["enceinte","grossesse","règles"]): return "Question de santé féminine — consultez un gynécologue. 💙"
        return "Décrivez vos symptômes plus précisément pour que je puisse vous orienter. 💙"

# ════════════════════════════════════════════
# PAGES HTML
# ════════════════════════════════════════════
@app.get("/", response_class=HTMLResponse)
def home():
    try:
        with open("pr.html", "r", encoding="utf-8") as f: return f.read()
    except: return "<h1>pr.html manquant</h1>"

@app.get("/patient", response_class=HTMLResponse)
def patient_page():
    try:
        with open("patient.html", "r", encoding="utf-8") as f: return f.read()
    except: return "<h1>patient.html manquant</h1>"

@app.get("/medecin", response_class=HTMLResponse)
def medecin_page():
    try:
        with open("medecin.html", "r", encoding="utf-8") as f: return f.read()
    except: return "<h1>medecin.html manquant</h1>"

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    try:
        with open("admin.html", "r", encoding="utf-8") as f: return f.read()
    except: return "<h1>admin.html manquant</h1>"

# ════════════════════════════════════════════
# AUTH
# ════════════════════════════════════════════
@app.get("/me")
def get_me(current_user=Depends(get_current_user)):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, name, surname, email, wilaya, role, specialite FROM users WHERE id=%s",
            (int(current_user["sub"]),)
        )
        user = cursor.fetchone()
        if not user:
            raise HTTPException(404, "Utilisateur introuvable")
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        db.close()

@app.post("/register")
def register(user: User):
    if user.role == "Doctor" and not user.specialite:
        raise HTTPException(400, "التخصص الطبي إجباري للأطباء")
    if len(user.password) < 6:
        raise HTTPException(400, "كلمة المرور يجب أن تكون 6 أحرف على الأقل")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT id FROM users WHERE email=%s", (user.email,))
        if cursor.fetchone():
            raise HTTPException(400, "البريد الإلكتروني مستخدم مسبقاً")
        hashed = pwd_context.hash(user.password)
        role = user.role if user.role in ["Patient", "Doctor", "Admin"] else "Patient"
        cursor.execute("""
            INSERT INTO users (name, surname, email, password, wilaya, role, specialite)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (user.name, user.surname, user.email, hashed, user.wilaya, role, user.specialite))
        new_id = cursor.lastrowid
        if role == "Patient":
            try:
                cursor.execute("INSERT INTO medical_files (patient_id) VALUES (%s)", (new_id,))
            except:
                pass
        create_notification(db, new_id, f"Bienvenue sur MediConnect, {user.name} !", "success")
        db.commit()
        token = create_token(new_id, role)
        return {
            "message": "تم إنشاء الحساب",
            "token": token,
            "user": {
                "id": new_id, "name": user.name, "surname": user.surname,
                "email": user.email, "wilaya": user.wilaya,
                "role": role, "specialite": user.specialite
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        db.close()

@app.post("/login")
def login(data: Login):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (data.email,))
        user = cursor.fetchone()
        if user and pwd_context.verify(data.password, user["password"]):
            token = create_token(user["id"], user["role"])
            user.pop("password", None)
            return {"message": "تم تسجيل الدخول", "token": token, "user": user}
        raise HTTPException(401, "البريد أو كلمة المرور غير صحيحة")
    finally:
        db.close()

@app.post("/logout")
def logout(current_user=Depends(get_current_user)):
    return {"message": "تم تسجيل الخروج بنجاح"}

# ════════════════════════════════════════════
# DOCTORS — public
# ════════════════════════════════════════════
@app.get("/doctors")
def get_doctors(
    q: Optional[str] = Query(None),
    wilaya: Optional[str] = Query(None),
    specialite: Optional[str] = Query(None)
):
    db_results = []
    db = get_db()
    try:
        cursor = db.cursor()
        sql = """
            SELECT id, name, surname, wilaya, specialite,
                COALESCE(phone,'') as phone,
                COALESCE(website,'') as website,
                COALESCE(hopital,'') as hopital
            FROM users WHERE role='Doctor'
        """
        params = []
        if q:
            sql += " AND (name LIKE %s OR surname LIKE %s OR specialite LIKE %s OR wilaya LIKE %s)"
            like = f"%{q}%"
            params += [like, like, like, like]
        if wilaya:
            sql += " AND wilaya LIKE %s"
            params.append(f"%{wilaya}%")
        if specialite:
            sql += " AND specialite LIKE %s"
            params.append(f"%{specialite}%")
        sql += " ORDER BY name LIMIT 100"
        cursor.execute(sql, params)
        db_results = list(cursor.fetchall())
    except:
        pass
    finally:
        db.close()

    db_names = {f"{r['name'].lower()} {r['surname'].lower()}" for r in db_results}
    local_filtered = DOCTORS_LOCAL
    if q:
        ql = q.lower()
        local_filtered = [d for d in local_filtered if
            ql in d["name"].lower() or ql in d["surname"].lower() or
            ql in (d.get("specialite", "")).lower() or ql in d["wilaya"].lower()]
    if wilaya:
        local_filtered = [d for d in local_filtered if wilaya.lower() in d["wilaya"].lower()]
    if specialite:
        local_filtered = [d for d in local_filtered if specialite.lower() in (d.get("specialite", "")).lower()]
    for ld in local_filtered:
        key = f"{ld['name'].lower()} {ld['surname'].lower()}"
        if key not in db_names:
            db_results.append(ld)
    return db_results

# ════════════════════════════════════════════
# DISPONIBILITÉS (CRÉNEAUX)
# ════════════════════════════════════════════
@app.get("/doctor/slots/{doctor_id}")
def get_doctor_slots(doctor_id: int, date: Optional[str] = Query(None)):
    db = get_db()
    try:
        cursor = db.cursor()
        if date:
            cursor.execute("""
                SELECT id, date_heure, duree_minutes, est_libre
                FROM disponibilites
                WHERE medecin_id=%s AND DATE(date_heure)=%s
                ORDER BY date_heure
            """, (doctor_id, date))
        else:
            cursor.execute("""
                SELECT id, date_heure, duree_minutes, est_libre
                FROM disponibilites
                WHERE medecin_id=%s AND date_heure >= NOW()
                ORDER BY date_heure LIMIT 30
            """, (doctor_id,))
        return cursor.fetchall()
    except:
        return []
    finally:
        db.close()

@app.post("/doctor/slots")
def add_doctor_slots(data: SlotBulkCreate, current_user=Depends(require_role("Doctor"))):
    doctor_id = int(current_user["sub"])
    db = get_db()
    try:
        cursor = db.cursor()
        added = 0
        for slot in data.slots:
            try:
                cursor.execute("""
                    INSERT INTO disponibilites (medecin_id, date_heure, duree_minutes, est_libre)
                    VALUES (%s, %s, %s, 1)
                    ON DUPLICATE KEY UPDATE duree_minutes=VALUES(duree_minutes)
                """, (doctor_id, slot.date_heure, slot.duree_minutes))
                added += 1
            except:
                pass
        db.commit()
        return {"message": f"{added} créneau(x) ajouté(s)", "success": True}
    finally:
        db.close()

@app.delete("/doctor/slots/{slot_id}")
def delete_slot(slot_id: int, current_user=Depends(require_role("Doctor"))):
    doctor_id = int(current_user["sub"])
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("DELETE FROM disponibilites WHERE id=%s AND medecin_id=%s", (slot_id, doctor_id))
        db.commit()
        return {"message": "Créneau supprimé", "success": True}
    finally:
        db.close()

# ════════════════════════════════════════════
# CHAT
# ════════════════════════════════════════════
@app.post("/chat")
async def chat(req: ChatRequest, current_user=Depends(get_current_user_optional)):
    lang = detect_language(req.message)
    spec = extract_speciality(req.message)
    suggested = get_doctors_by_spec(spec) if spec else []

    if groq_client:
        try:
            lang_hint = {
                "ar": "IMPORTANT: Respond ONLY in Arabic (العربية). No French. No English.",
                "fr": "IMPORTANT: Respond ONLY in French (français). No Arabic. No English.",
                "en": "IMPORTANT: Respond ONLY in English. No Arabic. No French.",
            }.get(lang, "")
            augmented = f"{lang_hint}\n\nUser: {req.message}"
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": augmented}
                ],
                max_tokens=220,
                temperature=0.25,
            )
            reply = response.choices[0].message.content.strip()
            spec2 = extract_speciality(req.message + " " + reply)
            if spec2 and not suggested:
                suggested = get_doctors_by_spec(spec2)
        except Exception as e:
            em = str(e)
            if "429" in em:
                reply = {"ar": "انتظر لحظة ثم أعد المحاولة.", "fr": "Patientez un instant.", "en": "Please wait a moment."}.get(lang, "Please wait.")
            else:
                reply = _local_reply(req.message)
    else:
        reply = _local_reply(req.message)

    patient_id = req.patient_id or (int(current_user["sub"]) if current_user else None)
    if patient_id and patient_id > 0:
        db = get_db()
        try:
            cursor = db.cursor()
            cursor.execute("""
                INSERT INTO chatbot_history (patient_id, user_query, bot_response, detected_speciality)
                VALUES (%s, %s, %s, %s)
            """, (patient_id, req.message, reply, spec or "غير محدد"))
            db.commit()
        except:
            pass
        finally:
            db.close()

    return {"reply": reply, "suggested_doctors": suggested}

# ════════════════════════════════════════════
# PATIENT ENDPOINTS
# ════════════════════════════════════════════
@app.get("/patient/rendezvous/{patient_id}")
def get_patient_rdv(patient_id: int, current_user=Depends(get_current_user)):
    if current_user["role"] == "Patient" and int(current_user["sub"]) != patient_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT r.*,
                CONCAT(u.name,' ',u.surname) as medecin_name,
                COALESCE(u.specialite,'') as medecin_spec
            FROM rendezvous r
            LEFT JOIN users u ON u.id=r.medecin_id
            WHERE r.patient_id=%s
            ORDER BY r.date_heure DESC
        """, (patient_id,))
        return cursor.fetchall()
    except:
        return []
    finally:
        db.close()

@app.post("/patient/rendezvous")
def create_patient_rdv(rdv: RDVCreate, current_user=Depends(get_current_user)):
    if current_user["role"] == "Patient" and int(current_user["sub"]) != rdv.patient_id:
        raise HTTPException(403, "Accès refusé")
    if rdv.medecin_id < 0:
        return {"message": "هذا الطبيب غير مسجل في المنصة. يرجى الاتصال به مباشرة.", "id": None, "success": False}
    db = get_db()
    try:
        cursor = db.cursor()
        # منع الحجز المزدوج (race condition)
        cursor.execute("""
            SELECT id FROM disponibilites
            WHERE medecin_id=%s AND date_heure=%s AND est_libre=1
            FOR UPDATE
        """, (rdv.medecin_id, rdv.date_heure))
        cursor.execute("""
            INSERT INTO rendezvous (patient_id, medecin_id, date_heure, motif, statut)
            VALUES (%s, %s, %s, %s, 'prevu')
        """, (rdv.patient_id, rdv.medecin_id, rdv.date_heure, rdv.motif))
        rdv_id = cursor.lastrowid
        cursor.execute("""
            UPDATE disponibilites SET est_libre=0
            WHERE medecin_id=%s AND date_heure=%s
        """, (rdv.medecin_id, rdv.date_heure))
        create_notification(db, rdv.patient_id, f"Votre rendez-vous du {rdv.date_heure[:16]} a été confirmé.", "success")
        create_notification(db, rdv.medecin_id, f"Nouveau rendez-vous le {rdv.date_heure[:16]}. Motif: {rdv.motif or 'Non précisé'}.", "info")
        db.commit()
        return {"message": "تم حجز الموعد", "id": rdv_id, "success": True}
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        db.close()

# ════════════════════════════════════════════
# DOCTOR ENDPOINTS
# ════════════════════════════════════════════
@app.get("/doctor/profile/{doctor_id}")
def get_doctor_profile(doctor_id: int, current_user=Depends(get_current_user)):
    if current_user["role"] not in ["Doctor", "Admin"]:
        raise HTTPException(403, "Accès refusé")
    if current_user["role"] == "Doctor" and int(current_user["sub"]) != doctor_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, name, surname, email, wilaya, specialite,
                COALESCE(phone,'') as phone, COALESCE(website,'') as website,
                COALESCE(hopital,'') as hopital, COALESCE(bio,'') as bio
            FROM users WHERE id=%s
        """, (doctor_id,))
        doc = cursor.fetchone()
        if not doc:
            raise HTTPException(404, "Médecin introuvable")
        return doc
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        db.close()

@app.put("/doctor/profile/{doctor_id}")
def update_doctor_profile(doctor_id: int, profile: DoctorProfile, current_user=Depends(require_role("Doctor"))):
    if int(current_user["sub"]) != doctor_id:
        raise HTTPException(403, "Vous ne pouvez modifier que votre propre profil")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            UPDATE users SET phone=%s, website=%s, specialite=%s, hopital=%s, bio=%s WHERE id=%s
        """, (profile.phone, profile.website, profile.specialite, profile.hopital, profile.bio, doctor_id))
        db.commit()
        return {"message": "Profil mis à jour avec succès", "success": True}
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        db.close()

@app.get("/doctor/patients/{doctor_id}")
def get_doctor_patients(doctor_id: int, current_user=Depends(get_current_user)):
    if current_user["role"] not in ["Doctor", "Admin"]:
        raise HTTPException(403, "Accès refusé")
    if current_user["role"] == "Doctor" and int(current_user["sub"]) != doctor_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT DISTINCT u.id, u.name, u.surname, u.email, u.wilaya
            FROM rendezvous r JOIN users u ON u.id=r.patient_id WHERE r.medecin_id=%s
        """, (doctor_id,))
        return cursor.fetchall()
    except:
        return []
    finally:
        db.close()

@app.get("/doctor/rendezvous/{doctor_id}")
def get_doctor_rdv(doctor_id: int, current_user=Depends(get_current_user)):
    if current_user["role"] not in ["Doctor", "Admin"]:
        raise HTTPException(403, "Accès refusé")
    if current_user["role"] == "Doctor" and int(current_user["sub"]) != doctor_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT r.*, CONCAT(u.name,' ',u.surname) as patient_name
            FROM rendezvous r LEFT JOIN users u ON u.id=r.patient_id
            WHERE r.medecin_id=%s ORDER BY r.date_heure DESC
        """, (doctor_id,))
        return cursor.fetchall()
    except:
        return []
    finally:
        db.close()

@app.post("/doctor/rendezvous")
def create_doctor_rdv(rdv: RDVCreate, current_user=Depends(require_role("Doctor"))):
    if int(current_user["sub"]) != rdv.medecin_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO rendezvous (patient_id, medecin_id, date_heure, motif, statut)
            VALUES (%s, %s, %s, %s, 'prevu')
        """, (rdv.patient_id, rdv.medecin_id, rdv.date_heure, rdv.motif))
        rdv_id = cursor.lastrowid
        create_notification(db, rdv.patient_id, f"Le médecin a planifié un rendez-vous le {rdv.date_heure[:16]}.", "info")
        db.commit()
        return {"message": "تم الحجز", "id": rdv_id, "success": True}
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        db.close()

# ════════════════════════════════════════════
# MESSAGERIE
# ════════════════════════════════════════════
@app.get("/messages/{user_id}")
def get_messages(user_id: int, current_user=Depends(get_current_user)):
    if int(current_user["sub"]) != user_id and current_user["role"] != "Admin":
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT m.*, CONCAT(u.name,' ',u.surname) as sender_name, u.role as sender_role
            FROM messages m JOIN users u ON u.id=m.sender_id
            WHERE m.receiver_id=%s ORDER BY m.created_at DESC LIMIT 50
        """, (user_id,))
        msgs = list(cursor.fetchall())
        count = sum(1 for m in msgs if not m["is_read"])
        cursor.execute("UPDATE messages SET is_read=1 WHERE receiver_id=%s AND is_read=0", (user_id,))
        db.commit()
        return {"messages": msgs, "count": count}
    except:
        return {"messages": [], "count": 0}
    finally:
        db.close()

@app.post("/messages")
def send_message(data: MessageCreate, current_user=Depends(get_current_user)):
    sender_id = int(current_user["sub"])
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT id, name FROM users WHERE id=%s", (data.receiver_id,))
        receiver = cursor.fetchone()
        if not receiver:
            raise HTTPException(404, "Destinataire introuvable")
        cursor.execute("INSERT INTO messages (sender_id, receiver_id, content) VALUES (%s, %s, %s)",
                       (sender_id, data.receiver_id, data.content))
        cursor.execute("SELECT name FROM users WHERE id=%s", (sender_id,))
        sender = cursor.fetchone()
        create_notification(db, data.receiver_id,
            f"Nouveau message de {sender['name'] if sender else 'un utilisateur'}.", "message")
        db.commit()
        return {"message": "Message envoyé", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        db.close()

@app.get("/messages/conversation/{user1}/{user2}")
def get_conversation(user1: int, user2: int, current_user=Depends(get_current_user)):
    uid = int(current_user["sub"])
    if uid not in [user1, user2] and current_user["role"] != "Admin":
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT m.*, CONCAT(u.name,' ',u.surname) as sender_name
            FROM messages m JOIN users u ON u.id=m.sender_id
            WHERE (m.sender_id=%s AND m.receiver_id=%s) OR (m.sender_id=%s AND m.receiver_id=%s)
            ORDER BY m.created_at ASC LIMIT 100
        """, (user1, user2, user2, user1))
        msgs = list(cursor.fetchall())
        cursor.execute("UPDATE messages SET is_read=1 WHERE sender_id=%s AND receiver_id=%s AND is_read=0", (user2, uid))
        db.commit()
        return msgs
    except:
        return []
    finally:
        db.close()

# ════════════════════════════════════════════
# NOTIFICATIONS
# ════════════════════════════════════════════
@app.get("/notifications/{user_id}")
def get_notifications(user_id: int, current_user=Depends(get_current_user)):
    if int(current_user["sub"]) != user_id and current_user["role"] != "Admin":
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 20", (user_id,))
        notifs = list(cursor.fetchall())
        count = sum(1 for n in notifs if not n["is_read"])
        return {"notifications": notifs, "count": count}
    except:
        return {"notifications": [], "count": 0}
    finally:
        db.close()

@app.put("/notifications/read/{user_id}")
def mark_notifications_read(user_id: int, current_user=Depends(get_current_user)):
    if int(current_user["sub"]) != user_id:
        raise HTTPException(403, "Accès refusé")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("UPDATE notifications SET is_read=1 WHERE user_id=%s", (user_id,))
        db.commit()
        return {"success": True}
    except:
        return {"success": False}
    finally:
        db.close()

# ════════════════════════════════════════════
# ADMIN ENDPOINTS
# ════════════════════════════════════════════
@app.get("/admin/stats")
def admin_stats(current_user=Depends(require_role("Admin"))):
    db = get_db()
    try:
        cursor = db.cursor()
        def cnt(sql, p=()):
            try:
                cursor.execute(sql, p)
                r = cursor.fetchone()
                return r["cnt"] if r else 0
            except: return 0
        users_m, rdv_m, roles, recent = [], [], [], []
        try:
            cursor.execute("SELECT DATE_FORMAT(created_at,'%Y-%m') as month, COUNT(*) as cnt FROM users GROUP BY month ORDER BY month DESC LIMIT 6")
            users_m = list(cursor.fetchall())
        except: pass
        try:
            cursor.execute("SELECT DATE_FORMAT(date_heure,'%Y-%m') as month, COUNT(*) as cnt FROM rendezvous GROUP BY month ORDER BY month DESC LIMIT 6")
            rdv_m = list(cursor.fetchall())
        except: pass
        try:
            cursor.execute("SELECT role, COUNT(*) as cnt FROM users GROUP BY role")
            roles = list(cursor.fetchall())
        except: pass
        try:
            cursor.execute("SELECT id, name, surname, role, created_at FROM users ORDER BY id DESC LIMIT 8")
            recent = list(cursor.fetchall())
        except: pass
        return {
            "total_users":    cnt("SELECT COUNT(*) as cnt FROM users"),
            "total_doctors":  cnt("SELECT COUNT(*) as cnt FROM users WHERE role='Doctor'"),
            "total_patients": cnt("SELECT COUNT(*) as cnt FROM users WHERE role='Patient'"),
            "total_rdv":      cnt("SELECT COUNT(*) as cnt FROM rendezvous"),
            "total_chats":    cnt("SELECT COUNT(*) as cnt FROM chatbot_history"),
            "pending_doctors": cnt("SELECT COUNT(*) as cnt FROM users WHERE role='Doctor' AND COALESCE(is_validated,1)=0"),
            "users_monthly": users_m, "rdv_monthly": rdv_m,
            "roles_dist": roles, "recent_users": recent
        }
    finally:
        db.close()

@app.get("/admin/doctors")
def admin_doctors(current_user=Depends(require_role("Admin"))):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, name, surname, email, wilaya, specialite,
                COALESCE(is_validated,1) as is_validated,
                COALESCE(hopital,'') as hopital, created_at
            FROM users WHERE role='Doctor' ORDER BY id DESC
        """)
        return list(cursor.fetchall())
    finally:
        db.close()

@app.get("/admin/patients")
def admin_patients(current_user=Depends(require_role("Admin"))):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT id, name, surname, email, wilaya, created_at FROM users WHERE role='Patient' ORDER BY id DESC")
        return list(cursor.fetchall())
    finally:
        db.close()

@app.get("/admin/users")
def admin_users(current_user=Depends(require_role("Admin"))):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT id, name, surname, email, wilaya, role, created_at FROM users ORDER BY id DESC")
        return list(cursor.fetchall())
    finally:
        db.close()

@app.post("/admin/validate-doctor/{did}")
def validate_doctor(did: int, current_user=Depends(require_role("Admin"))):
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("UPDATE users SET is_validated=1 WHERE id=%s AND role='Doctor'", (did,))
        create_notification(db, did, "Votre compte médecin a été validé. Vous pouvez maintenant recevoir des rendez-vous.", "success")
        db.commit()
        return {"message": "تم التحقق", "success": True}
    finally:
        db.close()

@app.delete("/admin/delete-user/{uid}")
def delete_user(uid: int, current_user=Depends(require_role("Admin"))):
    if uid == int(current_user["sub"]):
        raise HTTPException(400, "لا يمكنك حذف حسابك الخاص")
    db = get_db()
    try:
        cursor = db.cursor()
        cursor.execute("DELETE FROM users WHERE id=%s", (uid,))
        db.commit()
        return {"message": "تم الحذف", "success": True}
    finally:
        db.close()

# ════════════════════════════════════════════
# STARTUP
# ════════════════════════════════════════════
@app.on_event("startup")
def startup():
    try:
        init_db()
        print("✅ Base de données initialisée")
    except Exception as e:
        print(f"❌ Erreur critique au démarrage DB: {e}")
        raise