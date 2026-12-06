from extensions import db, bcrypt
from models import User

class AuthService:
    ALLOWED_PUBLIC_ROLES = {"student", "org_admin"}

    @staticmethod
    def register(full_name, email, password, role="student"):
        if role not in AuthService.ALLOWED_PUBLIC_ROLES:
            return False, "Invalid account role selected."

        if User.query.filter_by(email=email).first():
            return False, "Email already exists."
        
        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(full_name=full_name, email=email, password_hash=hashed_password, role=role)
        db.session.add(user)
        db.session.commit()
        return True, "Account created successfully."

    @staticmethod
    def create_moderator(full_name, email, password):
        if User.query.filter_by(email=email).first():
            return False, "Email already exists."

        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(full_name=full_name, email=email, password_hash=hashed_password, role="moderator")
        db.session.add(user)
        db.session.commit()
        return True, user

    @staticmethod
    def login(email, password):
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password_hash, password):
            return user
        return None