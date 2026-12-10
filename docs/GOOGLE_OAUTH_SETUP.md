# Google OAuth setup (Drive access only)

This app uses official Google OAuth 2.0 solely to read the user's Google Drive. It has **no application login, registration, passwords or accounts**. Microsoft OneDrive is not implemented.

## 1. Create a Google Cloud project

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create (or select) a project, e.g. `AI Photo Finder Dev`.
3. Note the project — OAuth consent screen and credentials live inside it.

## 2. Enable the Google Drive API

1. Go to **APIs & Services → Library**.
2. Search for **Google Drive API** and click **Enable**.

## 3. Configure the OAuth consent screen

1. Go to **APIs & Services → OAuth consent screen**.
2. User type: **External** (or Internal for a Google Workspace org).
3. Fill in app name (`AI Photo Finder`), user support email and developer email.
4. Add the scopes listed below.
5. While the app is in **Testing** mode, add every test account under **Test users**. Users not on that list will see `access_denied`.
6. Only request non-sensitive scopes. Do not request full read/write Drive access.

## 4. Add required scopes

| Scope | Why |
|---|---|
| `https://www.googleapis.com/auth/drive.readonly` | List folders and stream the selected images. Read-only, no write/delete permission. |
| `openid` | Standard OpenID Connect sign-in to identify the authorizing Google account. |
| `email` | Display the connected account email in the dashboard status. |

These are configured in `GOOGLE_SCOPES`. Do not add broader scopes.

## 5. Configure the authorized redirect URI

Under **APIs & Services → Credentials → OAuth client ID**, add the exact redirect URI:

```
http://127.0.0.1:8000/api/v1/auth/google/callback
```

For production add the Render backend URL, e.g.:

```
https://your-api.onrender.com/api/v1/auth/google/callback
```

The value must match `GOOGLE_REDIRECT_URI` byte-for-byte. Next.js proxies `/api/v1/*` to the backend, so the browser never talks to the backend origin directly.

## 6. Create OAuth client credentials

1. **Create credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Copy the client ID and client secret into the backend environment (never into frontend code):

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/api/v1/auth/google/callback
```

4. Generate an encryption key and store it only on the server:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set `TOKEN_ENCRYPTION_KEY` to the printed value. Tokens are encrypted at rest; without a stable key, stored connections cannot survive a restart.

## 7. Security behaviour implemented

- Random one-time `state` stored server-side, tied to the session and validated on callback.
- `access_type=offline` + `prompt=consent` to obtain a refresh token.
- Tokens encrypted with Fernet before database storage.
- Refresh tokens rotated in storage when Google rotates them.
- HttpOnly, SameSite=Lax session cookie; CSRF token required on all state-changing requests.
- Disconnect calls `https://oauth2.googleapis.com/revoke` and deletes the stored token.
- If credentials are missing, `/api/v1/auth/status` returns `configured: false` and the dashboard shows a clear configuration message. It never pretends the connection succeeded.

## 8. Live verification checklist

- [ ] Google Cloud project created.
- [ ] Drive API enabled.
- [ ] Consent screen configured and test users added.
- [ ] Redirect URI matches exactly.
- [ ] Client ID + secret set in backend `.env` (not frontend).
- [ ] Test account can list folders and read images from a folder it owns.
- [ ] Disconnect revokes and the account disappears from Google's third-party access list.
