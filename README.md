# NomadTrips
**NomadTrips** is a modern travel booking platform focused on discovering and exploring the hidden gems of Kazakhstan. It allows users to easily browse, compare, and book unique tours - from breathtaking mountain adventures in Almaty to cultural experiences across the steppe.
---
## Project Idea
**Kazakhstan** is an underrated travel destination with incredible landscapes and culture, but there is no unified, user-friendly platform to explore and book tours.

**NomadTrips** solves this by creating a single ecosystem where travelers can discover authentic experiences and book them instantly.
---
## Tech Stack 
| Layer      | Technology   |
|------------|--------------|
| Frontend   | Angular      |
| Backend    | Django       |
---
## Group Members
* Yermekuly Alibek
* Yerzhanuly Daulet

## Run locally

1. Create a Python virtual environment and install `travel_backend/requirements.txt`.
2. Copy `travel_backend/.env.example` to `travel_backend/.env` and set `GEMINI_API_KEY` to a Gemini API key from Google AI Studio. The key is read only by Django. Without it, the chat shows an unavailable message.
3. From `travel_backend`, run `python manage.py migrate`, `python manage.py createsuperuser`, and `python manage.py seed_demo_tours` for a fresh database. Then run `python manage.py runserver 127.0.0.1:8000`.
4. In another terminal at the repository root, run `npm ci` and `npm start`. Open `http://localhost:4200`.

The assistant button is available on every page. It sends recent chat turns to `POST /api/assistant/chat`; Django adds the current published tour catalog and calls the model. The conversation stays in the browser tab and is not saved to the project database.

## Email verification and profiles

Registration and sign-in now require a six-digit email code before the server issues access and refresh tokens. Codes expire after 10 minutes, can be used once, and are limited to five guesses. A new code can be requested after 60 seconds, up to three times. Access tokens are refreshed automatically while the seven-day refresh token is valid.

For local development, `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` prints the code in the Django terminal. For a local version without your own domain or an API key, use EmailJS: connect Gmail with OAuth, create one template, then set these public identifiers in the ignored `travel_backend/.env` file:

```dotenv
EMAIL_PROVIDER=emailjs
EMAILJS_SERVICE_ID=service_xxxxxxx
EMAILJS_TEMPLATE_ID=template_xxxxxxx
EMAILJS_PUBLIC_KEY=your_public_key
EMAILJS_PRIVATE_KEY=your_private_key
```

Create the EmailJS template with `To Email: {{to_email}}`, subject `{{subject}}`, and body containing `{{message}}` or `{{verification_code}}`. Because Django calls the EmailJS REST API server-side, enable server-side API access and add the account Private Key. EmailJS connects to Gmail through OAuth, so no Gmail SMTP password or custom domain is needed. ([EmailJS setup](https://www.emailjs.com/docs/tutorial/adding-email-service/))

Brevo and Resend are also supported as alternative providers.

Gmail SMTP is also supported. It requires 2-Step Verification and a Gmail app password:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-address@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
DEFAULT_FROM_EMAIL=NomadTrips <your-address@gmail.com>
```

Do not commit the app password or send it in chat. Gmail app passwords require 2-Step Verification. Test one registration and one sign-in with a real mailbox before the exam. Until Gmail credentials are configured, the console backend is only for local testing.

The profile page lets signed-in users update their name, phone, city and bio, and upload or remove a JPEG, PNG or WebP avatar up to 2 MB. Local uploads are stored in `travel_backend/media/`, which is ignored by Git. A hosted deployment needs persistent media storage and a media-serving configuration.
