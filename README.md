# SkillBridge

SkillBridge is a Flask-based VTU Computer Science Engineering mini-project designed to help students identify their skills, discover suitable projects, access learning resources, and collaborate with other students through teams.

## Features

### User Management
- User registration and login
- Secure password hashing
- User profile management
- Authentication-protected pages

### Skills Management
- View available skills
- Add and manage personal skills
- Track skill proficiency

### Project Recommendations
- Browse available projects
- View project requirements
- Identify missing skills
- Discover projects based on existing skills

### Learning Resources
- Browse learning resources
- View resources associated with skills
- Track learning progress

### Team Collaboration
- Create teams
- Browse available teams
- Send team join requests
- Approve or reject join requests
- Manage team members
- Enforce team capacity and authorization rules

### User Interface
- Responsive web interface
- Modern gradient-based design
- Interactive homepage with animated particle effects
- Custom styling across application pages

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| Database | MySQL |
| ORM | Flask-SQLAlchemy |
| Database migrations | Flask-Migrate |
| Database driver | PyMySQL |
| Form security | Flask-WTF, CSRF protection |
| Configuration | Python-dotenv |
| Version control | Git and GitHub |

## Project Structure

```text
SkillBridge/
│
├── app/
│   ├── models/
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── skill.py
│   │   ├── user_skill.py
│   │   ├── project.py
│   │   ├── project_skill.py
│   │   ├── recommendation.py
│   │   ├── skill_gap.py
│   │   ├── learning_resource.py
│   │   ├── learning_progress.py
│   │   ├── team.py
│   │   ├── team_member.py
│   │   └── team_join_request.py
│   │
│   ├── static/
│   │   └── css/
│   │       └── style.css
│   │
│   ├── templates/
│   ├── routes.py
│   └── __init__.py
│
├── migrations/
├── config.py
├── run.py
├── seed.py
├── requirements.txt
├── .env.example
├── test_security.py
├── test_authorization.py
└── README.md
```

## Requirements

- Windows 10 or Windows 11
- Python (the development environment currently uses Python 3.14)
- MySQL Server 8.x
- Git
- VS Code (recommended)

## Installation and Setup

### 1. Clone the Repository

```powershell
git clone https://github.com/DarshankumarR-16/SkillBridge.git
cd SkillBridge
```

### 2. Create a Virtual Environment

```powershell
py -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure MySQL

Make sure MySQL Server is installed and running.

Create the application database and user using MySQL:

```sql
CREATE DATABASE skillbridge_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

CREATE USER 'skillbridge_user'@'localhost'
IDENTIFIED BY 'YOUR_DATABASE_PASSWORD';

GRANT ALL PRIVILEGES ON skillbridge_db.*
TO 'skillbridge_user'@'localhost';

FLUSH PRIVILEGES;
```

Replace `YOUR_DATABASE_PASSWORD` with a strong password of your choice.

### 5. Configure Environment Variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and update the values:

```env
SECRET_KEY=your-unique-secret-key
FLASK_DEBUG=0

DB_HOST=localhost
DB_PORT=3306
DB_NAME=skillbridge_db
DB_USER=skillbridge_user
DB_PASSWORD=your-database-password

SESSION_COOKIE_SECURE=0
```

Use your own MySQL password and a strong, unique secret key.

**Important:** Never upload `.env` or share your database credentials. Only `.env.example` should be included in GitHub.

### 6. Apply Database Migrations

Run:

```powershell
flask --app run.py db upgrade
```

This creates or updates the database tables using the existing migration files.

### 7. Insert Sample Data

Run:

```powershell
python seed.py
```

This inserts the initial skills, sample projects, project-skill mappings and learning resources.

### 8. Start the Application

Run:

```powershell
python run.py
```

Open the application:

http://127.0.0.1:5000

Health-check endpoint:

http://127.0.0.1:5000/health

## Running Tests

Make sure the virtual environment is activated and the project dependencies are installed.

### Security Tests

```powershell
python test_security.py
```

### Authorization Tests

```powershell
python test_authorization.py
```

### Dependency Check

```powershell
pip check
```

### Python Compilation Check

```powershell
python -m compileall app
```

## Security

The application includes:

- Password hashing
- Authentication-protected routes
- Authorization checks for team operations
- CSRF protection
- Secure session cookie configuration
- Environment-based secret and database configuration

Never commit `.env`, passwords or other private credentials.

For production deployment, configure HTTPS and set `SESSION_COOKIE_SECURE=1`.

## GitHub Repository

Source code:

https://github.com/DarshankumarR-16/SkillBridge

To retrieve the latest changes:

```powershell
git pull origin main
```

## Project Status

The current implementation includes user authentication, profiles, skills management, project recommendations, learning resources, team collaboration, security checks and the redesigned frontend.

The application has passed the available security and authorization test suites in the development environment.

Further deployment and teammate-environment verification should be performed separately.
