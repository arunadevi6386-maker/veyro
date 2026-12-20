import pytest
from itsdangerous import URLSafeTimedSerializer

from services.multimodal_session import (
    MULTIMODAL_SESSION_CONTRACT,
    ContextSelection,
    SourcePermission,
    authorize_source,
    build_voice_session_context,
    normalize_input_event,
    select_context,
    validate_memory_scope,
)
from services.realtime_voice import (
    VOICE_SESSION_IDENTITY_CONTRACT,
    VOICE_SESSION_IDENTITY_SALT,
    create_realtime_session_identity,
    verify_realtime_session_identity,
)


def permission(source_type, source_id=None, **overrides):
    values = {
        "source_id": source_id or f"{source_type}-primary",
        "source_type": source_type,
        "device_id": "device-local",
        "granted": True,
        "capture_allowed": True,
        "persist_allowed": False,
    }
    values.update(overrides)
    return SourcePermission(**values)


def identity():
    return {"user_id": 7, "conversation_id": 41, "client_session_id": "session-a"}


def raw_event(**overrides):
    values = {
        "session_id": "session-a",
        "turn_id": "turn-a",
        "event_id": "event-a",
        "source_id": "voice-primary",
        "source_type": "voice",
        "device_id": "device-local",
        "occurred_at_ms": 1234.5,
        "cancellation_generation": 2,
        "payload_kind": "audio-final",
    }
    values.update(overrides)
    return values


def test_signed_voice_identity_contains_backward_compatible_multimodal_extension():
    signed = create_realtime_session_identity(7, 41, "session-a", "test-secret")
    verified = verify_realtime_session_identity(signed["token"], "test-secret")
    assert signed["contract"] == VOICE_SESSION_IDENTITY_CONTRACT
    assert verified["user_id"] == 7
    assert verified["conversation_id"] == 41
    assert verified["multimodal"] == build_voice_session_context(41)
    assert verified["multimodal"]["contract"] == MULTIMODAL_SESSION_CONTRACT
    assert verified["multimodal"]["allowed_sources"] == ["voice"]
    assert verified["multimodal"]["memory_scope"]["persistent"] is False


def test_pre_extension_signed_identity_remains_valid():
    serializer = URLSafeTimedSerializer("test-secret", salt=VOICE_SESSION_IDENTITY_SALT)
    token = serializer.dumps({
        "contract": VOICE_SESSION_IDENTITY_CONTRACT,
        "user_id": 7,
        "conversation_id": 41,
        "client_session_id": "session-a",
        "scope": "conversation",
    })
    assert verify_realtime_session_identity(token, "test-secret")["conversation_id"] == 41


def test_normalized_event_uses_signed_scope_and_whitelists_metadata():
    event = normalize_input_event(
        {**raw_event(), "user_id": 999, "conversation_id": 999, "frame_bytes": "secret"},
        identity=identity(),
        permission=permission("voice"),
    )
    assert event["user_id"] == 7
    assert event["conversation_id"] == 41
    assert event["cancellation_generation"] == 2
    assert "frame_bytes" not in event


@pytest.mark.parametrize("field,value", [
    ("session_id", "another-tab"),
    ("source_id", "screen-other"),
    ("device_id", "paired-but-not-authorized"),
])
def test_normalized_event_rejects_cross_session_source_and_device_scope(field, value):
    with pytest.raises(PermissionError):
        normalize_input_event(
            raw_event(**{field: value}), identity=identity(), permission=permission("voice")
        )


def test_device_pairing_does_not_imply_source_permission():
    paired_only = permission("screen", device_id="paired-device", granted=False)
    with pytest.raises(PermissionError, match="not granted"):
        authorize_source(paired_only)


def test_one_future_visual_source_can_be_normalized_without_capture_implementation():
    screen = permission("screen", "screen-share")
    event = normalize_input_event(
        raw_event(
            source_id="screen-share", source_type="screen", payload_kind="frame-observation"
        ),
        identity=identity(),
        permission=screen,
    )
    assert event["source_type"] == "screen"
    assert event["payload_kind"] == "frame-observation"


def test_screen_and_camera_deictic_question_requires_clarification():
    selected = select_context("ये क्या है?", [permission("screen"), permission("camera")])
    assert selected == ContextSelection(None, None, ambiguous=True, clarification_required=True)


def test_explicit_context_selection_is_preserved_until_it_changes():
    sources = [permission("screen"), permission("camera")]
    screen = select_context("What is on my screen?", sources)
    follow_up = select_context("Explain the second item", sources, previous=screen)
    camera = select_context("Now use the camera", sources, previous=follow_up)
    assert screen.source_type == "screen"
    assert follow_up == screen
    assert camera.source_type == "camera"


def test_project_memory_requires_consent_retention_and_explicit_authorization():
    valid = {"kind": "project", "project_id": "project-a", "consent": True, "retention": "30_days"}
    assert validate_memory_scope(valid, authorized_project_ids=["project-a"]) == valid
    with pytest.raises(PermissionError):
        validate_memory_scope(valid, authorized_project_ids=["project-b"])
    with pytest.raises(PermissionError):
        validate_memory_scope({**valid, "consent": False}, authorized_project_ids=["project-a"])
    with pytest.raises(PermissionError):
        validate_memory_scope({**valid, "retention": "forever"}, authorized_project_ids=["project-a"])


def test_account_preferences_require_separate_explicit_consent():
    with pytest.raises(PermissionError):
        validate_memory_scope({"kind": "account_preferences", "consent": False, "retention": "account"})
    scope = {"kind": "account_preferences", "consent": True, "retention": "account"}
    assert validate_memory_scope(scope) == scope
