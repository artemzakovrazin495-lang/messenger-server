import os,re,secrets
from datetime import datetime,timedelta,timezone
from fastapi import FastAPI,Depends,HTTPException,Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_,and_
from passlib.context import CryptContext
from jose import jwt,JWTError
from pydantic import BaseModel,Field
from typing import Optional
from .db import Base,engine,get_db
from .models import User,Invite,Contact,Message
Base.metadata.create_all(bind=engine)
app=FastAPI(title='HORIC MESSENGER API',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_credentials=False,allow_methods=['*'],allow_headers=['*'])
pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
SECRET=os.getenv('JWT_SECRET','DEV_ONLY_CHANGE_THIS_SECRET_32_CHARS_MIN')
class AuthIn(BaseModel):
 phone:str=Field(min_length=7,max_length=24)
 password:str=Field(min_length=8,max_length=128)
 display_name:Optional[str]='Пользователь'
 invite_code:Optional[str]=None
class PatchIn(BaseModel):
 display_name:Optional[str]=None
 show_phone:Optional[bool]=None
class LookupIn(BaseModel): phone:str
class MessageIn(BaseModel):
 recipient_id:int
 body:str=Field(min_length=1,max_length=4000)
def make_token(uid): return jwt.encode({'sub':str(uid),'exp':datetime.now(timezone.utc)+timedelta(days=30)},SECRET,algorithm='HS256')
def current_user(authorization:str|None=Header(default=None),db:Session=Depends(get_db)):
 if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Требуется вход')
 try:
  uid=int(jwt.decode(authorization[7:],SECRET,algorithms=['HS256'])['sub']); user=db.get(User,uid)
 except (JWTError,ValueError,KeyError): user=None
 if not user: raise HTTPException(401,'Сессия недействительна')
 return user
@app.get('/health')
def health(): return {'status':'ok','service':'HORIC MESSENGER'}
@app.post('/auth/register')
def register(d:AuthIn,db:Session=Depends(get_db)):
 phone=d.phone.strip()
 if not re.fullmatch(r'\\+?[0-9]{7,20}',phone): raise HTTPException(400,'Неверный формат номера')
 if db.query(User).filter_by(phone=phone).first(): raise HTTPException(409,'Номер уже зарегистрирован')
 invite=None
 if d.invite_code:
  invite=db.query(Invite).filter_by(code=d.invite_code.upper().strip(),used_by=None).first()
  if not invite: raise HTTPException(400,'Ключ приглашения недействителен')
 u=User(phone=phone,password_hash=pwd.hash(d.password),display_name=(d.display_name or 'Пользователь').strip())
 db.add(u); db.flush()
 if invite:
  db.add_all([Contact(owner_id=invite.owner_id,contact_id=u.id),Contact(owner_id=u.id,contact_id=invite.owner_id)]); invite.used_by=u.id
 db.commit(); return {'access_token':make_token(u.id),'token_type':'bearer'}
@app.post('/auth/login')
def login(d:AuthIn,db:Session=Depends(get_db)):
 u=db.query(User).filter_by(phone=d.phone.strip()).first()
 if not u or not pwd.verify(d.password,u.password_hash): raise HTTPException(401,'Неверный номер или пароль')
 return {'access_token':make_token(u.id),'token_type':'bearer'}
@app.get('/me')
def profile(u:User=Depends(current_user)): return {'id':u.id,'phone':u.phone,'display_name':u.display_name,'show_phone':u.show_phone}
@app.patch('/me')
def update_profile(d:PatchIn,u:User=Depends(current_user),db:Session=Depends(get_db)):
 if d.display_name is not None: u.display_name=d.display_name.strip()
 if d.show_phone is not None: u.show_phone=d.show_phone
 db.commit(); db.refresh(u); return {'id':u.id,'phone':u.phone,'display_name':u.display_name,'show_phone':u.show_phone}
@app.post('/invites')
def create_invite(u:User=Depends(current_user),db:Session=Depends(get_db)):
 code=secrets.token_urlsafe(9).replace('-','').replace('_','').upper()[:12]
 db.add(Invite(code=code,owner_id=u.id)); db.commit(); return {'code':code}
@app.post('/users/lookup')
def lookup(d:LookupIn,u:User=Depends(current_user),db:Session=Depends(get_db)):
 other=db.query(User).filter_by(phone=d.phone.strip()).first()
 if not other or other.id==u.id: raise HTTPException(404,'Пользователь не найден')
 for a,b in ((u.id,other.id),(other.id,u.id)):
  if not db.query(Contact).filter_by(owner_id=a,contact_id=b).first(): db.add(Contact(owner_id=a,contact_id=b))
 db.commit(); return {'id':other.id,'display_name':other.display_name}
@app.get('/chats')
def chats(u:User=Depends(current_user),db:Session=Depends(get_db)):
 out=[]
 for c in db.query(Contact).filter_by(owner_id=u.id).all():
  other=db.get(User,c.contact_id)
  if other:
   last=db.query(Message).filter(or_(and_(Message.sender_id==u.id,Message.recipient_id==other.id),and_(Message.sender_id==other.id,Message.recipient_id==u.id))).order_by(Message.id.desc()).first()
   out.append({'id':other.id,'display_name':other.display_name,'last_message':last.body if last else 'Начните общение'})
 return out
@app.get('/messages/{other_id}')
def get_messages(other_id:int,u:User=Depends(current_user),db:Session=Depends(get_db)):
 if not db.query(Contact).filter_by(owner_id=u.id,contact_id=other_id).first(): raise HTTPException(403,'Нет контакта')
 rows=db.query(Message).filter(or_(and_(Message.sender_id==u.id,Message.recipient_id==other_id),and_(Message.sender_id==other_id,Message.recipient_id==u.id))).order_by(Message.id.asc()).limit(500).all()
 return [{'id':m.id,'sender_id':m.sender_id,'recipient_id':m.recipient_id,'body':m.body,'created_at':m.created_at.isoformat() if m.created_at else ''} for m in rows]
@app.post('/messages')
def send(d:MessageIn,u:User=Depends(current_user),db:Session=Depends(get_db)):
 if not db.query(Contact).filter_by(owner_id=u.id,contact_id=d.recipient_id).first(): raise HTTPException(403,'Нет контакта')
 m=Message(sender_id=u.id,recipient_id=d.recipient_id,body=d.body.strip()); db.add(m); db.commit(); db.refresh(m)
 return {'id':m.id,'sender_id':m.sender_id,'recipient_id':m.recipient_id,'body':m.body,'created_at':m.created_at.isoformat() if m.created_at else ''}
