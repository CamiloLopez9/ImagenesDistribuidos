# utils/security.py
import bcrypt
import secrets
import string

class SecurityUtils:
    @staticmethod
    def generar_salt() -> str:
        """Genera un salt aleatorio"""
        return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
    
    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        """Genera hash de password con salt"""
        # Combinar password con salt
        password_salt = f"{password}{salt}"
        # Generar hash con bcrypt
        hashed = bcrypt.hashpw(password_salt.encode('utf-8'), bcrypt.gensalt())
        return hashed.decode('utf-8')
    
    @staticmethod
    def verificar_password(password: str, salt: str, password_hash: str) -> bool:
        """Verifica si un password coincide con el hash"""
        password_salt = f"{password}{salt}"
        return bcrypt.checkpw(password_salt.encode('utf-8'), password_hash.encode('utf-8'))
    
    @staticmethod
    def generar_token() -> str:
        """Genera un token simple (en producción usar JWT)"""
        return secrets.token_urlsafe(32)

security = SecurityUtils()