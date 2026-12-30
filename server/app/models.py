from sqlalchemy import String,Integer,Boolean,ForeignKey,DateTime,Text,func,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from .db import Base
class User(Base):
 __tablename__='users'
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 phone:Mapped[str]=mapped_column(String(24),unique=True,index=True)
 password_hash:Mapped[str]=mapped_column(String(255))
 display_name:Mapped[str]=mapped_column(String(48),default='Пользователь')
 show_phone:Mapped[bool]=mapped_column(Boolean,default=False)
 created_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now())
class Invite(Base):
 __tablename__='invites'
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 code:Mapped[str]=mapped_column(String(32),unique=True,index=True)
 owner_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
 used_by:Mapped[int|None]=mapped_column(ForeignKey('users.id'),nullable=True)
class Contact(Base):
 __tablename__='contacts'; __table_args__=(UniqueConstraint('owner_id','contact_id'),)
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 owner_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
 contact_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
class Message(Base):
 __tablename__='messages'
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 sender_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
 recipient_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
 body:Mapped[str]=mapped_column(Text)
 created_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now(),index=True)
