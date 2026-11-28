import os, json, re, secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from contextlib import asynccontextmanager
import jwt, httpx
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, JSON, select, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from sqlalchemy.exc import IntegrityError

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+psycopg://academy:academy@localhost:5432/academy')
SECRET = os.getenv('JWT_SECRET', '')
if len(SECRET) < 32 or SECRET.startswith('replace-with-'):
    raise RuntimeError('Set JWT_SECRET to at least 32 random characters in backend/.env')
engine = create_engine(DATABASE_URL, pool_pre_ping=True, **({'connect_args': {'check_same_thread': False}} if DATABASE_URL.startswith('sqlite') else {}))
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
class Progress(Base):
    __tablename__ = 'progress'
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    revision: Mapped[int] = mapped_column(default=0, nullable=False)
    __mapper_args__ = {'version_id_col': revision}

CURRICULUM = json.loads((Path(__file__).parent / 'curriculum.json').read_text(encoding='utf-8'))
ph = PasswordHasher()
DUMMY_HASH = ph.hash(secrets.token_urlsafe(32))
security = HTTPBearer(auto_error=False)

def db():
    with SessionLocal() as session: yield session

def current_user(auth: HTTPAuthorizationCredentials | None = Depends(security), session: Session = Depends(db)):
    if not auth: raise HTTPException(401, 'Sign in first')
    try:
        claims = jwt.decode(auth.credentials, SECRET, algorithms=['HS256'], audience='academy', issuer='academy', options={'require':['exp','sub','iat']})
        user = session.get(User, int(claims['sub']))
    except (jwt.InvalidTokenError, ValueError, TypeError): raise HTTPException(401, 'Invalid or expired session')
    if not user: raise HTTPException(401, 'Invalid session')
    return user

def token(user):
    now = datetime.now(timezone.utc)
    return {'token': jwt.encode({'sub':str(user.id),'iat':now,'exp':now+timedelta(hours=8),'iss':'academy','aud':'academy'}, SECRET, algorithm='HS256'), 'user': {'name':user.name,'email':user.email}}

class Credentials(BaseModel):
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=8,max_length=128)
class Register(Credentials):
    name: str = Field(min_length=1,max_length=80)
class Entry(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=1,max_length=200)
    detail: str = Field(default='',max_length=4000)
    status: Literal['Planned','In progress','Done'] = 'Planned'
    amount: float = Field(default=0,ge=0,le=10000000)
class StudyLog(BaseModel):
    date: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    minutes: int = Field(ge=1,le=1440)
    notes: str = Field(default='',max_length=2000)
class State(BaseModel):
    completed: list[int] = Field(default_factory=list,max_length=30)
    quiz_scores: dict[str,int] = Field(default_factory=dict,max_length=40)
    logs: list[StudyLog] = Field(default_factory=list,max_length=500)
    entries: dict[Literal['projects','certifications','freelance','academics','career'],list[Entry]] = Field(default_factory=dict)
    diagnostic: int | None = Field(default=None,ge=0,le=18)
    notes: dict[str,str] = Field(default_factory=dict,max_length=30)
    revision: int = Field(default=0,ge=0)
class Submission(BaseModel):
    answers: list[int] = Field(max_length=30)
class TutorQuestion(BaseModel):
    question: str = Field(min_length=1,max_length=5000)
    lesson: int = Field(default=1,ge=1,le=30)

def state_for(session,user):
    p = session.get(Progress,user.id)
    if not p:
        p=Progress(user_id=user.id,data={}); session.add(p); session.commit()
    return p

def state_json(p): return State(**p.data, revision=p.revision).model_dump()

def public_quiz(q): return [{'question': x['question'], 'options': x['options']} for x in q]

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
app = FastAPI(title='AI Engineering Academy',version='1.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080').split(','),allow_methods=['GET','POST','PUT'],allow_headers=['Authorization','Content-Type'])

@app.get('/api/health')
def health(): return {'status':'ok'}
@app.post('/api/auth/register',status_code=201)
def register(body:Register,session:Session=Depends(db)):
    email=body.email.strip().lower(); name=body.name.strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or not name: raise HTTPException(422,'Enter a valid name and email')
    user=User(name=name,email=email,password_hash=ph.hash(body.password)); session.add(user)
    try:
        session.flush(); session.add(Progress(user_id=user.id,data={})); session.commit()
    except IntegrityError:
        session.rollback(); raise HTTPException(409,'Email already registered')
    return token(user)
@app.post('/api/auth/login')
def login(body:Credentials,session:Session=Depends(db)):
    user=session.scalar(select(User).where(User.email==body.email.strip().lower()))
    try: valid=ph.verify(user.password_hash if user else DUMMY_HASH,body.password)
    except (VerifyMismatchError,VerificationError): valid=False
    if not user or not valid: raise HTTPException(401,'Invalid email or password')
    return token(user)
@app.get('/api/me')
def me(user:User=Depends(current_user)): return {'name':user.name,'email':user.email}
@app.get('/api/curriculum')
def curriculum(user:User=Depends(current_user)):
    return {**CURRICULUM,'diagnostic':public_quiz(CURRICULUM['diagnostic']), 'lessons':[{**l,'quiz':public_quiz(l['quiz'])} for l in CURRICULUM['lessons']]}
@app.get('/api/state')
def get_state(user:User=Depends(current_user),session:Session=Depends(db)):
    return state_json(state_for(session,user))
@app.put('/api/state')
def save_state(body:State,user:User=Depends(current_user),session:Session=Depends(db)):
    from sqlalchemy.orm.exc import StaleDataError
    p=state_for(session,user)
    if body.revision!=p.revision: raise HTTPException(409,'Progress changed in another tab. Reload before saving.')
    if any(i not in range(1,31) for i in body.completed): raise HTTPException(422,'Invalid lesson number')
    if any(len(v)>200 for v in body.entries.values()) or any(len(v)>10000 for v in body.notes.values()): raise HTTPException(422,'Tracker or note limit exceeded')
    old=state_json(p)
    data=body.model_dump(exclude={'revision','quiz_scores','diagnostic'})
    data['quiz_scores']=old['quiz_scores']; data['diagnostic']=old['diagnostic']
    data['completed']=sorted(set(data['completed']))
    p.data=data
    try: session.commit()
    except StaleDataError: session.rollback(); raise HTTPException(409,'Progress changed; reload before saving.')
    return state_json(p)
@app.post('/api/quiz/{quiz_id}')
def grade(quiz_id:str,body:Submission,user:User=Depends(current_user),session:Session=Depends(db)):
    from sqlalchemy.orm.exc import StaleDataError
    if quiz_id=='diagnostic': quiz=CURRICULUM['diagnostic']
    else:
        lesson=next((l for l in CURRICULUM['lessons'] if str(l['day'])==quiz_id),None)
        if not lesson: raise HTTPException(404,'Quiz not found')
        quiz=lesson['quiz']
    if len(body.answers)!=len(quiz) or any(a<0 or a>=len(q['options']) for a,q in zip(body.answers,quiz)): raise HTTPException(422,'Answer every question')
    feedback=[{'correct':a==q['answer'],'answer':q['options'][q['answer']],'explanation':q['explanation']} for a,q in zip(body.answers,quiz)]
    score=sum(f['correct'] for f in feedback); p=state_for(session,user); data=state_json(p); data.pop('revision')
    if quiz_id=='diagnostic': data['diagnostic']=score
    else: data['quiz_scores'][quiz_id]=max(score,data['quiz_scores'].get(quiz_id,0))
    p.data=data
    try: session.commit()
    except StaleDataError: session.rollback(); raise HTTPException(409,'Progress changed; try again.')
    return {'score':score,'total':len(quiz),'feedback':feedback,'state':state_json(p)}
@app.post('/api/tutor')
async def tutor(body:TutorQuestion,user:User=Depends(current_user)):
    lesson=CURRICULUM['lessons'][body.lesson-1]
    key=os.getenv('AI_API_KEY'); model=os.getenv('AI_MODEL'); base=os.getenv('AI_BASE_URL','https://api.openai.com/v1').rstrip('/')
    if not key or not model:
        return {'mode':'lesson guide','answer':f"Start with {lesson['title']}. {lesson['hint']}\n\nTry writing the smallest working example, then test it with two inputs. For a personalized AI review, configure the optional model provider or share your attempt with your ChatGPT mentor."}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response=await client.post(base+'/chat/completions',headers={'Authorization':f'Bearer {key}'},json={'model':model,'messages':[{'role':'system','content':f"You are a beginner Python mentor. Current lesson: {lesson['title']}. Give hints first, explain mistakes, do not claim to execute code. Do not request secrets. Keep responses concise."},{'role':'user','content':body.question}], 'max_tokens':600})
            response.raise_for_status(); answer=response.json()['choices'][0]['message']['content']
            return {'mode':'AI provider','answer':answer}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError): raise HTTPException(502,'AI provider unavailable. Check server configuration and quota.')
