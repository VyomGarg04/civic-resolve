from sqlalchemy.orm import Session, joinedload

from app.models import Citizen, Complaint, Notification
from app.models.enums import NotificationEventType
from app.services.ai.nexus_client import NexusAIClient
from app.services.storage_service import StorageService

_VOICE_BY_LANG = {
    "en": "Joanna",
    "hi": "Aditi",
    "kn": "Aditi",
}


def _affected_citizens(db: Session, complaint: Complaint) -> list[Citizen]:
    """Return primary citizen plus any citizens whose complaints were merged into this case."""
    primary = (
        db.query(Citizen)
        .options(joinedload(Citizen.user))
        .filter(Citizen.id == complaint.primary_citizen_id)
        .first()
    )
    merged_citizens = (
        db.query(Citizen)
        .options(joinedload(Citizen.user))
        .join(Complaint, Complaint.primary_citizen_id == Citizen.id)
        .filter(Complaint.merged_into_id == complaint.id)
        .all()
    )
    seen: set = set()
    result: list[Citizen] = []
    for c in ([primary] if primary else []) + merged_citizens:
        if c and c.id not in seen:
            seen.add(c.id)
            result.append(c)
    return result


def _synthesize_notification_audio(text: str, language: str) -> str | None:
    """Synthesize grounded notification audio via Nexus AI polly-standard."""
    client = NexusAIClient()
    if not client.is_configured:
        return None
    try:
        voice = _VOICE_BY_LANG.get(language, "Joanna")
        audio_bytes = client.synthesize_speech(text=text, voice=voice)
        if not audio_bytes:
            return None
        storage = StorageService()
        _key, url, _checksum = storage.save_bytes(audio_bytes, "notifications", ".mp3")
        return url
    except Exception:
        return None


def notify_complaint_stakeholders(
    db: Session,
    *,
    complaint: Complaint,
    event_type: NotificationEventType,
    title: str,
    message_text: str,
    generate_audio: bool = True,
) -> list[Notification]:
    """Create grounded in-app & optional audio notifications for all affected citizens."""
    citizens = _affected_citizens(db, complaint)
    created: list[Notification] = []
    audio_cache: dict[str, str | None] = {}

    for cit in citizens:
        if not cit.user:
            continue
        lang = cit.user.preferred_language or "en"
        audio_url: str | None = None
        if generate_audio:
            if lang not in audio_cache:
                audio_cache[lang] = _synthesize_notification_audio(message_text, lang)
            audio_url = audio_cache[lang]

        notif = Notification(
            user_id=cit.user.id,
            complaint_id=complaint.id,
            event_type=event_type,
            title=title[:200],
            message_text=message_text,
            audio_url=audio_url,
            language=lang,
            is_read=False,
        )
        db.add(notif)
        created.append(notif)

    return created
