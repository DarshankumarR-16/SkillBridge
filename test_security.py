
import re
import secrets

from app import create_app, db
from config import Config
from app.models import User
from werkzeug.security import check_password_hash


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


app = create_app(TestConfig)


def get_csrf_token(client, path):
    response = client.get(path)

    assert response.status_code == 200, (
        f"Could not open {path}: HTTP {response.status_code}"
    )

    match = re.search(
        rb'name="csrf_token"\s+value="([^"]+)"',
        response.data,
    )
    assert match, f"CSRF token not found on {path}"

    token = match.group(1).decode()

    return token


def post_with_csrf(client, path, data):
    data = dict(data)
    data["csrf_token"] = get_csrf_token(client, path)

    return client.post(path, data=data, follow_redirects=True)


def logout(client):
    response = client.get("/")
    assert response.status_code == 200, (
        f"Could not open home page: HTTP {response.status_code}"
    )

    match = re.search(
        rb'name="csrf_token"\s+value="([^"]+)"',
        response.data,
    )
    assert match, "CSRF token not found on the home page"

    token = match.group(1).decode()

    response = client.post(
        "/logout",
        data={"csrf_token": token},
        follow_redirects=False,
    )

    assert response.status_code in (302, 303), (
        f"Logout failed with HTTP {response.status_code}: "
        f"{response.get_data(as_text=True)[:500]}"
    )

    with client.session_transaction() as session:
        assert session.get("user_id") is None, (
            "Logout did not clear session"
        )


with app.app_context():
    db.create_all()

    try:
        with app.test_client() as client:

            # 1. Valid registration
            response = post_with_csrf(
                client,
                "/register",
                {
                    "name": "Test User",
                    "email": "TEST@example.com",
                    "password": "SafePass123!",
                    "confirm_password": "SafePass123!",
                },
            )

            assert response.status_code == 200

            user = User.query.filter_by(
                email="test@example.com"
            ).first()

            assert user is not None
            assert user.password_hash != "SafePass123!"
            assert check_password_hash(
                user.password_hash, "SafePass123!"
            )

            print(
                "PASS: Registration normalizes email and hashes password."
            )

            # Registration automatically logs the user in.
            logout(client)

            # 2. Duplicate email
            response = post_with_csrf(
                client,
                "/register",
                {
                    "name": "Duplicate User",
                    "email": "Test@Example.com",
                    "password": "AnotherPass123!",
                    "confirm_password": "AnotherPass123!",
                },
            )

            assert User.query.filter_by(
                email="test@example.com"
            ).count() == 1

            assert b"already exists" in response.data

            print("PASS: Duplicate email registration is rejected.")

            # 3. Password too short
            response = post_with_csrf(
                client,
                "/register",
                {
                    "name": "Short Password",
                    "email": "short@example.com",
                    "password": "short",
                    "confirm_password": "short",
                },
            )

            assert User.query.filter_by(
                email="short@example.com"
            ).first() is None
            assert b"at least 8 characters" in response.data

            print("PASS: Short password is rejected.")

            # 4. Password confirmation mismatch
            response = post_with_csrf(
                client,
                "/register",
                {
                    "name": "Mismatch User",
                    "email": "mismatch@example.com",
                    "password": "SafePass123!",
                    "confirm_password": "DifferentPass123!",
                },
            )

            assert User.query.filter_by(
                email="mismatch@example.com"
            ).first() is None
            assert b"Passwords do not match" in response.data

            print("PASS: Password mismatch is rejected.")

            # 5. Login with wrong password
            response = post_with_csrf(
                client,
                "/login",
                {
                    "email": "test@example.com",
                    "password": "WrongPass123!",
                },
            )

            assert b"Invalid email or password" in response.data

            with client.session_transaction() as session:
                assert session.get("user_id") is None

            print("PASS: Incorrect password is rejected.")

            # 6. Login with correct password and mixed-case email
            response = post_with_csrf(
                client,
                "/login",
                {
                    "email": " TEST@EXAMPLE.COM ",
                    "password": "SafePass123!",
                },
            )

            assert response.status_code == 200

            with client.session_transaction() as session:
                assert session.get("user_id") == user.id

            print("PASS: Valid login works and email is normalized.")

            # 7. Inactive account cannot log in
            logout(client)

            user.is_active = False
            db.session.commit()

            response = post_with_csrf(
                client,
                "/login",
                {
                    "email": "test@example.com",
                    "password": "SafePass123!",
                },
            )

            with client.session_transaction() as session:
                assert session.get("user_id") is None

            assert b"account is inactive" in response.data

            print("PASS: Inactive account login is rejected.")

        print("Registration/login tests passed.")

    finally:
        db.session.remove()
        db.drop_all()
