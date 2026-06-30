# shitty-user-api

A deliberately vulnerable Python API for demonstrating SonarQube, SBOM, SCA, and security scanning tools. This will be build in Jenkins and deployed to a local minikube cluster. We can also use trivy to scan the code and the cluster

Before doing anything, create a venv and install the dependencies there

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Home |
| GET | `/api/users` | List users (SQLi in `filter` param) |
| GET | `/api/users/<id>` | Get user by ID (SQLi) |
| POST | `/api/users` | Create user (SQLi, no validation) |
| PUT | `/api/users/<id>` | Update user (SQLi) |
| DELETE | `/api/users/<id>` | Delete user (SQLi, no auth) |
| POST | `/api/login` | Login (SQLi, MD5, exposes hashes) |
| GET | `/api/search` | Command injection |
| POST | `/api/execute` | OS command execution |
| POST | `/api/evaluate` | Python eval injection |
| POST | `/api/deserialize` | Insecure pickle deserialization |
| POST | `/api/render` | SSTI via Jinja2 |
| GET | `/api/admin/config` | Exposes secrets |
| GET | `/api/admin/backup` | Exposes DB path |
| GET | `/debug/environment` | Leaks env vars |
| GET | `/debug/info` | Leaks system info |

## Vulnerabilities included

- SQL injection everywhere
- Command injection (os.popen, subprocess shell=True)
- eval() of arbitrary expressions
- Insecure deserialization (pickle)
- SSTI (render_template_string)
- Hardcoded secrets (SECRET_KEY, admin creds, API key)
- MD5 password hashing
- Password hashes returned in API responses
- Stack traces exposed on errors
- CORS wide open
- No authentication/authorization
- No input validation
- Debug mode enabled
- Old/vulnerable dependencies
- Logging sensitive data (passwords in plaintext)
- IDOR (no access control)
- Environment variables exposed
- Sensitive config endpoint exposed
