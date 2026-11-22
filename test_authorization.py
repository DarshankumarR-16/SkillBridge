
import secrets

from werkzeug.security import generate_password_hash

from app import create_app, db
from config import Config
from app.models.user import User
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.team_join_request import TeamJoinRequest


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = False


app = create_app(TestConfig)

protected_routes = [
    "/profile",
    "/profile/edit",
    "/skills",
    "/learning-resources",
    "/recommendations",
    "/teams",
    "/my-teams",
    "/teams/create",
]


with app.app_context():
    db.create_all()

    try:
        # Test unauthenticated access.
        with app.test_client() as client:
            for path in protected_routes:
                response = client.get(path, follow_redirects=False)
                assert response.status_code in (302, 303), (
                    f"{path} should redirect unauthenticated visitors; "
                    f"got HTTP {response.status_code}"
                )
                print(f"PASS: {path} requires authentication.")

        # Create two users, one team, and one pending join request.
        owner = User(
            name="Team Owner",
            email="owner@example.com",
            password_hash=generate_password_hash("OwnerPass123!"),
            is_active=True,
        )
        other_user = User(
            name="Other User",
            email="other@example.com",
            password_hash=generate_password_hash("OtherPass123!"),
            is_active=True,
        )

        db.session.add_all([owner, other_user])
        db.session.commit()

        team = Team(
            name="Owner Team",
            description="Authorization test team",
            created_by=owner.id,
            max_members=4,
            status="open",
        )
        db.session.add(team)
        db.session.commit()

        join_request = TeamJoinRequest(
            team_id=team.id,
            user_id=other_user.id,
            status="pending",
        )
        db.session.add(join_request)
        db.session.commit()

        team_id = team.id
        request_id = join_request.id

        # Log in as someone who does not own the team.
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = other_user.id

            response = client.get(
                f"/teams/{team_id}/requests",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303), (
                "A non-owner should not view team join requests."
            )
            print("PASS: Non-owner cannot view team join requests.")

            response = client.post(
                f"/teams/{team_id}/requests/{request_id}/approve",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303), (
                "A non-owner should not approve a join request."
            )

            db.session.expire_all()
            saved_request = db.session.get(TeamJoinRequest, request_id)
            assert saved_request.status == "pending", (
                "Unauthorized approval changed the request status."
            )
            print("PASS: Non-owner cannot approve a join request.")

            response = client.post(
                f"/teams/{team_id}/requests/{request_id}/reject",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303), (
                "A non-owner should not reject a join request."
            )

            db.session.expire_all()
            saved_request = db.session.get(TeamJoinRequest, request_id)
            assert saved_request.status == "pending", (
                "Unauthorized rejection changed the request status."
            )
            print("PASS: Non-owner cannot reject a join request.")

        # Test withdrawal ownership and pending-status checks.
        # User B's request is the existing pending request.
        user_c = User(
            name="Third User",
            email="third@example.com",
            password_hash=generate_password_hash("ThirdPass123!"),
            is_active=True,
        )
        db.session.add(user_c)
        db.session.commit()

        request_c = TeamJoinRequest(
            team_id=team_id,
            user_id=user_c.id,
            status="pending",
        )
        db.session.add(request_c)
        db.session.commit()

        request_c_id = request_c.id

        # User B must not withdraw User C's request.
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = other_user.id

            response = client.post(
                f"/teams/{team_id}/requests/{request_c_id}/withdraw",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

            db.session.expire_all()
            saved_request = db.session.get(
                TeamJoinRequest, request_c_id
            )
            assert saved_request.status == "pending", (
                "User B incorrectly withdrew User C's request."
            )
            print("PASS: Users cannot withdraw another user's request.")

            # User B can withdraw their own pending request.
            response = client.post(
                f"/teams/{team_id}/requests/{request_id}/withdraw",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

            db.session.expire_all()
            saved_request = db.session.get(
                TeamJoinRequest, request_id
            )
            assert saved_request.status == "withdrawn", (
                "User B could not withdraw their own pending request."
            )
            print("PASS: Users can withdraw their own pending requests.")

            # A withdrawn request cannot be withdrawn again.
            response = client.post(
                f"/teams/{team_id}/requests/{request_id}/withdraw",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

            db.session.expire_all()
            saved_request = db.session.get(
                TeamJoinRequest, request_id
            )
            assert saved_request.status == "withdrawn", (
                "A repeated withdrawal changed the request status."
            )
            print("PASS: Repeated withdrawal does not change the status.")

        # Test that the team owner can approve a pending request.
        approval_user = User(
            name="Approval User",
            email="approval@example.com",
            password_hash=generate_password_hash("ApprovalPass123!"),
            is_active=True,
        )
        db.session.add(approval_user)
        db.session.commit()

        approval_request = TeamJoinRequest(
            team_id=team_id,
            user_id=approval_user.id,
            status="pending",
        )
        db.session.add(approval_request)
        db.session.commit()

        approval_request_id = approval_request.id

        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = owner.id

            response = client.post(
                f"/teams/{team_id}/requests/{approval_request_id}/approve",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

        db.session.expire_all()
        saved_request = db.session.get(
            TeamJoinRequest, approval_request_id
        )
        assert saved_request.status == "approved"
        assert TeamMember.query.filter_by(
            team_id=team_id,
            user_id=approval_user.id,
        ).count() == 1

        print("PASS: Team owner can approve a pending request.")

        # Test that the team owner can reject a pending request.
        rejection_user = User(
            name="Rejection User",
            email="rejection@example.com",
            password_hash=generate_password_hash("RejectionPass123!"),
            is_active=True,
        )
        db.session.add(rejection_user)
        db.session.commit()

        rejection_request = TeamJoinRequest(
            team_id=team_id,
            user_id=rejection_user.id,
            status="pending",
        )
        db.session.add(rejection_request)
        db.session.commit()

        rejection_request_id = rejection_request.id

        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = owner.id

            response = client.post(
                f"/teams/{team_id}/requests/{rejection_request_id}/reject",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

        db.session.expire_all()
        saved_request = db.session.get(
            TeamJoinRequest, rejection_request_id
        )
        assert saved_request.status == "rejected"
        assert TeamMember.query.filter_by(
            team_id=team_id,
            user_id=rejection_user.id,
        ).count() == 0

        print("PASS: Team owner can reject a pending request.")

        # Test that a full team cannot accept another member.
        for index in range(3):
            member = User(
                name=f"Existing Member {index}",
                email=f"existing{index}@example.com",
                password_hash=generate_password_hash("MemberPass123!"),
                is_active=True,
            )
            db.session.add(member)
            db.session.commit()

            db.session.add(
                TeamMember(
                    team_id=team_id,
                    user_id=member.id,
                    role="member",
                )
            )
            db.session.commit()

        full_team_user = User(
            name="Full Team Applicant",
            email="fullteam@example.com",
            password_hash=generate_password_hash("FullTeamPass123!"),
            is_active=True,
        )
        db.session.add(full_team_user)
        db.session.commit()

        full_team_request = TeamJoinRequest(
            team_id=team_id,
            user_id=full_team_user.id,
            status="pending",
        )
        db.session.add(full_team_request)
        db.session.commit()

        full_team_request_id = full_team_request.id

        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = owner.id

            response = client.post(
                f"/teams/{team_id}/requests/{full_team_request_id}/approve",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

        db.session.expire_all()
        saved_request = db.session.get(
            TeamJoinRequest, full_team_request_id
        )
        assert saved_request.status == "pending"
        assert TeamMember.query.filter_by(
            team_id=team_id,
            user_id=full_team_user.id,
        ).count() == 0

        print("PASS: Full team cannot accept another member.")

        # Test that a closed team cannot accept another member.
        team.status = "closed"
        db.session.commit()

        closed_team_user = User(
            name="Closed Team Applicant",
            email="closedteam@example.com",
            password_hash=generate_password_hash("ClosedTeamPass123!"),
            is_active=True,
        )
        db.session.add(closed_team_user)
        db.session.commit()

        closed_team_request = TeamJoinRequest(
            team_id=team_id,
            user_id=closed_team_user.id,
            status="pending",
        )
        db.session.add(closed_team_request)
        db.session.commit()

        closed_team_request_id = closed_team_request.id

        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = owner.id

            response = client.post(
                f"/teams/{team_id}/requests/{closed_team_request_id}/approve",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

        db.session.expire_all()
        saved_request = db.session.get(
            TeamJoinRequest, closed_team_request_id
        )
        assert saved_request.status == "pending"
        assert TeamMember.query.filter_by(
            team_id=team_id,
            user_id=closed_team_user.id,
        ).count() == 0

        print("PASS: Closed team cannot accept another member.")

        # Test that an already-approved request cannot be approved again.
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = owner.id

            response = client.post(
                f"/teams/{team_id}/requests/{approval_request_id}/approve",
                follow_redirects=False,
            )
            assert response.status_code in (302, 303)

        db.session.expire_all()
        saved_request = db.session.get(
            TeamJoinRequest, approval_request_id
        )
        assert saved_request.status == "approved"

        membership_count = TeamMember.query.filter_by(
            team_id=team_id,
            user_id=approval_user.id,
        ).count()

        assert membership_count == 1, (
            "Repeated approval created a duplicate membership."
        )

        print("PASS: Repeated approval does not create duplicate membership.")

        print("All authorization tests passed.")

    finally:
        db.session.remove()
        db.drop_all()
