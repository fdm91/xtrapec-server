"""Local password creation/change policy. Existing passwords and LDAP binds are unchanged."""
from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator
from app.models import PasswordPolicy

class Policy(BaseModel):
    min_length: int = Field(default=10, ge=10, le=200, strict=True)
    uppercase: int = Field(default=1, ge=1, le=50, strict=True)
    lowercase: int = Field(default=1, ge=1, le=50, strict=True)
    digits: int = Field(default=1, ge=1, le=50, strict=True)
    special: int = Field(default=1, ge=1, le=50, strict=True)

    @model_validator(mode='after')
    def possible(self):
        if self.uppercase+self.lowercase+self.digits+self.special>200:
            raise ValueError('Password policy exceeds maximum length')
        return self


def policy(db):
    row=db.get(PasswordPolicy,1)
    return Policy(**{key:getattr(row,key) for key in Policy.model_fields}) if row else Policy()


def validate_password(db,password):
    p=policy(db)
    counts=(sum(c.isupper() for c in password),sum(c.islower() for c in password),
            sum(c.isdecimal() for c in password),sum(not c.isalnum() and not c.isspace() and c.isprintable() for c in password))
    if not 10<=len(password)<=200 or len(password)<p.min_length or any(a<b for a,b in zip(counts,(p.uppercase,p.lowercase,p.digits,p.special))):
        raise HTTPException(422,'La password non rispetta la policy di complessità')
    return password
